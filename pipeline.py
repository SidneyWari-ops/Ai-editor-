"""One-command orchestration for short-form editing tools, with resumable stage checkpoints."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".m4v", ".avi", ".webm"}


class PipelineError(RuntimeError):
    pass


def atomic_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temporary.replace(path)


def file_signature(path: Path) -> dict:
    try:
        stat = path.stat()
    except OSError:
        return {"path": str(path), "exists": False}
    return {"path": str(path.resolve()), "exists": True, "size": stat.st_size,
            "mtime_ns": stat.st_mtime_ns}


def stage_fingerprint(command: list[str], inputs: list[Path]) -> str:
    tool_files = [Path(part) for part in command if str(part).endswith(".py") and Path(part).is_file()]
    payload = {"command": command, "inputs": [file_signature(p) for p in inputs],
               "tool_files": [file_signature(p) for p in tool_files]}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def run_step(label: str, command: list[str], dry_run: bool = False) -> None:
    print(f"\n== {label} ==")
    print(subprocess.list2cmdline(command))
    if dry_run:
        return
    result = subprocess.run(command, cwd=ROOT)
    if result.returncode:
        raise PipelineError(f"{label} failed with exit code {result.returncode}")


def run_stage(label: str, command: list[str], output: Path, inputs: list[Path],
              state: dict, state_path: Path, resume: bool, dry_run: bool = False,
              extra_outputs: list[Path] | None = None, execute=None) -> bool:
    """Run one stage, or reuse its output only when command and input signatures still match."""
    fingerprint = stage_fingerprint(command, inputs)
    stages = state.setdefault("stages", {})
    previous = stages.get(label, {})
    extra_outputs = extra_outputs or []
    extra_signatures = {str(path): file_signature(path) for path in extra_outputs}
    reusable = (
        resume and previous.get("status") == "completed"
        and previous.get("fingerprint") == fingerprint
        and output.is_file() and output.stat().st_size > 0
        and previous.get("output_signature") == file_signature(output)
        and previous.get("extra_output_signatures", {}) == extra_signatures
        and all(path.is_file() and path.stat().st_size > 0 for path in extra_outputs)
    )
    print(f"\n== {label} ==")
    print(subprocess.list2cmdline(command))
    if reusable:
        print(f"RESUME: reusing verified output {output}")
        return True
    if dry_run:
        return False
    stages[label] = {"status": "running", "fingerprint": fingerprint,
                     "command": command, "output": str(output),
                     "started_utc": datetime.now(timezone.utc).isoformat()}
    atomic_json(state_path, state)
    try:
        if execute is None:
            result = subprocess.run(command, cwd=ROOT)
            if result.returncode:
                raise PipelineError(f"{label} failed with exit code {result.returncode}")
        else:
            execute()
        if not output.is_file() or output.stat().st_size <= 0:
            raise PipelineError(f"{label} reported success but did not create a non-empty output: {output}")
        missing_extra = [str(path) for path in extra_outputs if not path.is_file() or path.stat().st_size <= 0]
        if missing_extra:
            raise PipelineError(f"{label} did not create required output(s): " + ", ".join(missing_extra))
        stages[label].update({"status": "completed",
                              "completed_utc": datetime.now(timezone.utc).isoformat(),
                              "output_signature": file_signature(output),
                              "extra_output_signatures": {str(path): file_signature(path) for path in extra_outputs}})
        atomic_json(state_path, state)
        return False
    except Exception as exc:
        stages[label].update({"status": "failed", "error": str(exc),
                              "failed_utc": datetime.now(timezone.utc).isoformat()})
        atomic_json(state_path, state)
        raise


def require_tools(discover: bool = False, check_ffmpeg: bool = True, transcribe: bool = False,
                  approved_edits: bool = False, smart_edit_analysis: bool = False,
                  editorial_intelligence: bool = False) -> None:
    if check_ffmpeg:
        missing = [name for name in ("ffmpeg", "ffprobe") if shutil.which(name) is None]
        if missing:
            raise PipelineError("Missing required executable(s) on PATH: " + ", ".join(missing))
    required = ["auto_reframe.py", "hook_title.py", "premium_captions.py", "meme_fx.py",
                "media_qa.py", "editorial_qa.py", "visual_qa.py"]
    if discover:
        required.append("clip_finder.py")
    if editorial_intelligence:
        required.append("editorial_intelligence.py")
    if transcribe:
        required.append("transcribe.py")
    if smart_edit_analysis:
        required.append("smart_edit_assist.py")
    if approved_edits:
        required.append("apply_approved_edits.py")
    absent = [name for name in required if not (ROOT / name).is_file()]
    if absent:
        raise PipelineError("Missing pipeline script(s): " + ", ".join(absent))


def transcript_is_usable(path: Path) -> bool:
    """Return True only for a non-empty list with at least one valid timed word cue."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return False
    if not isinstance(data, list):
        return False
    for cue in data:
        if not isinstance(cue, dict) or not str(cue.get("w", "")).strip():
            continue
        try:
            start, end = float(cue["s"]), float(cue["e"])
        except (KeyError, TypeError, ValueError):
            continue
        if start >= 0 and end > start:
            return True
    return False


def load_clip_config(config_dir: Path | None, stem: str) -> tuple[dict, Path | None]:
    """Load validated per-clip settings from <config_dir>/<video-stem>.json."""
    if config_dir is None:
        return {}, None
    path = config_dir / f"{stem}.json"
    if not path.is_file():
        return {}, None
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise PipelineError(f"Cannot read per-clip config {path}: {exc}") from exc
    if not isinstance(config, dict):
        raise PipelineError(f"Per-clip config must be a JSON object: {path}")
    allowed = {"hook_text", "hook_duration", "hook_style", "hook_accent"}
    unknown = sorted(set(config) - allowed)
    if unknown:
        raise PipelineError(f"Unknown setting(s) in {path}: {', '.join(unknown)}")
    if "hook_text" in config and config["hook_text"] is not None and not isinstance(config["hook_text"], str):
        raise PipelineError(f"hook_text must be a string or null in {path}")
    if "hook_duration" in config:
        value = config["hook_duration"]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 < value <= 15:
            raise PipelineError(f"hook_duration must be a number from 0 to 15 seconds in {path}")
    if "hook_style" in config and config["hook_style"] not in {"pill", "outline"}:
        raise PipelineError(f"hook_style must be 'pill' or 'outline' in {path}")
    if "hook_accent" in config and config["hook_accent"] is not None and not isinstance(config["hook_accent"], str):
        raise PipelineError(f"hook_accent must be a string or null in {path}")
    return config, path


def collect_input_clips(source: Path) -> list[Path]:
    """Return one video file or the sorted video files directly inside a folder."""
    if source.is_file():
        return [source]
    if not source.is_dir():
        raise PipelineError(f"Input does not exist or is not a file/folder: {source}")
    clips = sorted(
        (path for path in source.iterdir()
         if path.is_file() and path.suffix.lower() in VIDEO_SUFFIXES),
        key=lambda path: path.name.casefold(),
    )
    if not clips:
        raise PipelineError(f"No supported video files found in input folder: {source}")
    return clips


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
    state_path = output_dir / "stage_manifest.json"
    state = {"source": str(clip.resolve()), "updated_utc": datetime.now(timezone.utc).isoformat(),
             "stages": {}}
    if args.resume and state_path.is_file():
        try:
            previous = json.loads(state_path.read_text(encoding="utf-8"))
            if previous.get("source") == str(clip.resolve()):
                state = previous
        except (OSError, ValueError):
            print(f"WARNING: ignoring unreadable checkpoint manifest: {state_path}")
    steps = []
    current = clip
    clip_config, clip_config_path = load_clip_config(getattr(args, "clip_config_dir", None), stem)

    vertical = output_dir / f"{stem}_vertical.mp4"
    cmd = [sys.executable, str(ROOT / "auto_reframe.py"), str(current), "--out", str(vertical),
           "--size", args.size, "--layout", args.layout]
    if args.layout == "split":
        cmd += ["--split", str(args.split)]
    run_stage("reframe", cmd, vertical, [current], state, state_path, args.resume, dry_run)
    steps.append({"stage": "reframe", "output": str(vertical)})
    current = vertical

    config_has_hook = "hook_text" in clip_config
    hook_text = clip_config.get("hook_text") if config_has_hook else args.hook_text
    use_report_hook = report is not None and not config_has_hook and not hook_text
    if use_report_hook or hook_text:
        hook_out = output_dir / f"{stem}_hook.mp4"
        cmd = [sys.executable, str(ROOT / "hook_title.py"), str(current), "--out", str(hook_out)]
        cmd += ["--report", str(report)] if use_report_hook else ["--text", hook_text]
        hook_duration = clip_config.get("hook_duration", args.hook_duration)
        hook_style = clip_config.get("hook_style", "pill")
        hook_accent = clip_config.get("hook_accent")
        cmd += ["--dur", str(hook_duration), "--style", hook_style]
        if hook_accent:
            cmd += ["--accent", hook_accent]
        hook_inputs = [current] + ([report] if use_report_hook else [])
        if clip_config_path is not None:
            hook_inputs.append(clip_config_path)
        run_stage("hook_title", cmd, hook_out, hook_inputs,
                  state, state_path, args.resume, dry_run)
        steps.append({"stage": "hook_title", "output": str(hook_out),
                      "text": hook_text if not use_report_hook else "from discovery report"})
        current = hook_out

    words_file = args.captions_dir / f"{stem}.json" if args.captions_dir else None
    if args.transcribe and words_file and not transcript_is_usable(words_file):
        words_file.parent.mkdir(parents=True, exist_ok=True)
        if words_file.exists():
            print(f"WARNING: replacing invalid or empty transcript JSON: {words_file}")
            if not dry_run:
                words_file.unlink()
        cmd = [sys.executable, str(ROOT / "transcribe.py"), str(clip), "--out", str(words_file),
               "--model", args.transcription_model, "--language", args.transcription_language,
               "--device", args.transcription_device, "--compute-type", args.transcription_compute_type]

        def transcribe_locally():
            # The pipeline shares this model object across clips in the same batch.
            from transcribe import load_whisper_model, transcribe_file

            model = getattr(args, "_whisper_model_instance", None)
            if model is None:
                model = load_whisper_model(args.transcription_model, args.transcription_device,
                                           args.transcription_compute_type)
                args._whisper_model_instance = model
            report = transcribe_file(
                clip, words_file, args.transcription_model, args.transcription_language,
                args.transcription_device, args.transcription_compute_type,
                whisper_model=model,
            )
            print(f"Transcribed {report['word_count']} words ({report['language']}) -> {words_file}")

        run_stage("transcribe", cmd, words_file, [clip], state, state_path, args.resume,
                  dry_run, execute=transcribe_locally)
    if (words_file and words_file.is_file() and not transcript_is_usable(words_file)
            and not args.transcribe):
        raise PipelineError(
            f"Caption JSON has no valid word cues: {words_file}. "
            "Fix the file or rerun with --transcribe to regenerate it."
        )
    words_available = bool(words_file and (transcript_is_usable(words_file) or (dry_run and args.transcribe)))
    if words_available:
        caption_track = output_dir / f"{stem}_captions.mov"
        duration = probe_duration(clip) if not dry_run else None
        cmd = [sys.executable, str(ROOT / "premium_captions.py"), "render", str(words_file),
               "--out", str(caption_track)]
        if duration is not None:
            cmd += ["--dur", f"{duration:.3f}"]
        if args.transcription_language != "en":
            cmd.append("--keep-zh")
        run_stage("render_captions", cmd, caption_track, [words_file, clip],
                  state, state_path, args.resume, dry_run)
        captioned = output_dir / f"{stem}_captioned.mp4"
        cmd = [sys.executable, str(ROOT / "premium_captions.py"), "burn", str(current),
               str(caption_track), "-o", str(captioned)]
        run_stage("burn_captions", cmd, captioned, [current, caption_track],
                  state, state_path, args.resume, dry_run)
        steps.append({"stage": "captions", "source": str(words_file), "output": str(captioned)})
        current = captioned
    elif args.captions_dir:
        print(f"Skipping captions: no {words_file}")

    cues_file = args.effects_dir / f"{stem}.json" if args.effects_dir else None
    if cues_file and cues_file.is_file():
        effected = output_dir / f"{stem}_fx.mp4"
        cmd = [sys.executable, str(ROOT / "meme_fx.py"), str(current), str(cues_file), "--out", str(effected)]
        run_stage("effects", cmd, effected, [current, cues_file],
                  state, state_path, args.resume, dry_run)
        steps.append({"stage": "effects", "source": str(cues_file), "output": str(effected)})
        current = effected
    elif args.effects_dir:
        print(f"Skipping effects: no {cues_file}")

    # Apply only explicitly approved removals before all final QA stages.
    # The renderer writes a distinct output and never overwrites the current clip.
    if args.approved_edit_plan:
        approved_out = output_dir / f"{stem}_approved.mp4"
        cmd = [sys.executable, str(ROOT / "apply_approved_edits.py"), str(current),
               "--plan", str(args.approved_edit_plan), "--out", str(approved_out)]
        run_stage("approved_edits", cmd, approved_out, [current, args.approved_edit_plan],
                  state, state_path, args.resume, dry_run)
        steps.append({"stage": "approved_edits", "plan": str(args.approved_edit_plan),
                      "output": str(approved_out)})
        current = approved_out

    if args.smart_edit_analysis:
        smart_json = output_dir / f"{stem}_smart_edit_analysis.json"
        smart_cmd = [sys.executable, str(ROOT / "smart_edit_assist.py"),
                     str(current), "--out", str(smart_json),
                     "--sample-fps", str(args.smart_edit_sample_fps)]
        run_stage("smart_edit_analysis", smart_cmd, smart_json, [current],
                  state, state_path, args.resume, dry_run)
        steps.append({"stage": "smart_edit_analysis", "report": str(smart_json)})

    try:
        qa_width, qa_height = (int(v) for v in args.size.lower().split("x"))
    except ValueError as exc:
        raise PipelineError(f"Invalid --size {args.size!r}; expected WIDTHxHEIGHT") from exc
    qa_json = output_dir / f"{stem}_qa.json"
    cmd = [sys.executable, str(ROOT / "media_qa.py"), str(current), "--json", str(qa_json),
           "--min-width", str(qa_width), "--min-height", str(qa_height)]
    if args.scan_events:
        cmd.append("--scan-events")
    if args.scan_audio_levels:
        cmd.append("--scan-audio-levels")
    if args.allow_no_audio:
        cmd.append("--allow-no-audio")
    run_stage("technical_qa", cmd, qa_json, [current], state, state_path, args.resume, dry_run)
    steps.append({"stage": "qa", "input": str(current), "report": str(qa_json)})

    editorial_json = output_dir / f"{stem}_editorial_qa.json"
    editorial_cmd = [sys.executable, str(ROOT / "editorial_qa.py"), str(current), "--json", str(editorial_json)]
    if words_file and words_file.is_file():
        editorial_cmd += ["--captions", str(words_file)]
    if args.scan_events:
        editorial_cmd.append("--scan-audio")
    editorial_inputs = [current] + ([words_file] if words_file and words_file.is_file() else [])
    run_stage("editorial_qa", editorial_cmd, editorial_json, editorial_inputs,
              state, state_path, args.resume, dry_run)
    steps.append({"stage": "editorial_qa", "report": str(editorial_json)})

    visual_json = output_dir / f"{stem}_visual_qa.json"
    contact_sheet = output_dir / f"{stem}_visual_contact_sheet.jpg"
    visual_cmd = [sys.executable, str(ROOT / "visual_qa.py"), str(current),
                  "--json", str(visual_json), "--contact-sheet", str(contact_sheet),
                  "--samples", str(args.visual_samples), "--scan-fps", str(args.visual_scan_fps)]
    run_stage("visual_qa", visual_cmd, visual_json, [current],
              state, state_path, args.resume, dry_run, extra_outputs=[contact_sheet])
    steps.append({"stage": "visual_qa", "report": str(visual_json),
                  "contact_sheet": str(contact_sheet)})
    intelligence_json = None
    if args.editorial_intelligence:
        intelligence_json = output_dir / f"{stem}_editorial_intelligence.json"
        intelligence_cmd = [sys.executable, str(ROOT / "editorial_intelligence.py"),
                            str(current), "--out", str(intelligence_json),
                            "--model", args.editorial_model]
        if words_file and words_file.is_file():
            intelligence_cmd += ["--transcript", str(words_file)]
        rubric_file = ROOT / "clip_rubric.md"
        intelligence_inputs = [current] + ([words_file] if words_file and words_file.is_file() else [])
        if rubric_file.is_file():
            intelligence_inputs.append(rubric_file)
        run_stage("multimodal_editorial_intelligence", intelligence_cmd, intelligence_json,
                  intelligence_inputs, state, state_path, args.resume, dry_run)
        steps.append({"stage": "multimodal_editorial_intelligence", "report": str(intelligence_json)})
    state["updated_utc"] = datetime.now(timezone.utc).isoformat()
    if not dry_run:
        atomic_json(state_path, state)
    return {"source": str(clip), "final": str(current), "steps": steps,
            "qa_report": str(qa_json), "editorial_qa_report": str(editorial_json),
            "stage_manifest": str(state_path), "visual_qa_report": str(visual_json),
            "visual_contact_sheet": str(contact_sheet),
            "editorial_intelligence_report": str(intelligence_json) if intelligence_json else None}


def probe_duration(path: Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True,
    )
    return float(result.stdout.strip())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path, help="video file, or folder containing clips to batch-process")
    ap.add_argument("--discover", action="store_true", help="run clip_finder first (requires GEMINI_API_KEY)")
    ap.add_argument("--finder-args", nargs=argparse.REMAINDER, default=[])
    ap.add_argument("--out", type=Path, default=ROOT / "Done" / "pipeline")
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--layout", choices=["follow", "split"], default="follow")
    ap.add_argument("--split", type=float, default=0.4)
    ap.add_argument("--hook-text", help="fallback hook applied when a clip has no hook_text in its clip config")
    ap.add_argument("--hook-duration", type=float, default=3.0)
    ap.add_argument("--clip-config-dir", type=Path, default=ROOT / "edit_data" / "clips",
                    help="optional folder of per-clip JSON settings, matched by video filename stem")
    ap.add_argument("--captions-dir", type=Path, help="folder for manual or generated word-timing JSON")
    ap.add_argument("--transcribe", action="store_true", help="generate missing caption JSON locally with faster-whisper")
    ap.add_argument("--transcription-model", default="base")
    ap.add_argument("--transcription-language", default="en", help="language code or auto")
    ap.add_argument("--transcription-device", choices=["cpu", "cuda"], default="cpu")
    ap.add_argument("--transcription-compute-type", default="int8")
    ap.add_argument("--visual-samples", type=int, default=12)
    ap.add_argument("--visual-scan-fps", type=float, default=2.0)
    ap.add_argument("--editorial-intelligence", action="store_true",
                    help="run an optional multimodal Gemini review with timecoded edit suggestions")
    ap.add_argument("--editorial-model", default="gemini-2.5-flash")
    ap.add_argument("--approved-edit-plan", type=Path,
                    help="apply only intervals explicitly marked approved=true and operation=remove in an editorial JSON report")
    ap.add_argument("--smart-edit-analysis", action="store_true",
                    help="analyze beat grid, potential dead air and stable face punch-in windows (advisory only)")
    ap.add_argument("--smart-edit-sample-fps", type=float, default=1.5)
    ap.add_argument("--effects-dir", type=Path)
    ap.add_argument("--scan-events", action="store_true")
    ap.add_argument("--scan-audio-levels", action="store_true",
                    help="measure integrated LUFS and true peak in the final media QA report (slower)")
    ap.add_argument("--allow-no-audio", action="store_true")
    ap.add_argument("--resume", action="store_true", help="reuse completed stages only when command and input signatures match")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    source = args.video.resolve()
    if not source.exists() or not (source.is_file() or source.is_dir()):
        ap.error(f"input video or folder not found: {source}")
    if args.discover and not source.is_file():
        ap.error("--discover requires one source video file, not a folder of already-extracted clips")
    if args.transcribe and not args.captions_dir:
        ap.error("--transcribe requires --captions-dir")
    if args.clip_config_dir.exists() and not args.clip_config_dir.is_dir():
        ap.error(f"--clip-config-dir must be a folder: {args.clip_config_dir}")
    if not math.isfinite(args.hook_duration) or not 0 < args.hook_duration <= 15:
        ap.error("--hook-duration must be greater than 0 and no more than 15 seconds")
    if args.hook_text and args.discover:
        ap.error("--hook-text is for a single clip; discovery titles come from the clip_finder report")
    if args.approved_edit_plan:
        if not args.approved_edit_plan.is_file():
            ap.error(f"approved edit plan not found: {args.approved_edit_plan}")
        args.approved_edit_plan = args.approved_edit_plan.resolve()
    if not 0.25 <= args.smart_edit_sample_fps <= 5:
        ap.error("--smart-edit-sample-fps must be between 0.25 and 5")
    if args.visual_samples < 1 or args.visual_scan_fps <= 0:
        ap.error("--visual-samples must be positive and --visual-scan-fps must be greater than zero")
    if args.layout == "split" and not 0.1 < args.split < 0.9:
        ap.error("--split must be between 0.1 and 0.9")
    try:
        require_tools(args.discover, check_ffmpeg=not args.dry_run, transcribe=args.transcribe,
                      approved_edits=bool(args.approved_edit_plan),
                      smart_edit_analysis=args.smart_edit_analysis,
                      editorial_intelligence=args.editorial_intelligence)
        work = args.out.resolve()
        work.mkdir(parents=True, exist_ok=True)
        report = None
        if args.discover:
            clips, report = discover_clips(source, work, args.finder_args, args.dry_run)
            if args.dry_run:
                clips = []
                print("Dry run: downstream clip list will be populated from the discovery report.")
        else:
            clips = collect_input_clips(source)
        results = []
        failures = []
        for index, clip in enumerate(clips, 1):
            print(f"\n--- Processing clip {index}/{len(clips)}: {clip.name} ---")
            try:
                results.append(process_clip(clip, work / clip.stem, report, args, args.dry_run))
            except (PipelineError, OSError, ValueError, subprocess.CalledProcessError) as exc:
                failures.append({"source": str(clip), "error": str(exc)})
                print(f"CLIP FAILED (continuing batch): {clip.name}: {exc}", file=sys.stderr)
        manifest = {"created_utc": datetime.now(timezone.utc).isoformat(),
                    "source": str(source), "discovery": args.discover,
                    "dry_run": args.dry_run, "resume": args.resume, "results": results,
                    "failures": failures,
                    "note": "Review the rendered video visually and listen to the full audio before publishing."}
        manifest_path = work / "pipeline_manifest.json"
        if not args.dry_run:
            atomic_json(manifest_path, manifest)
        print(f"\nPipeline {'plan' if args.dry_run else 'manifest'}: {manifest_path}")
        print(f"Completed {len(results)}/{len(clips)} clip(s); failed: {len(failures)}.")
        return 1 if failures else 0
    except (PipelineError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"PIPELINE FAILED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
