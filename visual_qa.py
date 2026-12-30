"""Sample exported video frames and build a contact sheet for visual quality review."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


def summarize_samples(samples: list[dict], blur_threshold: float = 35.0,
                      dark_luma_threshold: float = 12.0,
                      freeze_diff_threshold: float = 1.5,
                      freeze_min_seconds: float = 1.5,
                      sample_interval: float = 0.5) -> dict:
    dark = [s for s in samples if s["mean_luma"] < dark_luma_threshold and s["dark_fraction"] >= 0.90]
    blurry = [s for s in samples if s["sharpness"] < blur_threshold]
    near_static, start, end = [], None, None
    for sample in samples:
        diff = sample.get("diff_from_previous")
        if diff is not None and diff <= freeze_diff_threshold:
            if start is None:
                start = max(0.0, sample["timestamp"] - sample_interval)
            end = sample["timestamp"]
        elif start is not None:
            if end - start >= freeze_min_seconds:
                near_static.append({"start": round(start, 2), "end": round(end, 2),
                                    "duration": round(end - start, 2)})
            start = end = None
    if start is not None and end - start >= freeze_min_seconds:
        near_static.append({"start": round(start, 2), "end": round(end, 2),
                            "duration": round(end - start, 2)})
    warnings = []
    if dark:
        warnings.append(f"{len(dark)} sampled frame(s) are almost entirely dark")
    if samples and len(blurry) / len(samples) >= 0.35:
        warnings.append(f"{len(blurry)} sampled frame(s) have low sharpness; inspect for blur or soft scaling")
    if near_static:
        warnings.append(f"{len(near_static)} near-static segment(s) detected; verify they are intentional")
    return {
        "sampled_frames": len(samples),
        "dark_frame_count": len(dark),
        "low_sharpness_frame_count": len(blurry),
        "near_static_segments": near_static,
        "warnings": warnings,
    }


def hard_failures_for_samples(samples: list[dict], expected_samples: int) -> list[str]:
    """Return only severe export failures; softer issues remain review warnings."""
    failures = []
    dark_count = sum(1 for s in samples
                     if s.get("mean_luma", 255) < 12 and s.get("dark_fraction", 0) >= 0.90)
    missed = max(0, expected_samples - len(samples))
    if dark_count / max(1, len(samples)) >= 0.5:
        failures.append("At least half of sampled frames are almost entirely dark")
    if missed / max(1, expected_samples) >= 0.1:
        failures.append("At least 10% of scheduled frame samples could not be decoded")
    return failures


def inspect_video(video: Path, sample_count: int = 12, scan_fps: float = 2.0,
                  blur_threshold: float = 35.0, contact_sheet: Path | None = None) -> dict:
    if not video.is_file():
        raise FileNotFoundError(f"Input video not found: {video}")
    if sample_count < 1 or scan_fps <= 0:
        raise ValueError("sample_count must be positive and scan_fps must be greater than zero")
    try:
        import cv2
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("Visual QA requires OpenCV and NumPy from requirements.txt") from exc

    capture = cv2.VideoCapture(str(video))
    if not capture.isOpened():
        raise RuntimeError(f"Could not open video for visual QA: {video}")
    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0)
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    duration = frame_count / fps if fps > 0 else 0.0
    total_samples = max(1, int(math.ceil(duration * scan_fps)))
    chosen = set()
    if sample_count == 1:
        chosen.add(0)
    else:
        chosen = {round(i * (total_samples - 1) / (sample_count - 1)) for i in range(sample_count)}
    metrics, thumbnails = [], []
    previous_gray = None
    for index in range(total_samples):
        timestamp = min(index / scan_fps, max(0.0, duration - 0.001))
        capture.set(cv2.CAP_PROP_POS_MSEC, timestamp * 1000)
        ok, frame = capture.read()
        if not ok or frame is None:
            continue
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        mean_luma = float(gray.mean())
        dark_fraction = float((gray < 12).mean())
        sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        diff = float(cv2.absdiff(previous_gray, gray).mean()) if previous_gray is not None else None
        # Measure near-black pixels along the perimeter to flag accidental letterboxing/crop failures.
        edge = np.concatenate((gray[:max(1, height // 30), :].ravel(),
                               gray[-max(1, height // 30):, :].ravel(),
                               gray[:, :max(1, width // 30)].ravel(),
                               gray[:, -max(1, width // 30):].ravel()))
        edge_black_fraction = float((edge < 8).mean())
        metrics.append({"timestamp": round(timestamp, 3), "mean_luma": mean_luma,
                        "dark_fraction": dark_fraction, "sharpness": sharpness,
                        "edge_black_fraction": edge_black_fraction,
                        "diff_from_previous": diff})
        if index in chosen:
            target_w, target_h = 216, 384
            scale = min(target_w / width, target_h / height) if width and height else 1.0
            thumb = cv2.resize(frame, (max(1, int(width * scale)), max(1, int(height * scale))))
            canvas = np.zeros((target_h + 30, target_w, 3), dtype=np.uint8)
            x, y = (target_w - thumb.shape[1]) // 2, (target_h - thumb.shape[0]) // 2
            canvas[y:y + thumb.shape[0], x:x + thumb.shape[1]] = thumb
            cv2.putText(canvas, f"{timestamp:.1f}s", (8, target_h + 21),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
            thumbnails.append(canvas)
        previous_gray = gray
    capture.release()
    if not metrics:
        raise RuntimeError("No frames could be decoded for visual QA.")

    edge_black = [s for s in metrics if s["edge_black_fraction"] >= 0.92]
    decode_expected = total_samples
    decode_missed = max(0, decode_expected - len(metrics))
    hard_failures = hard_failures_for_samples(metrics, decode_expected)
    report = {
        "file": str(video),
        "duration_seconds": round(duration, 3),
        "resolution": f"{width}x{height}",
        "scan_fps": scan_fps,
        **summarize_samples(metrics, blur_threshold=blur_threshold, sample_interval=1 / scan_fps),
        "edge_black_frame_count": len(edge_black),
        "decode_missed_samples": decode_missed,
        "hard_failures": hard_failures,
        "contact_sheet": str(contact_sheet) if contact_sheet else None,
        "limitations": [
            "This scan flags dark, soft and near-static frames; it does not understand story or humour.",
            "It does not OCR captions or verify font size, safe areas, face obstruction or overlay collisions.",
            "The contact sheet is a human-review aid, not an automated visual pass.",
        ],
        "passed": not hard_failures,
    }
    if contact_sheet:
        if not thumbnails:
            raise RuntimeError("No representative frames were available for the contact sheet.")
        columns = 3
        rows = math.ceil(len(thumbnails) / columns)
        sheet = np.zeros((rows * 414, columns * 216, 3), dtype=np.uint8)
        for i, thumb in enumerate(thumbnails):
            y, x = (i // columns) * 414, (i % columns) * 216
            sheet[y:y + 414, x:x + 216] = thumb
        contact_sheet.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(contact_sheet), sheet):
            raise RuntimeError(f"Could not write contact sheet: {contact_sheet}")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--json", type=Path, required=True)
    parser.add_argument("--contact-sheet", type=Path)
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument("--scan-fps", type=float, default=2.0)
    parser.add_argument("--blur-threshold", type=float, default=35.0)
    args = parser.parse_args()
    try:
        report = inspect_video(args.video, args.samples, args.scan_fps,
                               args.blur_threshold, args.contact_sheet)
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"VISUAL QA FAILED: {exc}", file=sys.stderr)
        return 1
    print(f"Visual QA sampled {report['sampled_frames']} frames -> {args.json}")
    for failure in report["hard_failures"]:
        print("FAIL:", failure)
    for warning in report["warnings"]:
        print("WARNING:", warning)
    if args.contact_sheet:
        print(f"Contact sheet -> {args.contact_sheet}")
    return 1 if report["hard_failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
