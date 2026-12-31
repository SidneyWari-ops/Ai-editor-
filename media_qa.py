"""Technical quality checks for short-form video exports.

Checks container/stream metadata with ffprobe and optionally scans for long black
frames and silence with FFmpeg. This is a technical gate, not an editorial review.

Examples:
  py -3.12 media_qa.py Done/final.mp4
  py -3.12 media_qa.py Done/final.mp4 --min-duration 8 --max-duration 60
  py -3.12 media_qa.py Done/final.mp4 --json Done/final_qa.json

Exit codes: 0 = no errors (warnings may exist), 1 = technical errors, 2 = tool/input failure.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")


def probe(path: Path) -> dict:
    result = run([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration,format_name,size:stream=index,codec_type,codec_name,width,height,avg_frame_rate,sample_rate,channels",
        "-of", "json", str(path),
    ])
    return json.loads(result.stdout)


def scan_events(path: Path, black_min: float, silence_min: float) -> tuple[list[dict], list[dict]]:
    filters = []
    if black_min > 0:
        filters.append(f"blackdetect=d={black_min}:pix_th=0.10")
    if silence_min > 0:
        filters.append(f"silencedetect=n=-45dB:d={silence_min}")
    if not filters:
        return [], []
    # Video and audio filters are independent; FFmpeg applies each to its stream type.
    vf = [f for f in filters if f.startswith("blackdetect")]
    af = [f for f in filters if f.startswith("silencedetect")]
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-map", "0:v:0?"]
    if vf:
        cmd += ["-vf", ",".join(vf)]
    if af:
        cmd += ["-map", "0:a:0?", "-af", ",".join(af)]
    cmd += ["-f", "null", "-"]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = result.stderr
    if result.returncode:
        raise RuntimeError(log[-2000:] or f"FFmpeg exited {result.returncode}")
    blacks = []
    for m in re.finditer(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)", log):
        blacks.append({"start": float(m.group(1)), "end": float(m.group(2)), "duration": float(m.group(3))})
    silences = []
    starts = []
    for line in log.splitlines():
        m = re.search(r"silence_start: ([\d.]+)", line)
        if m:
            starts.append(float(m.group(1)))
        m = re.search(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", line)
        if m:
            start = starts.pop(0) if starts else max(0.0, float(m.group(1)) - float(m.group(2)))
            silences.append({"start": start, "end": float(m.group(1)), "duration": float(m.group(2))})
    return blacks, silences



def scan_loudness(path: Path) -> dict:
    """Measure integrated loudness and true peak with FFmpeg loudnorm's analysis pass."""
    command = [
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
        "-map", "0:a:0", "-af",
        "loudnorm=I=-14:TP=-1.0:LRA=11:print_format=json",
        "-f", "null", "-",
    ]
    result = subprocess.run(command, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError(result.stderr[-2000:] or "FFmpeg loudness scan failed")
    match = re.search(r'\{\s*"input_i".*?\}', result.stderr, re.S)
    if not match:
        raise RuntimeError("FFmpeg loudnorm did not return its measurement JSON")
    data = json.loads(match.group(0))
    def number(key):
        value = data.get(key)
        try:
            parsed = float(value)
            return parsed if math.isfinite(parsed) and parsed > -99 else None
        except (TypeError, ValueError):
            return None
    return {
        "integrated_lufs": number("input_i"),
        "true_peak_dbtp": number("input_tp"),
        "loudness_range_lu": number("input_lra"),
        "measurement_threshold_lufs": number("input_thresh"),
    }


def inspect(path: Path, args) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"Input video not found: {path}")
    metadata = probe(path)
    streams = metadata.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    errors, warnings, checks = [], [], []
    def check(name, ok, detail, severity="error"):
        checks.append({"name": name, "status": "pass" if ok else severity, "detail": detail})
        if not ok:
            (errors if severity == "error" else warnings).append(f"{name}: {detail}")

    check("video_stream", video is not None, "Video stream present" if video else "No video stream")
    if video:
        w, h = int(video.get("width", 0)), int(video.get("height", 0))
        check("resolution", w >= args.min_width and h >= args.min_height,
              f"{w}x{h}; minimum {args.min_width}x{args.min_height}")
        ratio = w / h if h else 0
        vertical = 0.52 <= ratio <= 0.60
        check("aspect_ratio", vertical, f"{w}:{h} ({ratio:.4f}); expected vertical 9:16", "warning" if args.allow_nonvertical else "error")
        if not vertical and args.allow_nonvertical:
            errors = [e for e in errors if not e.startswith("aspect_ratio:")]
            warnings.append("aspect_ratio: Non-vertical output explicitly allowed")
        check("video_codec", video.get("codec_name") in {"h264", "hevc", "av1"},
              f"codec={video.get('codec_name')}; expected H.264, HEVC, or AV1", "warning")
        check("frame_rate", video.get("avg_frame_rate") not in {None, "0/0"},
              f"avg_frame_rate={video.get('avg_frame_rate')}")
    else:
        w = h = 0
    check("audio_stream", audio is not None, "Audio stream present" if audio else "No audio stream", "warning" if args.allow_no_audio else "error")
    if not audio and args.allow_no_audio:
        errors = [e for e in errors if not e.startswith("audio_stream:")]
        warnings.append("audio_stream: No audio stream (explicitly allowed)")
    try:
        duration = float(metadata.get("format", {}).get("duration", 0))
    except (TypeError, ValueError):
        duration = 0.0
    check("duration", args.min_duration <= duration <= args.max_duration,
          f"{duration:.2f}s; expected {args.min_duration:g}-{args.max_duration:g}s")
    size = int(metadata.get("format", {}).get("size", 0) or 0)
    check("file_size", size > 0, f"{size:,} bytes")
    audio_levels = None
    if args.scan_audio_levels:
        if audio:
            audio_levels = scan_loudness(path)
            true_peak = audio_levels.get("true_peak_dbtp")
            if true_peak is None:
                check("true_peak_measurement", False,
                      "FFmpeg did not produce a finite true-peak measurement", "warning")
            else:
                check("true_peak_headroom", true_peak <= args.max_true_peak,
                      f"{true_peak:.1f} dBTP; preferred ceiling {args.max_true_peak:.1f} dBTP",
                      "warning")
        else:
            check("audio_level_measurement", False,
                  "No audio stream; loudness and true-peak scan skipped", "warning")
    blacks, silences = scan_events(path, args.black_min, args.silence_min) if args.scan_events else ([], [])
    if args.scan_events:
        long_blacks = [x for x in blacks if x["duration"] >= args.black_min]
        long_silences = [x for x in silences if x["duration"] >= args.silence_min]
        check("black_frames", not long_blacks, f"{len(long_blacks)} black segment(s) >= {args.black_min:g}s", "warning")
        check("silence", not long_silences or not audio, f"{len(long_silences)} silence segment(s) >= {args.silence_min:g}s", "warning")
    return {
        "file": str(path), "duration_seconds": round(duration, 3), "resolution": [w, h],
        "video_codec": video.get("codec_name") if video else None,
        "audio_codec": audio.get("codec_name") if audio else None,
        "size_bytes": size, "checks": checks, "errors": errors, "warnings": warnings,
        "black_segments": blacks, "silence_segments": silences, "audio_levels": audio_levels,
        "passed": not errors,
        "note": "Technical checks cannot judge hook strength, caption readability, story clarity, or copyright status.",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--min-width", type=int, default=1080)
    ap.add_argument("--min-height", type=int, default=1920)
    ap.add_argument("--min-duration", type=float, default=5)
    ap.add_argument("--max-duration", type=float, default=180)
    ap.add_argument("--allow-nonvertical", action="store_true")
    ap.add_argument("--allow-no-audio", action="store_true")
    ap.add_argument("--scan-events", action="store_true", help="scan for long black frames and silence (slower)")
    ap.add_argument("--scan-audio-levels", action="store_true", help="measure integrated LUFS and true peak (slower)")
    ap.add_argument("--max-true-peak", type=float, default=-1.0,
                    help="warn when measured true peak exceeds this dBTP ceiling (default: -1.0)")
    ap.add_argument("--black-min", type=float, default=0.5)
    ap.add_argument("--silence-min", type=float, default=1.0)
    ap.add_argument("--json", type=Path, help="also write the complete report to this path")
    args = ap.parse_args()
    try:
        report = inspect(args.video, args)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"QA could not complete: {exc}", file=sys.stderr)
        return 2
    print(f"{'PASS' if report['passed'] else 'FAIL'}  {report['file']}")
    print(f"{report['duration_seconds']:.2f}s | {report['resolution'][0]}x{report['resolution'][1]} | "
          f"video={report['video_codec']} | audio={report['audio_codec'] or 'none'} | {report['size_bytes']:,} bytes")
    for item in report["checks"]:
        print(f"[{item['status'].upper()}] {item['name']}: {item['detail']}")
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
