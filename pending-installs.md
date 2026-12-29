# Pending installs and setup offers

Ask the user about these once they stop sending videos (their request, 2026-12-16).

| # | What | Why | Blocked on |
|---|------|-----|-----------|
| 1 | Finish Social Auto Upload (deps + chromium) for the post-everywhere skill | Lets us post finished videos to TikTok/YT/IG/FB | Unblocked: 218 GB free on C: (2026-12-16) |
| 2 | Test OpenMontage on a real clip | Confirm the install works end to end | A clip in RAW/ |
| 3 | Switch tools/clip_finder.py judge to Gemini Decision 1 | Better clip scoring (probabilities, up to 1,000 questions) | User's yes |
| 4 | Playwright MCP | Claude screenshots and checks its own HyperFrames/Remotion renders and fixes them | User's yes |
| 5 | Emil Kowalski emil-design-eng + Impeccable skills | Better motion timing and layout taste in graphics | User's yes (optional) |
| 6 | Run a format-arbitrage check with last30days | Find high-demand, low-supply formats | User's niche |
| 7 | claude-drawing-skill (cloveric) | Free, CPU-only illustrated visuals in 83 styles | User's yes |
| 8 | bang-motion (bangtutorial) | Openers and kinetic type; HTML to be captured to MP4 | User's yes |
| 9 | vox-explainer-skill (CK42BB) | Full explainer pipeline | Paid voice/visual API keys; low priority |
| 10 | claude-video /watch (bradautomates) | Claude watches any video (frames + transcript) for refs and for reviewing user drafts. **High value** | User's yes; small disk use |
| 11 | Sculta (higher priority now: the animated-explainer route uses it for 3D props) — (wrong-nebula, GPL-3) CLI + MCP | AI-built 3D props as GLB for three.js/Remotion scenes, CPU-only; replaces the Blender need for simple objects | User's yes; try `npx -y sculta-3d` first |

Done:
- last30days skill: .claude/skills/last30days (found 2026-12-16).
- Installed 2026-12-16:
  - **watch** (#10): .claude/skills/watch. Local engine, balanced detail, no transcription fallback.
    TikTok captions don't come through yt-dlp, so transcribe with OpenMontage's faster-whisper when needed.
    A GEMINI_API_KEY exists, so `--engine gemini` is possible per run, but it uploads the video to Google (ask first).
  - **Social Auto Upload** (#1): C:/Users/swari/social-auto-upload/.venv. sau + TikTok uploader import OK,
    conf.py points at the user's Chrome with a visible window. Accounts not logged in yet; the user does logins.
  - **Playwright MCP** (#4): .mcp.json (isolated browser). Loads after a restart and the user's approval.
  - **claude-drawing** (#7): .claude/skills/claude-drawing (sample images left out; repo copy in C:/Users/swari/vendor).
    numpy + Pillow installed.
  - **bang-motion** (#8): .claude/skills/bang-motion. MP4 export via scripts/export-frames.mjs.
  - **Agency Agents:** already installed as the claude.ai plugin `agency-agents` (282 personas, verified 2026-12-16).
    Use the Short-Video Editing Coach, TikTok Strategist, Video Optimization Specialist, Content Creator, Growth Hacker,
    Instagram Curator and Carousel Growth Engine.
  - **TAAFT MCP:** installed 2026-12-16 (.mcp.json "taaft"); loads after an app restart + approval.
  - **Installed 2026-12-17 from [39] nocode.joshua (user: install if directly useful):** #12 Visualize (.claude/skills/visualize, npm deps, jet-engine example built + rendered OK), #13 Claude Shorts → cartoon-3d-short + cartoon-captions skills + Remotion project studio/cartoon, #14 Antialgorithm (seed script OK). Originals were:
    - **#12 Visualize** (Aaryan1524/Visualize, MIT, needs Node 24+): 3D explainers + narration for the animated route.
    - **#13 Claude Shorts** (fahniazz/claude-shorts-skills, MIT): 3D cartoon Shorts + a captions skill.
      Needs Node 20+, Remotion and ffmpeg. macOS-tested only, so try on Windows carefully.
    - **#14 Antialgorithm** (mankidev/antialgorithm, MIT): anti-generic ideas before hook-doctor.
    - Skip: AI Studio (websites, unclear licence) and Sprite Stacking (pixel games). Neither fits the job.
Also done by 2026-12-17: #5 emil-design-eng + impeccable skills, #11 Sculta (skill + .mcp.json "sculta").
- **Installed 2026-12-17 (user: "set up everything that needs to"):**
  - **#5 design skills:** `.claude/skills/emil-design-eng`, `emil-choreograph`, `emil-animation-vocabulary` (emilkowalski/skills, MIT)
    and `.claude/skills/impeccable` (pbakaus/impeccable, Apache-2.0). Repo copies in C:/Users/swari/vendor.
  - **#11 Sculta:** `.claude/skills/sculta` (GPL-3.0) + MCP "sculta" in .mcp.json (`npx -y -p sculta-3d sculta-mcp`,
    loads after a restart + approval). CLI tested: `npx -y sculta-3d eval --out x.glb --render x.png` built a part in 0.13 s.
  - **#3 Gemini Decisions:** wired into tools/clip_finder.py as `--engine decisions` (`--decision-model gemini-decision-2`).
    Default is still `--engine flash`. Not run yet: every run uploads clips to Google, so ask the user each time.
    Pricing (docs 2026-12-17): free tier free; paid $0.10 / 1M input tokens, no output tokens; 1-1,000 questions per call.
- **#2 OpenMontage test DONE 2026-12-17** on RAW/GTAVI_Videos (scene detect, trim, 9:16 reframe, transcribe all OK;
  PyAV pinned to 16.1.0 to fix faster-whisper). Details in tools-from-references.md.
Still open: #6 format arbitrage (needs the user's niche), #9 vox (paid voice/visual keys; low priority).
- **#15 Blender MCP (from [41] @hez1._, queued 2026-12-17, ask later):** github ahujasid/blender-mcp, now "mcp-for-blender",
  ~40K stars, GPL-3.0. Lets Claude run Python inside Blender (model, light, render) + free Poly Haven assets.
  - Needs Blender installed first (~400 MB, free; not on this PC), then `uvx mcp-for-blender install-addon` and the MCP entry
    `{"command":"cmd","args":["/c","uvx","mcp-for-blender"]}` with env DISABLE_TELEMETRY=true, BLENDERMCP_NO_UPDATE_CHECK=1,
    BLENDER_MCP_SAFE_MODE=1. The local socket (port 9876) has no auth: only run it while working.
  - Paid extras to avoid: Rodin/Meshy/Sketchfab/fal keys and the project's "Premium" tier.
  - Value: real modelling, lighting, fire/grass particles beyond our three.js cartoon pipeline. Not needed for the current
    cartoon formula; worth it if the user wants richer 3D worlds. Direct correlation: medium.
  - **Update 2026-12-18 ([53]):** the "Black Files" 3D documentary workflow is built on exactly this (Blender MCP +
    Sketchfab token + Poly Haven + Mixamo). Correlation now high if we make true-story documentaries.
- **Installed 2026-12-18 (user: "add the UI or wtv graphic plugin to this ai editor folder"):** Anthropic's
  **frontend-design** plugin v1.1.1 (Apache-2.0), copied from the app's plugin into `.claude/skills/frontend-design`
  (SKILL.md + LICENSE.txt + PLUGIN_README.md), so it loads for this folder even if the app plugin is turned off.
  Use: distinctive web/UI design (landing pages, link-in-bio, dashboards, HTML overlays/mock UIs for videos).
  Sits next to impeccable (audit/polish) and the emil-* skills (motion). Copy is static: re-copy if the plugin updates.
- **#16 HyperFrames (from [44], queued 2026-12-18, ask later):** github heygen-com/hyperframes, ~110K stars, Apache-2.0,
  very active. HTML/CSS + GSAP/Lottie/three.js → MP4 locally (headless Chrome + FFmpeg); Node 22.19+ (check our Node).
  Claude Code skills via `npx skills add heygen-com/hyperframes` (Core Skills) or the plugin marketplace.
  Free locally; Studio/cloud have paid credits (skip). Value: title cards, captions, motion graphics and the
  [43]/[45]-style mock-UI cards without React; cleaner licence than Remotion. Direct correlation: high.
- **#17 youtuber-skills (from [50], queued 2026-12-18, ask later):** github ravsau/youtuber-skills, MIT, only 15 stars
  but active. 14 prompt skills: outliers, packaging (scored title/thumbnail pairs), script, retention, edit-list,
  comments-to-ideas, description, tags, shorts plan, channel audit, virality gate; youtube-connect = read-only
  YouTube Data + Analytics OAuth for the user's own channel (user signs in; token stays local). Read each SKILL.md
  before installing (small repo). Useful once the YouTube channel exists. Direct correlation: medium-high.

- **vidIQ connector: CONNECTED 2026-12-18** (free plan: 150 credits/month, renews 2027-01-18). No YouTube channel
  linked yet (only needed for your own channel's analytics). Tell the user the credit cost before any paid call.
