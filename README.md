# AI Editor

A local-first toolkit for turning long-form creator and gaming footage into short-form edits. The repository contains standalone Python/FFmpeg tools, editing recipes, production knowledge, sound assets, and MCP configuration examples.

> Status: toolkit integration in progress. The tools are not yet exposed through one unified application or orchestrated pipeline.

## Components

- `clip_finder.py` — scans a source video in overlapping windows, asks a Gemini model to score potential moments, caches verdicts, and cuts selected clips with FFmpeg.
- `auto_reframe.py` — detects faces and generates a vertical crop path / reframed video.
- `premium_captions.py` — renders styled caption overlays.
- `hook_title.py` — adds hook/title overlays.
- `zoom_box.py` — creates timed punch-in zooms from selected source-frame coordinates.
- `meme_fx.py` — applies cue-based visual effects, overlays, and sound effects.
- `make_sfx.py` — creates or processes sound-effect assets.
- `media_qa.py` — checks exported video metadata and optionally scans for black frames and silence.

Markdown files document editing patterns, clip selection, UGC ad reconstruction, platform research, and channel workflows. These are working references, not all validated production standards. Check dates and evidence before treating platform or growth claims as current facts.

## Current layout and requirements

Most scripts, docs, and audio assets currently live at the repository root. Some script examples refer to a future `tools/` layout; use the actual root-level filenames until migration is completed.

Windows is the primary documented environment. The setup scripts reference Python 3.12. FFmpeg and FFprobe must be installed and available on `PATH`. Dependencies vary by tool; a consolidated, tested dependency manifest is still pending. The clip finder requires `GEMINI_API_KEY`. Auto-reframe requires OpenCV and NumPy; YuNet model support is optional and requires its model file.

## Quick start

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the Python dependencies (the list is shared across the current tools; FFmpeg/FFprobe remain external system dependencies):

```powershell
py -3.12 -m pip install -r requirements.txt
```

Run the dependency-free smoke tests (the test module imports only the clip-finder's standard-library code):

```powershell
py -3.12 -m unittest discover -s tests -v
```

Then inspect a tool's options:

```powershell
py -3.12 clip_finder.py --help
py -3.12 auto_reframe.py --help
py -3.12 premium_captions.py --help
py -3.12 media_qa.py --help
```

For Gemini, set the key for the current PowerShell session:

```powershell
$env:GEMINI_API_KEY = "YOUR_KEY"
```

Do not hard-code credentials or commit real API keys.

## Suggested manual workflow

1. Review source footage and identify candidate moments.
2. Run clip selection and inspect the cuts manually.
3. Reframe selected clips to 9:16.
4. Add captions, hook/title treatment, and purposeful effects.
5. Mix original audio, voiceover, music, and SFX deliberately.
6. Run `media_qa.py` on the export, then inspect the final video on a phone before publishing.

The scripts are currently standalone. This is a recommended manual sequence, not an automated end-to-end command.

## Quality and safety

- Keep source media separate from generated output; never overwrite originals.
- Treat model-generated clip scores and captions as suggestions, not final editorial decisions.
- Run `media_qa.py` for a repeatable technical check of dimensions, frame rate, audio presence, duration, and file integrity. Use `--scan-events` to flag long black frames and silence. These checks do not assess editorial quality or prove that the audio mix is good.
- Loudness normalization alone does not prove a mix is clean or captions are platform-safe.
- Store credentials in environment variables or a local secrets manager, never in source files.

## Development

See [REPO_AUDIT.md](REPO_AUDIT.md) for the first-pass architecture and risk audit. Next milestones: dependency inventory, smoke tests, consistent paths/configuration, and a tested pipeline runner.
