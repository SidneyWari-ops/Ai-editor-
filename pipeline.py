"""One-command orchestration for the short-form editing tools.

The pipeline deliberately composes the existing CLIs instead of duplicating their logic.
By default, input is already a selected clip. Use --discover to run Gemini clip selection
first; that mode may produce multiple clips. Optional per-clip caption/effect JSON files
are read from directories and named after each clip's stem.

Examples:
  py -3.12 pipeline.py RAW/clip.mp4 --hook-text "HE THOUGHT HE WON"
  py -3.12 pipeline.py RAW/stream.mp4 --discover --finder-args --top 3 --min-score 8
  py -3.12 pipeline.py RAW/clip.mp4 --captions-dir edit_data/captions --effects-dir edit_data/effects
  py -3.12 pipeline.py RAW/clip.mp4 --layout split --dry-run

Per-clip inputs:
  edit_data/captions/<clip-stem>.json  -> premium_captions word cues [{w,s,e}, ...]
  edit_data/effects/<clip-stem>.json   -> meme_fx cue list

The pipeline never invents a transcript. Caption and effect stages run only when matching
per-clip files exist. A manifest is written even when optional stages are skipped.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class PipelineError(RuntimeError):
    pass


def run_step(label: str, command: list[str], dry_run: bool = False) -> None:
    print(f"\n== {label} ==")
    print(subprocess.list2cmdline(command))
    if dry_run:
        return
    result = subprocess.run(command, cwd=ROOT)
    if result.returncode:
        raise PipelineError(f"{label} failed with exit code {result.returncode}")


def require_tools(discover: bool = False, check_ffmpeg: bool = True) -> None:
    # A dry run only prints the command plan; it should not require the external
    # media binaries to be installed on the machine generating that plan.
    if check_ffmpeg:
        missing = [name for name in ("ffmpeg", "ffprobe") if shutil.which(name) is None]
        if missing:
            raise PipelineError("Missing required executable(s) on PATH: " + ", ".join(missing))
    required = ["auto_reframe.py", "hook_title.py", "premium_captions.py", "meme_fx.py", "media_qa.py", "editorial_qa.py"]
    if discover:
        required.append("clip_finder.py")
    absent = [name for name in required if not (ROOT / name).is_file()]
    if absent:
        raise PipelineError("Missing pipeline script(s): " + ", ".join(absent))


def discover_clips(source: Path, work: Path, finder_args: list[str], dry_run: bool) -> tuple[list[Path], Path]:
    out_dir = work / "discovered"
    cmd = [sys.executable, str(ROOT / "clip_finder.py"), str(source), "--out", str(out_dir), *finder_args]
    run_step("1/6 Gemini clip discovery", cmd, dry_run)
    report = out_dir / source.stem / "report.json"
    if dry_run:
        return [], report
    if not report.is_file():
        raise PipelineError(f"Clip finder did not create its expected report: {report}")
    data = json.loads(report.read_text(encoding="utf-8"))
    clips = [out_dir / source.stem / item["file"] for item in data.get("clips", []) if item.get("file")]
    missing = [str(p) for p in clips if not p.is_file()]
    if missing:
        raise PipelineError("Clip finder report references missing files: " + ", ".join(missing))
    if not clips:
        raise PipelineError("Clip finder returned no clips. Adjust its rubric or thresholds.")
    return clips, report


def process_clip(clip: Path, output_dir: Path, report: Path | None, args, dry_run: bool) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = clip.stem
    current = clip
    steps = []

    vertical = output_dir / f"{stem}_vertical.mp4"
    cmd = [sys.executable, str(ROOT / "auto_reframe.py"), str(current), "--out", str(vertical),
           "--size", args.size, "--layout", args.layout]
    if args.layout == "split":
        cmd += ["--split", str(args.split)]
    run_step(f"Reframe {clip.name}", cmd, dry_run)
    steps.append({"stage": "reframe", "output": str(vertical)})
    current = vertical

    hook_text = args.hook_text
    if report is not None or hook_text:
        hook_out = output_dir / f"{stem}_hook.mp4"
        cmd = [sys.executable, str(ROOT / "hook_title.py"), str(current), "--out", str(hook_out)]
        if report is not None:
            cmd += ["--report", str(report)]
        else:
            cmd += ["--text", hook_text]
        cmd += ["--dur", str(args.hook_duration)]
        run_step(f"Hook title {clip.name}", cmd, dry_run)
        steps.append({"stage": "hook_title", "output": str(hook_out)})
        current = hook_out

    captions_dir = args.captions_dir
    words_file = captions_dir / f"{stem}.json" if captions_dir else None
    if words_file and words_file.is_file():
        caption_track = output_dir / f"{stem}_captions.mov"
        duration = probe_duration(clip) if not dry_run else None
        cmd = [sys.executable, str(ROOT / "premium_captions.py"), "render", str(words_file),
               "--out", str(caption_track)]
        if duration is not None:
            cmd += ["--dur", f"{duration:.3f}"]
        run_step(f"Render captions {clip.name}", cmd, dry_run)
        captioned = output_dir / f"{stem}_captioned.mp4"
        cmd = [sys.executable, str(ROOT / "premium_captions.py"), "burn", str(current),
               str(caption_track), "-o", str(captioned)]
        run_step(f"Burn captions {clip.name}", cmd, dry_run)
        steps.append({"stage": "captions", "source": str(words_file), "output": str(captioned)})
        current = captioned
    elif captions_dir:
        print(f"Skipping captions: no {words_file}")

    effects_dir = args.effects_dir
    cues_file = effects_dir / f"{stem}.json" if effects_dir else None
    if cues_file and cues_file.is_file():
        effected = output_dir / f"{stem}_fx.mp4"
        cmd = [sys.executable, str(ROOT / "meme_fx.py"), str(current), str(cues_file), "--out", str(effected)]
        run_step(f"Effects {clip.name}", cmd, dry_run)
        steps.append({"stage": "effects", "source": str(cues_file), "output": str(effected)})
        current = effected
    elif effects_dir:
        print(f"Skipping effects: no {cues_file}")

    qa_json = output_dir / f"{stem}_qa.json"
    try:
        qa_width, qa_height = (int(v) for v in args.size.lower().split("x"))
    except ValueError as exc:
        raise PipelineError(f"Invalid --size {args.size!r}; expected WIDTHxHEIGHT") from exc
    cmd = [sys.executable, str(ROOT / "media_qa.py"), str(current), "--json", str(qa_json),
           "--min-width", str(qa_width), "--min-height", str(qa_height)]
    if args.scan_events:
        cmd += ["--scan-events", "--scan-audio-levels"]
    if args.allow_no_audio:
        cmd.append("--allow-no-audio")
    run_step(f"Final technical QA {clip.name}", cmd, dry_run)
    steps.append({"stage": "qa", "input": str(current), "report": str(qa_json)})

    editorial_json = output_dir / f"{stem}_editorial_qa.json"
    editorial_cmd = [sys.executable, str(ROOT / "editorial_qa.py"), str(current), "--json", str(editorial_json)]
    if words_file and words_file.is_file():
        editorial_cmd += ["--captions", str(words_file)]
    if args.scan_events:
        editorial_cmd.append("--scan-audio")
    run_step(f"Editorial timing QA {clip.name}", editorial_cmd, dry_run)
    steps.append({"stage": "editorial_qa", "report": str(editorial_json)})
    return {"source": str(clip), "final": str(current), "steps": steps,
            "qa_report": str(qa_json), "editorial_qa_report": str(editorial_json)}


def probe_duration(path: Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True,
    )
    return float(result.stdout.strip())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path, help="existing clip, or long source when --discover is used")
    ap.add_argument("--discover", action="store_true", help="run clip_finder first (requires GEMINI_API_KEY)")
    ap.add_argument("--finder-args", nargs=argparse.REMAINDER, default=[], help="extra clip_finder arguments after --finder-args")
    ap.add_argument("--out", type=Path, default=ROOT / "Done" / "pipeline")
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--layout", choices=["follow", "split"], default="follow")
    ap.add_argument("--split", type=float, default=0.4)
    ap.add_argument("--hook-text", help="manual title for a single input clip; discovery uses report caption_idea")
    ap.add_argument("--hook-duration", type=float, default=3.0)
    ap.add_argument("--captions-dir", type=Path, help="folder with <clip-stem>.json word-timing files")
    ap.add_argument("--effects-dir", type=Path, help="folder with <clip-stem>.json meme_fx cue files")
    ap.add_argument("--scan-events", action="store_true", help="QA scan for long black frames and silence")
    ap.add_argument("--allow-no-audio", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print the plan without running tools")
    args = ap.parse_args()

    source = args.video.resolve()
    if not source.is_file():
        ap.error(f"input video not found: {source}")
    if args.hook_text and args.discover:
        ap.error("--hook-text is for a single clip; discovery titles come from the clip_finder report")
    if args.layout == "split" and not 0.1 < args.split < 0.9:
        ap.error("--split must be between 0.1 and 0.9")
    try:
        require_tools(args.discover, check_ffmpeg=not args.dry_run)
        work = args.out.resolve()
        work.mkdir(parents=True, exist_ok=True)
        report = None
        if args.discover:
            clips, report = discover_clips(source, work, args.finder_args, args.dry_run)
            if args.dry_run:
                clips = []
                print("Dry run: downstream clip list will be populated from the discovery report.")
        else:
            clips = [source]
        results = []
        for clip in clips:
            result = process_clip(clip, work / clip.stem, report, args, args.dry_run)
            results.append(result)
        manifest = {
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "source": str(source), "discovery": args.discover,
            "dry_run": args.dry_run, "results": results,
            "note": "Review the rendered video visually and listen to the full audio before publishing.",
        }
        manifest_path = work / "pipeline_manifest.json"
        if not args.dry_run:
            manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(f"\nPipeline {'plan' if args.dry_run else 'manifest'}: {manifest_path}")
        return 0
    except (PipelineError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"PIPELINE FAILED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
