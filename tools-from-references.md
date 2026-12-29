# Tools and ideas from the references

What the creators in the reference videos are actually talking about. Checked against the source,
not just the video's claims.

## OpenMontage (from style 02, dr_cintas)
- https://github.com/OpenMontageInc/OpenMontage (~89K stars, AGPL-3.0). Site: openmontage.video
- Turns an AI coding assistant (Claude Code, Cursor...) into a video production pipeline:
  research -> script -> scene plan -> assets -> edit -> render, with approval at each step.
- Useful for us: "start from a reference video" mode, Clip Factory (long video -> ranked shorts,
  same job as tools/clip_finder.py), talking-head editing, word-level captions, vertical reframing.
- Free path: Piper voice, Archive.org/NASA/Wikimedia/Pexels footage, Remotion/HyperFrames rendering.
  Paid APIs (fal, ElevenLabs, Kling...) for AI visuals, roughly $0.15-$3 per video.
- Installed locally at C:\Users\swari\OpenMontage (outside OneDrive so node_modules don't sync).
- Tested 2026-12-17 on RAW/GTAVI_Videos/GTAVI_Official_Cover_Art_Landscape.mp4 (calling the tools directly from the venv):
  scene_detect OK (9s), video_trimmer cut OK, auto_reframe 9:16 OK (22s for 12s of 4K; center_crop, 1214x2160),
  transcriber OK (word timestamps). Fix applied: PyAV 19.1 broke faster-whisper 1.2.1 (`metadata_errors` arg),
  so av is pinned to 16.1.0 in the venv. If a pip upgrade pulls av back to 17+, transcription breaks again.
  Center crop cuts the sides off wide text cards (ESRB card, titles): use face/subject tracking or a blurred-fill layout for those.

## Lemo-Opuscar (from artofthepossible.ai, "20 film styles Claude can make")
- https://github.com/lemomo-ai/lemo-opuscar (by lemomo-ai)
- A Claude Code skill/plugin: each "film style" is a short film written entirely in code
  (canvas/WebGL pages rendered frame by frame). No video model, no stock footage.
- Style count differs by source: README says 43 (an "OPUSCAR 98" demo also exists); the TikTok says 66.
- Styles named in the video: watercolor terminal, brick toys, data stories, 1930s cartoon,
  glass renders, pixel games, stained glass, screencast, 80s anime, halftone, paper cut,
  satellite briefing, tilt-shift, tech keynote, ink wash, hologram, spy titles, silent film.
- Tuned for Claude Opus; other models may not reproduce the looks.
- Fits our setup: we already render with Remotion in C:\Users\swari\AI-Editor (chess-v3).

## "5 tools for Claude" (nicksrv.clips, 79.6K plays, 6,842 saves)
All five exist as free Claude Code skills (unverified quality; star counts vary by source):
| Tool | What it does | Repo |
|---|---|---|
| HyperFrames | Builds videos in HTML/CSS/GSAP, renders to MP4. Also bundled inside OpenMontage, and our install-video-tools.ps1 already adds its skills | github.com/heygen-com/hyperframes |
| FFmpeg skill | Cut, trim, captions, export via FFmpeg | several; we already have FFmpeg 9.1 |
| Shorts (claude-shorts) | Long video -> scored clips, you pick, Remotion animated captions. Uses faster-whisper; built for WSL 2 on Windows | github.com/AgriciDaniel/claude-shorts |
| Motion Skills | ~50-56 skills: kinetic typography, charts, explainers, Reels; renders via Remotion/Manim | github.com/iart-ai/motion-skills |
| Ghost Editor | Raw talking head -> finished reel: face-safe captions, motion scenes, B-roll, music; built on HyperFrames. Optional B-roll step sends frames to Gemini | github.com/kurbaitaev/ghost-editor |
Overlap: OpenMontage already covers Shorts-style clipping, captions and HyperFrames. Ghost Editor is
the most direct fit for talking-head reels.

## Romayroh "AI animations for free" series (6 parts, romayroh.uk, YouTube automation)
- Method: Claude desktop app -> Code tab -> drop in "Blender Kit 1" (setup) and "Blender Kit 2"
  (skill) from his Google Drive -> Claude installs/drives Blender (free) to make 2D/3D animations
  (stick-figure / fern-style faceless channels).
- Prompting: give script + audio, or describe a shot. Test 1-2 min first, not 40 min.
  Tip: give Claude a reference video (e.g. a stick-figure channel) and say "edit in this style".
- His own verdict: output "not upload-ready", needs quality control, your own script and voice.
- Parts 5-6 are mostly a pitch for his $5/month Skool community (testimonials, "$2M from faceless").
- Caution: his kits are unreviewed files from a Drive link that Claude Code runs with access to
  your PC. Public alternatives: ahujasid/blender-mcp (3D, ~14K stars) or a Grease Pencil
  "Blender 2D MCP" for stick figures. Read any kit before running it.

## "5 most installed Claude skills of 2026" (nocode.joshua, 294.5K plays, 21.9K saves)
Install counts come from the skills.sh leaderboard (Vercel's `npx skills` CLI telemetry).
find-skills (~4.78M) and agent-browser (~2.0M) match third-party snapshots from ~Dec 12 2026;
the others weren't confirmed.
| # | Skill | Claimed installs | Use for us |
|---|---|---|---|
| 5 | Frontend Design (Anthropic) | 1.2M | Low: websites, not video |
| 4 | Grill Me (Matt Pocock) | 1.7M | Plan a video: Claude questions the idea until the hook, audience and payoff are clear |
| 3 | HyperFrames (HeyGen) | 1.9M | Code-built videos with captions/narration; already in OpenMontage + our install script |
| 2 | Agent Browser (Vercel) | 2M+ | Not needed: the built-in browser already does this for references |
| 1 | Find Skills (Vercel) | ~4.8M | Ask Claude to search for an existing skill for a task and install it |

## Blotato ContentSkills / "automate YouTube" (sabrina_ramonov, 15K plays, 178 comments)
- Official repo: github.com/blotato/contentskills (only trust the "blotato" org; other "contentskills" repos are unrelated).
  Page: blotato.com/contentskills
- Skills: content coach (what to post), viral hooks, script, scene-by-scene storyboard you approve
  before rendering, edits your own footage, and reverse-engineers a reference video's hook, cuts,
  graphics and captions to make yours in that style.
- Cost: editor is free/open-source and renders on your PC with no Blotato account. Cloud rendering
  and scheduling to TikTok/YouTube/Instagram need Blotato (7-day trial, card required, then $29/month Solo).
  The video is effectively a funnel for that subscription.
- "automate-youtube" skill: seen on third-party listings, not confirmed in the official repo.
- Overlap: storyboard approval + reference-video style matching are also in OpenMontage (installed).

## OpenRouter for cheap AI (imjonathanacuna, 213K followers, 21.3K plays)
- Claim: run all automations (CRM, content apps, avatars, agents) through OpenRouter APIs, pay
  per use, and pick cheap models (DeepSeek, GLM) instead of subscriptions. "Uber and Shopify use
  Chinese models, not Claude Code" is unverified.
- Checked: OpenRouter is one prepaid account for most models. Model prices pass through at the
  provider's rate; you pay 5.5% (min $0.80) when buying credits. Bring-your-own-key has its own fee.
- For us: good fit for **automated pipeline calls** (clip judging, captions, scripts), where a cheap
  model is good enough and you pay per call. Not a replacement for the Claude Code app itself: for
  heavy interactive work a subscription is usually cheaper than paying per token.
  Our clip_finder already calls Gemini directly (no middleman fee); OpenMontage can take many provider keys.

## Claude + Blender "TV commercials" (htdtips / Futurepedia, 15-min video, 102K plays, 6,051 saves)
Most credible Blender reference so far: ex commercial producer (15 years), shows the files and admits limits.
- Setup: Claude desktop app -> Code tab -> pick a project folder and trust it -> Blender installed
  from blender.org (free) -> the prompt itself tells Claude to find and install the **Blender MCP**.
  Model Opus 5.5, effort extra-high ("high is fine too"). Prompt templates on futurepedia.io.
- Key prompt lines: "Build everything yourself with Blender, no downloading anything else, no
  models" and "It should look like real footage, not like a 3D render".
- Workflow: give Claude your brand site -> ask for 3 concepts -> it writes cast + shot list,
  shows stills, builds in chunks, adds sound later. You answer short questions.
- Cost/time: ~$15 of usage for the first; 3-5 h per commercial on a strong NVIDIA GPU;
  his own-concept version took 17 revisions over a week and 20+ h to render in 4K.
  Rendering, not prompting, takes most of the time. Says $20 plan can do about one; he uses $200.
- Sound: Claude made its own SFX/music; for narration it used ElevenLabs (voice, SFX, music).
  Sign in to ElevenLabs yourself or use an API key in a config file; don't hand passwords to the AI.
- Credits Riley Brown for the "things coming out of a computer" style.
- Our machine: Intel Iris Xe (integrated), i7-1355U, 14 GB RAM, ~1.6 GB free on C:.
  Blender works but rendering will be far slower than his: use EEVEE, 720p/1080p, 5-15 s tests,
  not 4K 75 s. Blender itself needs ~1 GB+ and renders need several GB, so free space first.

## Social Auto Upload (agilesingh, 116.2K plays, 8,148 saves)
- github.com/dreammis/social-auto-upload (MIT, ~13-16K stars depending on source). Free, runs locally.
- Log in once per platform (it keeps the session/cookies), then one command uploads, sets title and
  tags, and schedules. Video, articles and image carousels.
- Platforms: Douyin, Kuaishou, Xiaohongshu, Bilibili, WeChat Channels, Baijiahao, Weibo, Zhihu,
  TikTok, YouTube, Facebook (+ Page), Instagram and more.
- 18 agent skills for Claude Code / Codex: `npx skills add dreammis/social-auto-upload --skill social-auto-upload`.
- Catches: first login per platform, some need a browser session or exported cookies (treat
  those like passwords); YouTube scheduling still in development; TikTok works through the skill,
  not the command line. Automated posting can conflict with platform rules, so post at human pace.
- Free alternative to Blotato's paid scheduling.

## Free 2D stick-figure pipeline (mr.youtube.88, 9-min, 53.4K plays)
- Examples: "What if" storytelling and self-improvement stick-figure channels, few weeks old,
  50-60K subs from ~15 videos (his claim, plus "probably autopilot", which is a guess).
- Stack: Claude Code (Opus 5.5) + **Remotion** + a hand-drawn **canvas 2D drawing kit**; voiceover
  from an MCP (e.g. ElevenLabs) or your own recorded voice (Claude builds the animation around
  the audio); SFX from a library or generated in Python.
- Method: dedicated project folder -> screenshots of a style you like -> prompt "recreate these
  kinds of 2D animations at the same quality... Remotion + hand-drawn canvas kit... create a main character…".
- He admits first results won't match; pros spend dozens of hours refining. Paid shortcut = his Skool course.
- Same stack as our chess-v3 Remotion project. Use references for **quality level**, but design
  your own character and look: cloning a channel's style invites reused-content problems.

## "7 GitHub repos that make Claude insane", part 1 (jncdfqrdhca, 477K plays, 27K saves)
- Before/after hook: same prompt without vs with the repo. Part 1 covers only #1: Lemo-Opuscar,
  now claimed at 99+ styles and 21.3K stars (up from 43 styles in its README earlier).
- Usage: ask Claude to use the repo and pick a style; it reads the repo and applies it.

## Claude Animated Shorts (install.worthy, 127.7K plays, 6K saves)
- github.com/mromidev/claude-animated-shorts: free Claude skill, story -> 3D cartoon short rendered
  from code with **three.js + Remotion** (painted town, ink outlines, lens blur, synthesized music).
  No animator, no AI video model. Their 67 s example rendered in 44 s on a Mac.
- Use: copy the folder into Claude skills, tell Claude your story. Cartoon-history shorts niche.
- Good fit for our laptop: code rendering is far lighter than Blender. Repo not yet checked.

## Motion guide -> AI video generator (chase_ai_, 14-min, 371.6K plays, 16.9K saves)
- Pro workflow: build a rough 3D **motion guide** (cameras, blocking, lighting, timing) in Blender,
  three.js, or a custom lightweight C++ renderer; then feed it + reference images to an AI video
  generator (HappyWan, Seedance) with a prompt saying which camera moves to follow and where to improvise.
- His test (GPT-6.3 Astra, same 12-shot brief + one round of edits): C++ 10m16s/$6.07, three.js
  14m27s/$9.45, Blender 16m30s/$12.86 in API cost, plus video-generation credits. Says Astra beat
  Opus 5.5 on his C++ build (81% faster, 46% cheaper). One person's test, not a benchmark.
- Fix trick: re-generate only the broken shot (e.g. a reveal that came too early), not the whole film.
- For us: **three.js is the practical middle** (OpenMontage/HyperFrames/Remotion already cover it);
  the paid step is the video generator.

## "Super Clip" (laeshaai_, 12.8K plays)
- Claimed free open-source clipper that plugs into Claude: paste a YouTube link, "turn this into
  clips" -> picks moments, cuts vertical clips with captions, no watermark, runs locally. Her test: "yay".
- Repo not named or checked. Same job as OpenMontage Clip Factory, claude-shorts and our clip_finder.py.
  Note: clipping someone else's YouTube video (she used Alex Hormozi's) is fine for testing; posting it needs rights/permission.

## 8 creator connectors for ChatGPT / Claude (video 7718541939431296278)
| Connector | Does | For us |
|---|---|---|
| vidIQ | YouTube analytics + research on similar channels | Useful once a channel exists |
| TokScript | Transcripts of TikTok/IG/YouTube videos | We already pull TikTok captions directly for free |
| Descript | Edit video/audio by editing the transcript | Alternative to our FFmpeg/OpenMontage route |
| ElevenLabs | AI voice, music, SFX | Voiceovers for faceless/animation (already used in refs 12, 18) |
| Canva | Designs from a prompt (e.g. carousel from a script) | Thumbnails/carousels |
| Buffer | Schedule and publish posts | Paid alternative to our post-everywhere skill |
| Kit (ConvertKit) | Email newsletter | Owning the audience beyond platforms |
| Chatfuel | Instagram comment-to-DM automation | Powers the "comment KEYWORD" funnels (refs 03, 07) |
Most are paid SaaS with free tiers; add as Claude connectors only when a real need appears.

## "First 100 customers" coach (laeshaai_, 80.1K plays, 4K saves)
- Claude coach: tell it what you sell -> it names 20 people to pitch this week and writes cold
  emails in the maker's style. "Past 10K stars, the playbook its maker used to grow his company."
- Most likely **slavingia/skills** `first-customers` (Sahil Lavingia, Gumroad founder; Minimalist
  Entrepreneur; ~9.7K stars, MIT; github.com/slavingia/skills). Not confirmed she used this one.
- Her one-week verdict: "yay", but she hid the result numbers and the running cost on screen.
- For us: relevant only if you sell something (editing service, templates, course). Cold email
  to strangers must follow anti-spam law (real identity, opt-out).

## Craft Anything (chase_ai_, 499.5K plays, 36K saves)
- Claim: Claude Code plugin (github.com/storytold/craft-anything, "35K stars in two weeks")
  points at any website/game/app and rebuilds it in Rust, comparing pixel by pixel until it matches.
- **Could not verify the repo exists** (search found nothing under that name). Don't install it
  from a link in a description without checking the repo first.
- Not useful for video, and copying someone else's site, game or app can infringe their rights.
- Video lesson: "most dangerous plugin" hook + specific number (35K stars in 2 weeks) + one-sentence
  mechanism. 41 seconds; huge save rate (7.2 per 100 plays). Ends in his paid community pitch.

## 3-repo clipping pipeline (video 7710679411531566358)
- **yt-dlp**: download YouTube/Twitch videos (already installed in OpenMontage's venv).
- **ClipsAI** (open-source Python): finds moments in long video, cuts, reframes to vertical.
- **Postiz** (gitroomhq/postiz-app, self-hosted): schedule/post to TikTok, Shorts, Reels, X from one dashboard.
- Prompt: "wire them together so yt-dlp feeds ClipsAI and ClipsAI feeds Postiz".
- We already have the equivalent: clip_finder.py / OpenMontage Clip Factory -> post-everywhere skill.
- Caution: clipping other people's streams needs their permission (many streamers run official
  clipping programs); reposting without it gets claims and strikes. "Fully automated" posting
  also hits the spam/reused-content problems from the view-jail notes.

## 5 free repos for Claude 3D (video 7709052338492902658)
| Tool | Role | Status for us |
|---|---|---|
| Three.js | Scenes, lights, cameras in code | Light on our laptop; used by Claude Animated Shorts, HyperFrames |
| Blender | Model, rig, render | Free; heavy on integrated graphics + needs disk space |
| "3D Animator" skill | Motion capture + lip sync | Repo not named; unverified |
| Ammo.js | Physics (falling, colliding objects) in three.js | Add only when a shot needs physics |
| FFmpeg | Encode the render to video | Installed (9.1) |
Takeaway: for our machine the practical 3D stack is **three.js (+ Ammo.js) -> FFmpeg**, with Blender reserved for when a stronger PC is available.

## "20 free tools = animation studio" (nicksaraevdaily, 67.7K plays, 5.4K saves)
Only 5 of the promised 20 are named: Remotion Skills (teaches Claude video-making), Motion Canvas
(animated explainers), Manim (math/graphs in motion), Blender (rigging/character animation),
Matter.js (2D physics). "20" is a bigger-number hook than the content delivers.
For us: Motion Canvas or Remotion for explainers, Matter.js for 2D physics in stick-figure scenes.

## Agency Agents (ai.with.andrew, video 7697376652807965959)
- WHAT: msitarzewski/agency-agents. A library of specialist agent personas (role prompts with workflow, deliverables
  and success metrics), MIT. Checked 2026-12-16: 176.5K stars, 28.9K forks (the video's 155K/25K was older), ~330 agent files.
  Divisions: engineering, design, marketing, sales, finance, paid media, game dev, plus an orchestrator agent.
  A desktop app installs them into Claude Code / Cursor / Codex / Gemini.
- **ALREADY AVAILABLE HERE:** the `agency-agents` plugin skill is enabled in this Claude setup (282 personas).
- Relevant agents for us: marketing-short-video-editing-coach (CapCut/Premiere/Resolve workflow, grading, audio,
  subtitles; written for Chinese platforms like Douyin and Bilibili), marketing-tiktok-strategist, marketing-video-optimization-specialist,
  marketing-content-creator, marketing-growth-hacker, marketing-instagram-curator, marketing-carousel-growth-engine.
- Useful rules pulled out: thumbnails readable on a phone (< 3 words, high contrast, clear subject); title +
  thumbnail tell one micro-story without lying; no "thanks for watching", end on a CTA to the next video; 5-8 hashtags
  (trending + niche + branded); content pillar mix 40/30/20/10 educational/entertainment/inspirational/promotional.
- Caveat: these are prompts, not data. Benchmarks like "8% engagement vs 5.96% industry" come with no source.
- Video: 183.5K plays, 13.6K saves (7.4 per 100), 730 comments (0.4 per 100); "comment AGENT" funnel.

## Sculta: "Bye bye Blender?" (wutronic, video 7717537121816415501)
- WHAT: wrong-nebula/sculta. Headless 3D modeling engine for AI agents, pure Rust, ~1.7 MB binary vs Blender's 953 MB.
  CLI + MCP server (4 tools: eval, inspect, tx, export) + WASM (`npx -y sculta-3d`). GPL-3.0. Created 2026-12-02,
  30.3K stars by 2026-12-16 (very fast growth). The video says "sculpta"; the real name is Sculta.
- HOW: a pipe language (`box | bevel | shell | cut(cyl(...))`) builds watertight meshes and exports GLB. It renders
  4-view studio PNGs on the CPU (no GPU), which fits the user's Iris Xe laptop.
- Repo's own benchmark vs headless Blender: ~80x faster cold start, ~3.5x fewer tokens, 95-100% vs 79% pass rate. Unverified by us.
- LIMITS: "bye bye Blender" overclaims. It's hard-surface/CAD-style modeling (props, products, mechanical parts),
  not organic sculpting, characters, rigging, animation or cinematic rendering.
- FOR US: AI-built 3D props (devices, logos, objects) exported as GLB into three.js/Remotion/HyperFrames scenes,
  without installing Blender. WHEN: 3D product/explainer shots. WHERE: inside motion-graphic scenes.
- Video stats: 152K plays, 9.9K saves (6.5 per 100), 258 comments; creator has 4.6K followers. CTA "save this for later".

## benkimball.ai: let Claude watch a tutorial and turn it into a skill (video 7712346103240248606)
Repo isn't named on screen. The match is **bradautomates/claude-video** (`/watch`): 23.8K stars, MIT,
updated 2026-09 ("passed 20,000 stars" checks out). It downloads with yt-dlp, extracts timestamped frames with
ffmpeg, uses captions (or a Whisper API key when there are none) and hands frames + transcript to Claude.
**Very relevant to us:** it's the automated version of what we do by hand with TikTok refs (captions +
canvas frames). Could also break down the user's own drafts frame by frame.
We already have yt-dlp + faster-whisper locally (OpenMontage venv), so captionless videos could be
transcribed free instead of via an API key, with a small tweak.
Caveats: a skill built from one tutorial is only as good as that tutorial (verify before relying on it).
Download only for personal study, and respect platform terms. Similar: claudetube (PyPI).
**Installed 2026-12-16** as .claude/skills/watch, plus .claude/skills/tutorial-to-skill: the full
watch, extract, verify, save-as-skill workflow the video teaches.

## Skills learned from tutorials
- **hook-doctor** (2026-12-16): from Kallaway, "Give me 15 mins, and I'll make your hooks impossible to skip"
  (youtube 2byPP_9F0-Q, 15:48). WHAT: 4 hook mistakes (delay, confusion, irrelevance, disinterest); a hook gives topic
  clarity + on-target curiosity. HOW: topic in line 1; 6th-grade, active voice; "you" not "I"; lead with a pain point;
  contrast A vs B (stated or implied). WHEN: every script, before recording. WHERE: first 1-2 s spoken, plus 3-5 words of
  on-screen text. Paid course plugs dropped.
- **retention-pass** (2026-12-16): from Learn By Leo, "Every viral RETENTION TACTIC explained" (youtube ooWMvH3341k, 18:01).
  WHAT: 18 tactics; core rule: the viewer always knows what they'd miss by leaving. HOW: proof not promise up front,
  mysteries and callbacks, stakes, time limits, what could go wrong, a montage for low-conflict parts, visible progress,
  clarity VO, music switched per mood. WHEN: every script or edit over ~20 s; re-hook long-form every 60-90 s.
  WHERE: the first beat (proof), the middle (new challenge or mystery), everywhere (clarity, emotion-matched sound).

## jackroberts____: 3 free repos so AI videos stop looking the same (video 7712959661644811559)
All three are real and MIT-licensed (checked on GitHub 2026-12-16):
- **CK42BB/vox-explainer-skill** (469 stars, created 2026-07-11, not updated since): one topic in, a
  Vox-style explainer out (script, keyframes, animation, voiceover, music, local assembly).
  **Needs paid API keys** for voice and visuals. Use the explainer *structure*; don't market anything as "Vox".
- **cloveric/claude-drawing-skill** (683 stars, updated 2026-11): procedural illustration in 83 styles
  (ink wash, watercolour, ukiyo-e, stained glass, Art Deco, picture-book...) with numpy + Pillow on the
  CPU. **No image model or credits; runs fine on the user's laptop.** Exports draw-on GIFs.
  Good for faceless story or history visuals.
- **bangtutorial/bang-motion** (3.8K stars): motion-graphics skill for openers, promos, bumpers,
  kinetic type and 5 explainer styles. Outputs a single index.html, so it needs capture to MP4
  (HyperFrames, or Playwright screen capture).
Idea: "three editors, three styles". Pick a visual look per video so the channel doesn't look templated.

## chase_ai: "5 free plugins I'd install starting Claude Code" (video 7709023510118632718)
1. Impeccable (pbakaus): anti-AI-slop frontend design. Also in nateherkai's stack (#26).
2. "Claudix Loop": Claude and ChatGPT/Codex argue over a plan until they agree. I couldn't find
   that exact name. Most likely it's OpenAI's Codex plugin for Claude Code (adversarial review);
   name unverified.
3. Playwright MCP (Microsoft): Claude drives its own browser to test pages.
4. HyperFrames: already in our notes; he says the whole video was edited with it.
5. last30days (mvanhorn/last30days-skill, MIT, very popular): researches a topic across Reddit, X,
   YouTube, TikTok, HN and the web for the last 30 days. **Useful for us:** trend and hook research
   before scripting. Install: `npx skills add mvanhorn/last30days-skill --skill last30days --agent claude-code`.
   Some sources need optional API keys.

## Make Claude build websites that don't look AI-made (nateherkai, video 7711058116485451021)
Four steps, all checked as real:
1. Give it taste: design references it can look at.
2. Design skills: Emil Kowalski's `emil-design-eng` (motion, easing, timing; install with
   `npx skills add https://github.com/emilkowalski/skills --skill emil-design-eng -a claude-code`)
   plus pbakaus's Impeccable (spacing, type, hierarchy; `/impeccable init` writes PRODUCT.md/DESIGN.md).
3. Figma MCP, so it works from real designs.
4. Playwright, so Claude screenshots, tests and fixes its own pages in a loop.
For us: the same loop fits HyperFrames/Remotion graphics. Render a frame, let Claude look at it, fix, repeat.
Funnel: "DM CRAFT" with 13.3K saves on 145K plays (9.2 saves per 100 plays, very high).

## Faceless.video connector, "scary stories on autopilot" (video 7703300249296588053)
- Claim: add the Faceless.video MCP as a custom connector in Claude, connect YouTube, ask it to
  post scary-story videos daily; it writes, edits and posts automatically. "Comment YOUTUBE" funnel.
- Couldn't find faceless.video pricing; similar connectors are paid (credits/subscription):
  Subscribr ~$1.20-1.50 per finished minute, Creatify MCP on ~$99/mo Pro, faceless.so connector
  only posts (making videos and credits stay in their app).
- Already available to us: the **Higgsfield connector + higgsfield-faceless-video skill** are enabled
  in this Claude setup (credit-based, same price as their site).
- Risk: daily fully-automated AI story uploads are the textbook "0-view jail"/reused-content
  pattern, and YouTube's inauthentic-content rules target mass-produced repetitive videos.
  If testing the niche, keep a human script/voice pass and post at a sane pace.

## Claude-edited talking-head reels (vic.aigrowth)
See Knowledge/edit-recipes.md: storyboard-first workflow, Whisper captions, text behind head,
HyperFrames graphics, FFmpeg looks.

## Content angle both videos share
"I found a free AI tool that does X" + show the output. Both are tool-reference videos with
saves above likes. A video about a tool you've actually tested (with your own output) is the
honest version of this format.


## Launch Studio (launchvfx.com), from brycestring [35]
- A paid cloud AI clipper/editor: stream link → scored clips → captioned 9:16 Shorts → timeline edits → multi-platform scheduling.
- 1 free Short, then from $19/mo, 10 credits per Short. Sign in with Google. Short-form only for now; long-form "in a week or so".
- Not tested. We already cover most of it for free with OpenMontage, clip_finder and post-everywhere.
  Ideas worth copying into our pipeline: moment-type scores, a pen-to-zoom tool, prompted meme overlays, kill-feed detection.


## TAAFT free video generator (theresanaiforthat.com/@taaft/video-generator), from simplydigital [37]
- Free, 100 videos/day, sign in (the user does it), free commercial use. ~8 s clips, ~15 min wait, prompt + up to
  6 reference images + optional audio (first 15 s), landscape/portrait, prompt enhancer. 3.6/5 rating.
- Use for: AI B-roll, intro hooks, animating a still. No install; it's a website.
- Also on the site: a free image generator and an "MCP" page (not checked yet).


## Lead-gen stack named in comments on peakabooitsmejohn [38] (not installed)
- Apify (scraper marketplace, connects to Claude via MCP), Apollo (B2B contacts), Clay.io, RapidAPI.
  Useful only if the user starts selling editing services. Respect platform terms and anti-spam laws.

## TAAFT MCP, installed 2026-12-16 in .mcp.json as "taaft" (https://theresanaiforthat.com/mcp/)
- Remote, no account or key, 38 read-only tools: search_tools/get_tool, search_mcps, search_models,
  search_news, search_breakthroughs, search_deals, search_repositories, search_papers, and more.
- Use it to check "what tool is this video talking about?" and to find alternatives fast.
  TAAFT results include paid listings and partner deals, so verify before recommending.


## JsonCut MCP, added 2026-12-17 in .mcp.json as "jsoncut" (https://mcp.jsoncut.com/mcp)
- The official hosted server: OAuth sign-in to a JsonCut account (the user signs in), no API key.
- JsonCut = JSON-defined video/image rendering + Studio editor, motion graphics/3D, transcript cuts, 3,600+ graphics,
  AI video (Veo/Kling/Seedance), AI images, music/SFX, voiceover, templates, bulk generation from CSV/JSON.
- Paid plans (Pro $49/mo, Christmas offer $5 for the first month, ends 31 Dec); free Studio to try. AI generations use credits,
  so confirm cost with the user before rendering.
- There's also an agent skill: github.com/jsoncut/jsoncut-skill (69 stars), not installed.

## dragonly.ai (checked 2026-12-17, user asked to "get" it)
- A subscription web app: realistic AI video/image generation (phone-style UGC clips, product shots, motion control =
  drive a character image with a 3-10 s video), plus "Edits" (AI cuts silence/retakes, captions, overlays, music, voiceover).
- Generating needs a BASIC/PRO subscription (PRO 3-day trial with a card); the token cost shows before each generation.
- **No MCP, API, docs or GitHub repo** (dragonly.ai/mcp, /api, /docs all 404; not in the TAAFT MCP directory).
  Use it in the browser only; the user signs in. Our free tools already cover the "AI cut" part.
- Realistic "a woman takes a mirror selfie…" UGC generation: label AI content as AI on TikTok/IG (platform rules).
