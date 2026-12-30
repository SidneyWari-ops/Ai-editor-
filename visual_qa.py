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


def box_overlap_ratio(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> float:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ix1, iy1 = max(ax, bx), max(ay, by)
    ix2, iy2 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
    return max(0, ix2 - ix1) * max(0, iy2 - iy1) / max(1, aw * ah)

def assess_overlay_boxes(text_boxes, face_boxes, width: int, height: int) -> dict:
    unsafe, small, overlaps = [], [], []
    for index, (x, y, w, h) in enumerate(text_boxes):
        if x < width * 0.04 or x + w > width * 0.88 or y < height * 0.06 or y + h > height * 0.84:
            unsafe.append(index)
        if h < height * 0.015:
            small.append(index)
        for face_index, face in enumerate(face_boxes):
            if box_overlap_ratio((x, y, w, h), face) >= 0.15:
                overlaps.append({'text_box': index, 'face_box': face_index})
    return {'text_box_count': len(text_boxes), 'face_box_count': len(face_boxes),
            'unsafe_text_box_indices': unsafe, 'possibly_small_text_box_indices': small,
            'face_overlap_candidates': overlaps}

def inspect_overlay_frame(frame, cv2, width: int, height: int) -> dict:
    result = {'ocr_available': False, 'face_detector_available': False,
              'text_boxes': [], 'face_boxes': [], 'warnings': []}
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    face_boxes = []
    cascade_path = Path(cv2.data.haarcascades) / 'haarcascade_frontalface_default.xml'
    detector = cv2.CascadeClassifier(str(cascade_path))
    if not detector.empty():
        faces = detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5,
                                          minSize=(max(24, width // 40), max(24, height // 40)))
        face_boxes = [tuple(int(v) for v in box) for box in faces]
        result['face_detector_available'] = True
    text_boxes = []
    try:
        import pytesseract
        data = pytesseract.image_to_data(gray, output_type=pytesseract.Output.DICT, config='--psm 11')
        for i, raw in enumerate(data.get('text', [])):
            word = str(raw).strip()
            try:
                confidence = float(data['conf'][i])
            except (ValueError, TypeError, KeyError):
                confidence = -1
            if word and confidence >= 35:
                text_boxes.append((int(data['left'][i]), int(data['top'][i]),
                                   int(data['width'][i]), int(data['height'][i])))
        result['ocr_available'] = True
    except ImportError:
        result['warnings'].append('OCR unavailable: install pytesseract and the Tesseract OCR engine')
    except Exception as exc:
        if exc.__class__.__name__ == 'TesseractNotFoundError':
            result['warnings'].append('OCR unavailable: install the Tesseract OCR engine')
        else:
            result['warnings'].append('OCR scan failed: ' + str(exc))
    result.update(assess_overlay_boxes(text_boxes, face_boxes, width, height))
    result['text_boxes'] = text_boxes
    result['face_boxes'] = face_boxes
    if result['unsafe_text_box_indices']:
        result['warnings'].append('Detected text near platform UI/edge exclusion zones; inspect placement')
    if result['possibly_small_text_box_indices']:
        result['warnings'].append('Detected text may be too small on a phone screen')
    if result['face_overlap_candidates']:
        result['warnings'].append('Detected text may overlap a face; inspect contact sheet')
    return result

def semantic_review_template() -> dict:
    return {'status': 'human_review_required',
            'scores': {'hook_clarity_1_to_5': None, 'moment_context_1_to_5': None,
                       'pacing_1_to_5': None, 'payoff_strength_1_to_5': None,
                       'caption_accuracy_1_to_5': None, 'shareability_1_to_5': None},
            'review_questions': [
                'Is the premise understandable in the first second without prior context?',
                'Does every cut add information, escalation, or a reaction?',
                'Does the payoff land before the ending, without cutting off the reaction?',
                'Are names, slang, and on-screen captions factually correct?',
                'Would a viewer unfamiliar with the creator understand why this is interesting?'],
            'note': 'Story, humour and factual meaning require human or separately validated multimodal review.'}

def inspect_video(video: Path, sample_count: int = 12, scan_fps: float = 2.0,
                  blur_threshold: float = 35.0, contact_sheet: Path | None = None,
                  overlay_scan: bool = True) -> dict:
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
    metrics, thumbnails, overlay_reports = [], [], []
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
            if overlay_scan:
                overlay_reports.append({'timestamp': round(timestamp, 3), **inspect_overlay_frame(frame, cv2, width, height)})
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
        "overlay_scan": {"enabled": overlay_scan, "frames": overlay_reports,
                          "ocr_frames_available": sum(1 for item in overlay_reports if item["ocr_available"]),
                          "face_detection_frames_available": sum(1 for item in overlay_reports if item["face_detector_available"])},
        "semantic_review": semantic_review_template(),
        "limitations": [
            "OCR and face detection are heuristic; false positives and missed detections are possible.",
            "Text-face intersections are candidates for human inspection, not proof of obstruction.",
            "Story, humour, context and hook/payoff quality require human or separately validated multimodal review.",
            "The contact sheet is a human-review aid, not an automated editorial pass.",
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
    parser.add_argument("--no-overlay-scan", action="store_true", help="skip optional OCR and face-box analysis")
    args = parser.parse_args()
    try:
        report = inspect_video(args.video, args.samples, args.scan_fps,
                               args.blur_threshold, args.contact_sheet,
                               overlay_scan=not args.no_overlay_scan)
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
