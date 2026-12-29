"""Deterministic editorial checks for short-form exports.

This is a measurable warning system, not an AI judge of humour, story or payoff.
It checks word-cue timing, ordering, reading pace/coverage and opening silence.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def load_cues(path: Path, duration: float, max_gap: float = 1.25,
              max_reading_speed: float = 5.5) -> dict:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("caption JSON must be a list of word cue objects")
    errors, warnings, cues = [], [], []
    previous_start = None
    out_of_order = 0
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            errors.append(f"cue {index}: expected an object")
            continue
        try:
            word = str(item["w"]).strip()
            start, end = float(item["s"]), float(item["e"])
        except (KeyError, TypeError, ValueError):
            errors.append(f"cue {index}: expected w (text), s (start), and e (end)")
            continue
        if not word:
            errors.append(f"cue {index}: empty word")
        if start < 0 or end <= start:
            errors.append(f"cue {index}: invalid interval {start:g}-{end:g}s")
        if end > duration + 0.05:
            errors.append(f"cue {index}: ends after video ({end:.2f}s > {duration:.2f}s)")
        if previous_start is not None and start < previous_start:
            out_of_order += 1
        previous_start = start
        cues.append({"w": word, "s": start, "e": end})

    if out_of_order:
        errors.append(f"{out_of_order} cue(s) are out of chronological order in the source JSON")
    cues.sort(key=lambda cue: (cue["s"], cue["e"]))
    overlaps, large_gaps = [], []
    for previous, current in zip(cues, cues[1:]):
        delta = current["s"] - previous["e"]
        if delta < -0.03:
            overlaps.append(round(-delta, 3))
        elif delta > max_gap:
            large_gaps.append({"start": round(previous["e"], 3),
                               "end": round(current["s"], 3), "duration": round(delta, 3)})
    if overlaps:
        warnings.append(f"{len(overlaps)} overlapping caption transition(s)")
    if large_gaps:
        warnings.append(f"{len(large_gaps)} caption gap(s) exceed {max_gap:g}s")
    if not cues:
        warnings.append("no usable caption cues found")

    word_count = sum(len(cue["w"].split()) for cue in cues)
    speaking_span = max(0.0, cues[-1]["e"] - cues[0]["s"]) if cues else 0.0
    reading_speed = word_count / speaking_span if speaking_span > 0 else None
    if reading_speed is not None and reading_speed > max_reading_speed:
        warnings.append(
            f"caption pace is {reading_speed:.1f} words/sec (guideline max {max_reading_speed:.1f})"
        )
    return {
        "cue_count": len(cues),
        "word_count": word_count,
        "reading_speed_words_per_second": round(reading_speed, 2) if reading_speed is not None else None,
        "overlap_count": len(overlaps),
        "out_of_order_count": out_of_order,
        "large_gaps": large_gaps,
        "first_caption_seconds": round(cues[0]["s"], 3) if cues else None,
        "last_caption_seconds": round(cues[-1]["e"], 3) if cues else None,
        "errors": errors,
        "warnings": warnings,
    }


def opening_silence(path: Path, threshold_db: float = -45.0) -> float | None:
    command = [
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
        "-map", "0:a:0", "-af", f"silencedetect=noise={threshold_db}dB:d=0.05",
        "-f", "null", "-",
    ]
    result = subprocess.run(command, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError(result.stderr[-1500:] or "FFmpeg silence scan failed")
    match = re.search(r"silence_start: 0(?:\.0+)?\\s*\\n.*?silence_end: ([\\d.]+)", result.stderr, re.S)
    return float(match.group(1)) if match else 0.0


def inspect(path: Path, captions: Path | None = None, scan_audio: bool = False,
            max_opening_silence: float = 1.0, max_caption_gap: float = 1.25,
            max_reading_speed: float = 5.5) -> dict:
    if not path.is_file():
        raise FileNotFoundError(path)
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type",
         "-of", "json", str(path)], check=True, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    metadata = json.loads(probe.stdout)
    duration = float(metadata.get("format", {}).get("duration", 0))
    has_audio = any(s.get("codec_type") == "audio" for s in metadata.get("streams", []))
    report = {"file": str(path), "duration_seconds": round(duration, 3),
              "has_audio": has_audio, "caption_analysis": None,
              "opening_silence_seconds": None, "errors": [], "warnings": []}
    if captions:
        if not captions.is_file():
            report["warnings"].append(f"caption file not found: {captions}")
        else:
            report["caption_analysis"] = load_cues(
                captions, duration, max_caption_gap, max_reading_speed
            )
            report["errors"].extend(report["caption_analysis"]["errors"])
            report["warnings"].extend(report["caption_analysis"]["warnings"])
    if scan_audio:
        if not has_audio:
            report["warnings"].append("opening silence scan skipped: no audio stream")
        else:
            silence = opening_silence(path)
            report["opening_silence_seconds"] = round(silence, 3)
            if silence > max_opening_silence:
                report["warnings"].append(
                    f"opening silence is {silence:.2f}s (threshold {max_opening_silence:.2f}s)")
    report["passed"] = not report["errors"]
    report["note"] = ("Timing checks cannot judge transcript accuracy, visual caption readability, "
                      "whether a hook is compelling, or whether the story/payoff is entertaining.")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video", type=Path)
    ap.add_argument("--captions", type=Path, help="premium_captions word-cue JSON")
    ap.add_argument("--scan-audio", action="store_true", help="measure leading silence using FFmpeg")
    ap.add_argument("--max-opening-silence", type=float, default=1.0)
    ap.add_argument("--max-caption-gap", type=float, default=1.25)
    ap.add_argument("--max-reading-speed", type=float, default=5.5,
                    help="warn when average caption pace exceeds this words/second")
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()
    try:
        report = inspect(args.video, args.captions, args.scan_audio,
                         args.max_opening_silence, args.max_caption_gap,
                         args.max_reading_speed)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"Editorial QA could not complete: {exc}", file=sys.stderr)
        return 2
    print(f"{'PASS' if report['passed'] else 'FAIL'}  {report['file']}")
    for warning in report["warnings"]:
        print("WARNING:", warning)
    for error in report["errors"]:
        print("ERROR:", error)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"JSON report -> {args.json}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
