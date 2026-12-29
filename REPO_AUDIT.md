# Repository audit — 2026-12-29

Repository: `SidneyWari-ops/Ai-editor-`
Working branch: `audit/refactor-foundation`
Scope: first-pass inspection of the repository tree, setup/configuration files, and the primary Python editing tools. This is a static review; no video render or end-to-end runtime test is claimed.

## Executive assessment

The repository has real reusable components and a meaningful editing knowledge base. It is best described as a collection of standalone production tools plus editorial references—not yet a cohesive, tested AI video editor. Preserve the existing tools and integrate them incrementally rather than rewriting them wholesale.

## Confirmed findings

### P1 — Correct repository metadata
- GitHub repository metadata currently describes an MCP server and Blender integration for procedural 3D village environments. The inspected tracked files instead describe a short-form video editing toolkit. Update the GitHub description/topics so discovery and onboarding match the actual project.

### P0 — Resolve configuration and credential risks
- `.mcp.json` contains a literal placeholder for a GitHub personal access token. It is not a working configuration and should remain a placeholder; users must provide credentials outside version control.
- `set-gemini-key.bat` uses Windows `setx`, which persists the supplied key in the user's environment. Prefer session-only setup by default and document persistent setup as an explicit choice. Never commit a real key.
- Review all MCP configuration before sharing or deploying it. Only enable servers and endpoints that are intentionally trusted.

### P1 — Make paths and entry points consistent
- `clip_finder.py` examples refer to `tools/clip_finder.py`, but the checked-in file is at the repository root.
- Other scripts and docs refer to paths such as `tools/`, `assets/models/`, and output folders that are not all present in the current tree.
- Decide on one canonical layout, then update imports, examples, and scripts together. Until then, documentation must describe the current root-level layout accurately.

### P1 — Establish reproducible dependencies and tests
- No `requirements.txt`, `pyproject.toml`, lockfile, or test directory was present in the inspected tree.
- Tools rely on different external packages and command-line binaries. A single unverified dependency list could create conflicts; first inventory imports, then define tool-specific extras or dependency groups.
- Add smoke tests for argument parsing, input validation, path handling, cache parsing, and FFmpeg command construction. Add small fixture media for safe integration tests.

### P1 — Add a unified pipeline only after contracts are explicit
- The current tools are standalone command-line programs with different inputs and outputs.
- Define stable input/output contracts (media path, output path, report JSON, crop-path JSON, caption cues) before introducing an orchestrator.
- The orchestrator should call existing tools and preserve their CLI use; it should not duplicate their processing logic.

### P2 — Consolidate knowledge carefully
- `ugc-video-ad-recipe.md` and `ugc_ad_recipe_artifact.md` have the same Git blob SHA and are exact duplicate content.
- There are multiple UGC-related documents, general editing recipes, platform research, and growth-claim references. Do not delete overlapping documents until their unique material is mapped.
- Separate evergreen editing principles from time-sensitive platform claims. Date claims, record their source, and mark uncertain/unverified claims as hypotheses.

### P2 — Improve delivery QA
A future QA stage should inspect:
- container/codec, dimensions, frame rate, duration, and file integrity;
- audio stream presence, integrated loudness, true peak, clipping, and silence;
- caption/title bounds against platform safe areas;
- missing media/assets and render failures;
- human review checkpoints for story clarity, timing, and visual/audio collisions.

Automated checks can catch technical defects; they cannot certify that a clip is funny, clear, or compelling.

## Recommended target architecture

Migrate only after tests and path contracts exist:

```text
ai_editor/
  core/          shared config, media probing, path utilities, logging
  pipelines/     clip-to-short orchestration
  tools/         existing CLI tools, moved with compatibility wrappers
  knowledge/     curated editorial standards and recipes
  assets/        fonts, models, SFX
  tests/         unit and smoke tests
outputs/         generated deliverables (ignored by Git)
```

Keep source footage and private deliverables outside the repository or in ignored local folders.

## Implementation order

1. Keep this branch isolated; do not push changes directly to `main`.
2. Add ignore rules and a truthful README (completed in this branch).
3. Inventory imports and external binaries; create dependency groups only after checking actual imports.
4. Fix path assumptions and add smoke tests.
5. Consolidate duplicate/overlapping knowledge with a source map and claim validation.
6. Add an orchestrator and automated technical QA.
7. Test on representative footage and compare outputs before proposing a merge.

## Acceptance criteria

- A clean Windows setup can install documented dependencies without manual guessing.
- Every CLI example works from the documented working directory.
- Tests run without private API keys; API integration tests are opt-in.
- A sample input can pass through the documented pipeline and produce a report plus playable output.
- QA reports distinguish passed checks, failed checks, and checks that require human review.
- No secret, source footage, or generated client deliverable is accidentally committed.

## Not yet verified

This audit does not claim that every script runs successfully, that output quality is production-ready, or that model/API calls work with current provider accounts. Runtime and media tests are required before those claims can be made.
