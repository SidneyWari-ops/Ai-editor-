"""Deterministic pacing, beat-grid and face-aware punch-in suggestions.

This tool is advisory. It never modifies source media. Silence removals and punch-ins
are written as reviewable recommendations; apply removals only through the existing
human-approved edit-plan workflow. Punch-in boxes can be passed to zoom_box.py apply.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

try:
    import cv2
except ImportError:  # audio-only analysis remains available
    cv2 = None


def probe(path: Path) -> dict:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,width,height", "-of", "json", str(path)],
        check=True, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    data = json.loads(result.stdout)
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    audio = any(s.get("codec_type") == "audio" for s in data.get("streams", []))
    if not video:
        raise ValueError("Input has no video stream.")
    duration = float(data["format"]["duration"])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Input duration must be finite and positive.")
    return {"duration": duration, "width": int(video["width"]),
            "height": int(video["height"]), "has_audio": audio}


def decode_audio_envelope(path: Path, sample_rate: int = 11025, hop_seconds: float = 0.02) -> np.ndarray:
    """Decode mono float audio and return short-window RMS values."""
    if sample_rate <= 0 or not math.isfinite(hop_seconds) or hop_seconds <= 0:
        raise ValueError("sample_rate and hop_seconds must be positive and finite.")
    command = ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1",
               "-ar", str(sample_rate), "-f", "f32le", "pipe:1"]
    result = subprocess.run(command, check=True, capture_output=True)
    samples = np.frombuffer(result.stdout, dtype="<f4")
    if samples.size == 0:
        return np.zeros(0, dtype=np.float32)
    hop = max(1, int(sample_rate * hop_seconds))
    usable = samples[: samples.size // hop * hop]
    if usable.size == 0:
        return np.zeros(0, dtype=np.float32)
    frames = usable.reshape(-1, hop)
    return np.sqrt(np.mean(frames * frames, axis=1) + 1e-12)


def detect_beats(envelope: np.ndarray, hop_seconds: float = 0.02) -> dict:
    """Estimate a plausible beat grid from RMS novelty autocorrelation."""
    if not math.isfinite(hop_seconds) or hop_seconds <= 0:
        raise ValueError("hop_seconds must be positive and finite.")
    envelope = np.asarray(envelope, dtype=np.float64)
    if envelope.ndim != 1:
        raise ValueError("Audio envelope must be one-dimensional.")
    if not np.all(np.isfinite(envelope)):
        raise ValueError("Audio envelope contains non-finite values.")
    if envelope.size < 100:
        return {"bpm": None, "confidence": 0.0, "beats_seconds": []}
    novelty = np.maximum(0.0, np.diff(envelope, prepend=envelope[0]))
    novelty -= float(np.mean(novelty))
    if float(np.std(novelty)) < 1e-5:
        return {"bpm": None, "confidence": 0.0, "beats_seconds": []}
    min_lag = max(1, round(60 / 200 / hop_seconds))
    max_lag = min(len(novelty) // 2, round(60 / 60 / hop_seconds))
    if max_lag <= min_lag:
        return {"bpm": None, "confidence": 0.0, "beats_seconds": []}
    # FFT autocorrelation keeps long recordings practical (O(n log n), not O(n^2)).
    fft_size = 1 << (2 * len(novelty) - 1).bit_length()
    spectrum = np.fft.rfft(novelty, n=fft_size)
    corr = np.fft.irfft(spectrum * np.conjugate(spectrum), n=fft_size)[:len(novelty)]
    base = float(corr[0]) or 1.0
    candidates = corr[min_lag:max_lag + 1] / base
    best_lag = min_lag + int(np.argmax(candidates))
    confidence = float(candidates[best_lag - min_lag])
    if not math.isfinite(confidence) or confidence < 0.08:
        return {"bpm": None, "confidence": max(0.0, confidence), "beats_seconds": []}
    period = best_lag * hop_seconds
    # Select the strongest phase in the first beat period, then preserve a stable grid.
    phase_scores = [float(np.sum(novelty[offset::best_lag])) for offset in range(best_lag)]
    phase = int(np.argmax(phase_scores))
    beats = [round(t * hop_seconds, 3) for t in range(phase, len(novelty), best_lag)]
    bpm = 60.0 / period
    if bpm > 150:  # common half-time ambiguity; keep the slower musical pulse
        bpm /= 2
        beats = beats[::2]
    return {"bpm": round(bpm, 1), "confidence": round(confidence, 3),
            "beats_seconds": beats}


def detect_silences(path: Path, minimum: float = 0.55, noise_db: float = -42.0) -> list[dict]:
    command = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
               "-af", f"silencedetect=noise={noise_db}dB:d={minimum}",
               "-f", "null", "-"]
    result = subprocess.run(command, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError(result.stderr[-2000:] or "FFmpeg silence scan failed")
    starts: list[float] = []
    silences = []
    for line in result.stderr.splitlines():
        start = re.search(r"silence_start:\s*([\d.]+)", line)
        end = re.search(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)", line)
        if start:
            starts.append(float(start.group(1)))
        if end:
            finish, length = float(end.group(1)), float(end.group(2))
            beginning = starts.pop(0) if starts else max(0.0, finish - length)
            silences.append({"start_seconds": round(beginning, 3),
                             "end_seconds": round(finish, 3),
                             "duration_seconds": round(length, 3)})
    return silences


def detect_face_punchins(path: Path, duration: float, width: int, height: int,
                         sample_fps: float = 1.5, max_suggestions: int = 8) -> list[dict]:
    """Sample faces and suggest stable, source-pixel zoom boxes around clear subjects."""
    if not math.isfinite(sample_fps) or not 0.25 <= sample_fps <= 5:
        raise ValueError("sample_fps must be finite and between 0.25 and 5.")
    if not math.isfinite(duration) or duration <= 0 or width <= 0 or height <= 0:
        raise ValueError("Video duration and dimensions must be positive and finite.")
    if max_suggestions < 0:
        raise ValueError("max_suggestions cannot be negative.")
    if cv2 is None:
        return []
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError("OpenCV could not open the input video for face sampling.")
    detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    if detector.empty():
        cap.release()
        return []
    step = 1.0 / sample_fps
    samples = []
    t = 0.0
    try:
        while t < duration:
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, frame = cap.read()
            if ok and frame is not None:
                h, w = frame.shape[:2]
                scale = min(1.0, 640 / max(w, h))
                small = cv2.resize(frame, (max(1, int(w * scale)), max(1, int(h * scale)))) if scale < 1 else frame
                gray = cv2.equalizeHist(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY))
                faces = detector.detectMultiScale(gray, 1.1, 5, minSize=(28, 28))
                if len(faces):
                    x, y, fw, fh = max(faces, key=lambda r: r[2] * r[3])
                    factor = 1 / scale
                    box_w = min(width, max(fw * factor * 2.8, width * 0.22))
                    box_h = min(height, max(fh * factor * 3.0, height * 0.22))
                    cx, cy = (x + fw / 2) * factor, (y + fh / 2) * factor
                    bx = min(max(0.0, cx - box_w / 2), width - box_w)
                    by = min(max(0.0, cy - box_h / 2), height - box_h)
                    samples.append({"t": t, "box": [round(bx), round(by), round(box_w), round(box_h)]})
            t += step
    finally:
        cap.release()

    # Merge nearby samples into coarse stable windows; avoid rapid zoom chatter.
    windows = []
    for sample in samples:
        if windows and sample["t"] - windows[-1]["last_t"] <= 1.5:
            windows[-1]["last_t"] = sample["t"]
            windows[-1]["boxes"].append(sample["box"])
        else:
            windows.append({"start": sample["t"], "last_t": sample["t"], "boxes": [sample["box"]]})
    suggestions = []
    for window in windows:
        if window["last_t"] - window["start"] < 1.0:
            continue
        boxes = np.asarray(window["boxes"], dtype=float)
        x, y, bw, bh = np.median(boxes, axis=0)
        start = max(0.0, window["start"] - 0.15)
        end = min(duration, window["last_t"] + 0.6)
        if end - start < 0.8:
            continue
        suggestions.append({
            "operation": "punch_in", "approved": False,
            "start_seconds": round(start, 3), "end_seconds": round(end, 3),
            "zoom_box": [int(x), int(y), int(bw), int(bh)],
            "zoom_command": "python zoom_box.py apply INPUT.mp4 --zoom "
                            + ",".join(str(v) for v in [round(start, 2), round(end, 2), int(x), int(y), int(bw), int(bh)]),
            "reason": "A face remained visible across multiple samples; review this crop for an emphasis punch-in.",
            "priority": "medium",
        })
    return sorted(suggestions, key=lambda item: item["start_seconds"])[:max_suggestions]


def analyse(path: Path, sample_fps: float = 1.5) -> dict:
    meta = probe(path)
    beats = {"bpm": None, "confidence": 0.0, "beats_seconds": []}
    silences = []
    if meta["has_audio"]:
        beats = detect_beats(decode_audio_envelope(path))
        silences = detect_silences(path)
    punchins = detect_face_punchins(path, meta["duration"], meta["width"], meta["height"], sample_fps)
    recommendations = []
    for silence in silences:
        if silence["duration_seconds"] >= 0.75:
            recommendations.append({
                "operation": "remove", "approved": False,
                "start_seconds": silence["start_seconds"], "end_seconds": silence["end_seconds"],
                "reason": "Potential dead air detected by audio silence scan; check for intentional dramatic pauses.",
                "priority": "medium",
            })
    recommendations.extend(punchins)
    return {
        "schema_version": 1, "source": str(path), "media": meta,
        "audio_analysis": {"beat_grid": beats, "silences": silences},
        "face_punch_in_suggestions": punchins,
        "edit_recommendations": recommendations,
        "validation": {"requires_human_approval": True,
                       "note": "Beat grids and face detections are heuristic. Review every suggested edit; nothing is applied automatically."},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sample-fps", type=float, default=1.5)
    args = parser.parse_args()
    if not args.video.is_file():
        parser.error(f"video not found: {args.video}")
    if not math.isfinite(args.sample_fps) or not 0.25 <= args.sample_fps <= 5:
        parser.error("--sample-fps must be finite and between 0.25 and 5")
    if args.out.resolve() == args.video.resolve():
        parser.error("--out must differ from the input video; source media is never overwritten")
    try:
        report = analyse(args.video, args.sample_fps)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"SMART EDIT ANALYSIS FAILED: {exc}", file=sys.stderr)
        return 1
    print(f"Smart edit report -> {args.out}")
    print(f"Beat estimate: {report['audio_analysis']['beat_grid']['bpm'] or 'unavailable'} BPM; "
          f"{len(report['audio_analysis']['silences'])} silence(s); "
          f"{len(report['face_punch_in_suggestions'])} punch-in suggestion(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
