# AI Editor

A local-first toolkit for turning long-form creator and gaming footage into short-form edits. It includes standalone Python/FFmpeg tools plus `pipeline.py`, which composes the existing CLIs into a repeatable editing workflow.

> Status: the first CLI orchestrator and technical export QA are implemented. End-to-end media validation on representative footage is still required.

## Components

- `clip_finder.py` — scans a source video in overlapping windows, asks a Gemini model to score potential moments, caches verdicts, and cuts selected clips with FFmpeg.
- `auto_reframe.py` — detects faces and generates a vertical crop path / reframed video.
- `transcribe.py` — optional local faster-whisper transcription that emits word-timed JSON compatible with `premium_captions.py`.
- `premium_captions.py` — renders styled caption overlays.
- `hook_title.py` — adds hook/title overlays.
- `zoom_box.py` — creates timed punch-in zooms from selected source-frame coordinates.
- `meme_fx.py` — applies cue-based visual effects, overlays, and sound effects.
- `make_sfx.py` — creates or processes sound-effect assets.
- `media_qa.py` — checks exported video metadata and optionally scans for black frames, silence, integrated loudness (LUFS), and true peak (dBTP).
- `visual_qa.py` — samples frames for dark/soft/near-static segments, optionally runs OCR and face-box analysis for unsafe text placement/small text/possible face overlap, and creates a contact sheet plus a human semantic-review scorecard.
- `editorial_qa.py` — checks word-caption cue timing, chronological ordering, overlaps, long gaps, average reading pace, and optionally measures leading silence.
- `editorial_intelligence.py` — optional Gemini multimodal review of video plus transcript, producing strict scores and timecoded edit recommendations; suggestions require human approval and never modify source footage.
- `apply_approved_edits.py` — applies only human-approved removal intervals from an editorial report; unapproved model suggestions are ignored.
- `smart_edit_assist.py` — estimates an audio beat grid, flags possible dead-air intervals, and proposes stable face-aware punch-in windows; suggestions are advisory and never modify source media.
- `pipeline.py` — orchestrates clip discovery (optional), reframing, hook titles, optional captions/effects, approved edit plans, smart beat/silence/face analysis, and final technical/visual/editorial QA.

Markdown files document editing patterns, clip selection, UGC ad reconstruction, platform research, and channel workflows. These are working references, not all validated production standards. Check dates and evidence before treating platform or growth claims as current facts.

## Current layout and requirements

Most scripts, docs, and audio assets currently live at the repository root. Scripts currently live at the repository root; run them from the repository root or use absolute paths.

Windows is the primary documented environment. The setup scripts target Python 3.12. FFmpeg and FFprobe must be installed and available on PATH. The base requirements install local editing dependencies; Gemini and faster-whisper are separate optional extras. Gemini is only used by clip discovery and multimodal editorial review when those features are explicitly enabled. Auto-reframe requires OpenCV and NumPy; YuNet model support is optional and requires its model file. Clip-finder verdict caches are bound to source metadata, rubric contents, engine/model, and window settings; stale verdicts and proxy files are invalidated automatically.

## Quick start

For a guided Windows run, double-click `run_shorts_batch.bat` in File Explorer. It creates/uses the project virtual environment, installs the local editing and transcription dependencies, checks FFmpeg/FFprobe, opens a folder picker for your clips, and starts the local batch pipeline. It does not require Gemini or pasted terminal commands.

For manual setup, continue below:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies into the virtual environment. Because the environment is activated above, use `python -m pip` (not `py -3.12 -m pip`, which can target the base Python installation instead of the active virtual environment):

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Run the unit tests with the same environment:

```powershell
python -m unittest discover -s tests -v
```

Then inspect a tool's options:

```powershell
python clip_finder.py --help
python auto_reframe.py --help
python premium_captions.py --help
python media_qa.py --help
python pipeline.py --help
```

If PowerShell blocks virtual-environment activation, you can skip activation and call the environment's Python executable directly, for example:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

### Optional automatic captions (local transcription)

Install the optional speech-to-text backend into the same virtual environment. The transcription extra pins PyAV 13.1.0, matching the version used to resolve the local faster-whisper compatibility issue:

```powershell
python -m pip install -r requirements-transcription.txt
```

Verify that the package is installed in the Python environment you will use:

```powershell
python -c "import faster_whisper; print('faster-whisper is installed')"
```

Then generate word-timed captions locally and burn them into an edit. For one clip:

```powershell
python pipeline.py "RAW/clip.mp4" --captions-dir edit_data/captions --transcribe
```

To batch-process every supported video directly inside a folder (sorted by filename):

```powershell
python pipeline.py "RAW/selected_clips" --out "Done/pipeline" --hook-text "Is This the Longest Reaction Chain Ever?" --captions-dir edit_data/captions --transcribe --resume
```

The folder mode runs each clip independently, reuses valid completed stages with `--resume`, reuses one loaded faster-whisper model across the batch, continues after an individual clip fails, and records any failures in `pipeline_manifest.json`. It does not invoke Gemini. Add `--scan-audio-levels` to measure integrated LUFS and true peak independently of the slower black-frame/silence scan. Do not add `--discover` or `--editorial-intelligence` when you want a fully local run.

### Per-clip hooks and settings

Create one JSON file in `edit_data/clips/` for each source clip, using the exact video filename stem. For example, `clip_01.mp4` uses `edit_data/clips/clip_01.json`. Settings in that file override the shared `--hook-text` fallback for that clip:

```json
{
  "hook_text": "THAT REACTION WAS INSANE",
  "hook_duration": 2.5,
  "hook_style": "outline",
  "hook_accent": "INSANE"
}
```
Allowed fields are `hook_text` (string or null; null disables the inherited hook for that clip), `hook_duration` (greater than 0 and up to 15 seconds), `hook_style` (`pill` or `outline`), and `hook_accent` (optional word to highlight, or `auto`). Caption JSON and effects cue JSON continue to be matched by filename stem in their respective folders. See `examples/clip_config.example.json`.

The default is the `base` Whisper model on CPU with English decoding. The first transcription run downloads the selected model, so it needs an internet connection and may take longer than later runs. Use `--transcription-model small` for a potentially more accurate but slower model, or `--transcription-language auto` for language detection. CUDA can be selected with `--transcription-device cuda` when the local faster-whisper/CUDA environment is configured. Existing valid caption JSON is preserved; with `--transcribe`, missing or malformed caption JSON is regenerated. Review and correct the transcript before publishing because speech recognition can mishear names, slang, overlapping speakers and game audio.

**If installation or import fails:** first confirm that the virtual environment is active and that `python` points inside `.venv`:

```powershell
python -c "import sys; print(sys.executable)"
python -m pip --version
```

The printed Python path should end in `.venv\\Scripts\\python.exe`. If it does not, activate the environment again with `.\\.venv\\Scripts\\Activate.ps1` from the repository root (or use the direct `.venv\\Scripts\\python.exe` commands above). If pip reports a permissions error, do not use administrator mode first; install inside the virtual environment. If the package installs but the import check fails, run `python -m pip show faster-whisper` and make sure the install and import commands use the same Python executable.

### Optional Gemini integrations

Install the Gemini SDK only when using model-powered clip discovery or multimodal editorial review:

```powershell
python -m pip install -r requirements-gemini.txt
.\set-gemini-key.bat
```

The helper opens a hidden PowerShell prompt and saves the key as the `GEMINI_API_KEY` Windows user environment variable. Fully close and reopen your terminal, editor, or Claude app after setting it. Never paste a real key into a script, README, `.env` file, or GitHub. Local batch editing and faster-whisper transcription do not require a Gemini key or the Gemini SDK.

## One-command pipeline

For a selected clip or a folder of already-extracted clips, the pipeline reframes each video, optionally adds a hook title, burns in matching word-timed captions and effect cues, then runs technical QA plus deterministic editorial timing QA:

```powershell
py -3.12 pipeline.py "RAW/clip.mp4" --hook-text "HE THOUGHT HE WON"
# Resume completed, unchanged stages after an interruption
py -3.12 pipeline.py "RAW/clip.mp4" --hook-text "HE THOUGHT HE WON" --resume
```

To discover moments from a long source with Gemini first (requires `GEMINI_API_KEY`):

```powershell
py -3.12 pipeline.py "RAW/stream.mp4" --discover --finder-args --top 3 --min-score 8
```

Optional per-clip data is matched by filename stem. For a clip named `clip_01_funny_8_00h00m20s.mp4`, put its word-timing JSON at `edit_data/captions/clip_01_funny_8_00h00m20s.json`, its effects cue JSON at `edit_data/effects/clip_01_funny_8_00h00m20s.json`, and its hook settings at `edit_data/clips/clip_01_funny_8_00h00m20s.json`. See `examples/captions.example.json`, `examples/effects.example.json`, and `examples/clip_config.example.json` for the expected formats. Without `--transcribe`, the pipeline never fabricates a transcript and absent optional files cause those stages to be skipped. With `--transcribe`, missing caption JSON is generated locally before the caption render stage.

`--dry-run` prints the command plan without executing the editing tools. With `--discover`, it can only show the discovery command because the downstream clip list does not exist until discovery runs. Outputs, a `pipeline_manifest.json`, a visual QA JSON report, and a sampled-frame contact sheet are written under `Done/pipeline` by default. Each clip also gets a `stage_manifest.json` checkpoint. Add `--resume` to reuse a completed stage only when its command, input file signatures, and output file signature still match; changed inputs, changed settings, missing outputs, or edited outputs trigger a rerun. Failed stages are recorded so you can diagnose where the run stopped. Inspect every final export manually before publishing.

### Multimodal editorial intelligence (optional)

For a deeper editorial pass, supply a video and (ideally) the word-timed transcript generated by `transcribe.py`:

```powershell
python editorial_intelligence.py "Done/clip.mp4" --transcript "edit_data/captions/clip.json" --out "Done/clip_editorial_review.json"
```

The report combines visual evidence from the video with transcript timing to score hook, context, pacing, payoff and caption accuracy. It returns strengths, the biggest problems, title/hook suggestions and timecoded recommendations such as trims, holds or punch-ins. Recommendations outside the video duration or malformed time ranges are discarded. The script is advisory: it does not edit or overwrite footage, and every recommendation requires human approval. Without a transcript, the model must explicitly avoid inventing quotes.

To include this as an optional stage in the one-command pipeline:

```powershell
python pipeline.py "RAW/clip.mp4" --captions-dir edit_data/captions --transcribe --editorial-intelligence
```

This requires `GEMINI_API_KEY` and the optional `requirements-gemini.txt` extra. The model may miss details or misinterpret fast action, sarcasm, overlapping speakers and visual context; verify recommendations against the source before applying them. Use `--editorial-model` to select a supported Gemini model.

### Smart edit analysis (optional)

Run a deterministic analysis pass for beat timing, potential dead air, and stable face-aware punch-in windows:

```powershell
python pipeline.py "RAW/clip.mp4" --smart-edit-analysis
```

The report is written to `Done/pipeline/CLIP/CLIP_smart_edit_analysis.json`. Beat detection is an estimate, silence may be intentional, and Haar face detection can miss profile/occluded faces or mistake faces on screens. The tool does not modify footage. Review every suggestion. Approved silence removals can be copied into the human-approved edit plan. For a face punch-in, inspect the suggested source-pixel box and use the generated `zoom_box.py apply` command after replacing `INPUT.mp4` with the intended source path.

### Human-approved edit loop (optional)

The editorial model never cuts footage by itself. To apply a recommendation, open the generated editorial JSON and add both `"approved": true` and `"operation": "remove"` to the exact recommendation you want removed. Leave all other suggestions untouched. Example:

```json
{
  "start_seconds": 12.4,
  "end_seconds": 13.1,
  "action": "trim the pause",
  "reason": "The pause adds no context.",
  "priority": "medium",
  "approved": true,
  "operation": "remove"
}
```

Then run the pipeline with that edited report:

```powershell
python pipeline.py "RAW/clip.mp4" --approved-edit-plan "Done/clip_editorial_review.json" --editorial-intelligence
```

The approved-edit stage runs before final technical, timing and visual QA. The final multimodal review then evaluates the rendered result. Only explicit `approved: true` + `operation: "remove"` intervals are applied; model suggestions remain inert by default. Overlapping intervals are merged, invalid/out-of-range intervals fail safely, and the original source is never overwritten. This first version supports removals only; punch-ins, speed changes and caption rewrites remain advisory.

## Suggested manual workflow

1. Review source footage and identify candidate moments.
2. Run clip selection and inspect the cuts manually.
3. Reframe selected clips to 9:16.
4. Add captions, hook/title treatment, and purposeful effects.
5. Mix original audio, voiceover, music, and SFX deliberately.
6. Run `media_qa.py` on the export, then inspect the final video on a phone before publishing.

Standalone CLIs remain available; `pipeline.py` is an orchestration layer, not a replacement for them.

## Quality and safety

- Keep source media separate from generated output; never overwrite originals.
- Treat model-generated clip scores and captions as suggestions, not final editorial decisions.
- Run `media_qa.py` for a repeatable technical check of dimensions, frame rate, audio presence, duration, and file integrity. Use `--scan-events` to flag long black frames and silence and report measured integrated loudness (LUFS) and true peak (dBTP). These checks do not assess semantic editorial quality or prove that the audio mix is good. `editorial_qa.py` can flag malformed/overlapping/late caption cues, large caption gaps, and (when `--scan-events` is enabled) excessive leading silence. It also warns when average caption pace exceeds 5.5 words/second by default (tunable with `--max-reading-speed`). It cannot verify that captions match speech, inspect visual readability/safe areas, or judge whether a hook/payoff is compelling. `visual_qa.py` flags dark frames, low-sharpness frames and long near-static runs. Its optional overlay scan uses Tesseract OCR plus OpenCV's built-in Haar face detector to flag text near UI exclusion zones, potentially small text and possible text/face intersections. Install optional OCR support with `python -m pip install -r requirements-visual-qa.txt` and install the Tesseract system executable separately; without it, OCR is reported as unavailable while the rest of QA continues. The semantic-review scorecard is deliberately marked human-required: frame heuristics cannot reliably judge story, humour, context, factual caption accuracy or hook/payoff quality. Treat all OCR/face findings as review candidates, not definitive failures.
- Loudness normalization alone does not prove a mix is clean or captions are platform-safe.
- Store credentials in environment variables or a local secrets manager, never in source files.

## Development

See [REPO_AUDIT.md](REPO_AUDIT.md) for the first-pass architecture and risk audit. Next milestones: validate on representative Windows footage and calibrate semantic hook/pacing/payoff review against human ratings.
