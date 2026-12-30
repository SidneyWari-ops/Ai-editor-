"""Apply only explicitly approved removal intervals from an editorial-intelligence JSON report.

The model's suggestions are never applied implicitly. A human must add both
"approved": true and "operation": "remove" to a recommendation.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path


def approved_removals(report: dict, duration: float) -> list[tuple[float, float]]:
    if not isinstance(report, dict):
        raise ValueError("Edit plan must be a JSON object.")
    recommendations = report.get("edit_recommendations", [])
    if not isinstance(recommendations, list):
        raise ValueError("edit_recommendations must be a list.")
    intervals = []
    for index, item in enumerate(recommendations):
        if not isinstance(item, dict) or item.get("approved") is not True:
            continue
        if item.get("operation") != "remove":
            continue
        try:
            start, end = float(item["start_seconds"]), float(item["end_seconds"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Approved removal #{index + 1} has invalid timestamps.") from exc
        if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start or end > duration:
            raise ValueError(f"Approved removal #{index + 1} is outside the {duration:.3f}s source.")
        intervals.append((start, end))
    intervals.sort()
    merged: list[list[float]] = []
    for start, end in intervals:
        if merged and start <= merged[-1][1] + 0.001:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    if sum(end - start for start, end in merged) >= duration - 0.5:
        raise ValueError("Approved removals would leave less than 0.5 seconds of video.")
    return [(start, end) for start, end in merged]


def keep_expression(removals: list[tuple[float, float]]) -> str:
    if not removals:
        return "1"
    excluded = "+".join(f"between(t\\,{start:.6f}\\,{end:.6f})" for start, end in removals)
    return f"not({excluded})"


def kept_intervals(removals: list[tuple[float, float]], duration: float) -> list[tuple[float, float]]:
    """Return the complement intervals to keep after subtracting sorted, merged removals."""
    if not removals:
        return [(0.0, duration)]
    keeps: list[tuple[float, float]] = []
    cursor = 0.0
    for start, end in removals:
        if start - cursor > 0.001:
            keeps.append((cursor, start))
        cursor = max(cursor, end)
    if duration - cursor > 0.001:
        keeps.append((cursor, duration))
    return keeps


def build_concat_filter(keeps: list[tuple[float, float]], has_audio: bool) -> tuple[str, list[str]]:
    """Build a trim/atrim + concat filtergraph (avoids FFmpeg 8.0/8.0.1 aselect passthrough bug)."""
    if len(keeps) == 1:
        start, end = keeps[0]
        filters = [f"[0:v:0]trim=start={start:.6f}:end={end:.6f},setpts=PTS-STARTPTS[v]"]
        maps = ["-map", "[v]"]
        if has_audio:
            filters.append(f"[0:a:0]atrim=start={start:.6f}:end={end:.6f},asetpts=PTS-STARTPTS[a]")
            maps += ["-map", "[a]"]
        return ";".join(filters), maps

    filters: list[str] = []
    n = len(keeps)
    v_labels = [f"vs{i}" for i in range(n)]
    filters.append(f"[0:v:0]split={n}{''.join(f'[{lbl}]' for lbl in v_labels)}")
    if has_audio:
        a_labels = [f"as{i}" for i in range(n)]
        filters.append(f"[0:a:0]asplit={n}{''.join(f'[{lbl}]' for lbl in a_labels)}")
    concat_inputs: list[str] = []
    for idx, (start, end) in enumerate(keeps):
        filters.append(f"[{v_labels[idx]}]trim=start={start:.6f}:end={end:.6f},setpts=PTS-STARTPTS[v{idx}]")
        concat_inputs.append(f"[v{idx}]")
        if has_audio:
            filters.append(f"[{a_labels[idx]}]atrim=start={start:.6f}:end={end:.6f},asetpts=PTS-STARTPTS[a{idx}]")
            concat_inputs.append(f"[a{idx}]")
    if has_audio:
        filters.append(f"{''.join(concat_inputs)}concat=n={n}:v=1:a=1[v][a]")
        maps = ["-map", "[v]", "-map", "[a]"]
    else:
        filters.append(f"{''.join(concat_inputs)}concat=n={n}:v=1:a=0[v]")
        maps = ["-map", "[v]"]
    return ";".join(filters), maps


def probe_media(path: Path) -> tuple[float, bool]:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type",
         "-of", "json", str(path)],
        check=True, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    data = json.loads(result.stdout)
    duration = float(data["format"]["duration"])
    if duration <= 0:
        raise ValueError("Source duration must be positive.")
    has_audio = any(stream.get("codec_type") == "audio" for stream in data.get("streams", []))
    return duration, has_audio


def apply_plan(video: Path, plan: Path, output: Path) -> list[tuple[float, float]]:
    duration, has_audio = probe_media(video)
    report = json.loads(plan.read_text(encoding="utf-8"))
    removals = approved_removals(report, duration)
    output.parent.mkdir(parents=True, exist_ok=True)
    if not removals:
        shutil.copy2(video, output)
        return removals

    keeps = kept_intervals(removals, duration)
    filter_complex, maps = build_concat_filter(keeps, has_audio)
    command = ["ffmpeg", "-hide_banner", "-y", "-i", str(video),
               "-filter_complex", filter_complex, *maps,
               "-c:v", "libx264", "-preset", "medium", "-crf", "18"]
    if has_audio:
        command += ["-c:a", "aac", "-b:a", "192k"]
    command += ["-movflags", "+faststart", str(output)]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError("FFmpeg approved-edit render failed: " + result.stderr[-2500:])
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("Approved-edit render did not create a non-empty output.")
    return removals


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if not args.video.is_file() or not args.plan.is_file():
            raise FileNotFoundError("Source video and edit plan must both exist.")
        removals = apply_plan(args.video, args.plan, args.out)
    except (OSError, ValueError, RuntimeError, KeyError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        print(f"APPROVED EDIT FAILED: {exc}", file=sys.stderr)
        return 1
    print(f"Approved edit -> {args.out}; removed {len(removals)} interval(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
