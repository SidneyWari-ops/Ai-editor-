# Edit recipes (Claude-driven editing)

Reusable techniques from references, written so Claude can apply them to our footage.
Starting values are ours, not copied from any paid pack; tune by eye.

## Workflow: storyboard first (vic.aigrowth, 42.6K plays, 4.6K saves, 1.1K shares)
Source: "I didn't edit a single second of this video. Claude did." Free guide: growsitself.com/grow
1. **Storyboard table before any edit**: one row per spoken line: line | what's on screen | which
   tool makes it | timing. Fix the plan together, then Claude builds the edit from it.
   (Same idea as Blotato and OpenMontage approval gates. This is the durable part.)
2. **Whisper word timings** -> captions, tool labels and GitHub repo cards land exactly on the word.
3. **Plain white captions** (he prefers them over styled ones: "looks better on the phone").
4. **Text behind your head**: person segmentation (cutout matte) -> text layer between background and you.
5. **HyperFrames motion graphics** from prompts: a fake "prompt bar" drawn in code (not a screen
   recording), a ring/wall of your own past reels (pulled with yt-dlp), a 3x3 grid.
6. **FFmpeg colour looks** with a slider (before/after wipe) reveal.
7. Exit transition: throw the whole frame off screen instead of the overused recursive zoom.
Claims 20 reels a day with this; account was ~1.5K followers when analysed.

## FFmpeg looks (starting points)
Golden hour (warm, soft):
```
ffmpeg -i in.mp4 -vf "colorbalance=rs=.08:gs=.02:bs=-.08:rm=.06:bm=-.05,eq=saturation=1.08:gamma=1.03" -c:a copy golden.mp4
```
Moody (highlights down, blacks lifted, saturation -15%, vignette):
```
ffmpeg -i in.mp4 -vf "curves=all='0/0.06 0.5/0.46 1/0.88',eq=saturation=0.85,vignette=PI/5" -c:a copy moody.mp4
```
Before/after slider: render both versions, then wipe between them (HyperFrames/Remotion clip-path
animated left to right, or FFmpeg `xfade=transition=wiperight`).

## Text behind head (local, free)
- Segment each frame (e.g. MediaPipe Selfie Segmentation / rembg) -> alpha matte of the person.
- Composite: background frame -> text layer -> person (frame masked by matte).
- Keep text in the upper third, big and bold; only works if the head overlaps the text.

## Captions
- Whisper (faster-whisper, word_timestamps) -> word-level SRT/JSON.
- Plain white, bold sans, 1-3 words at a time, centred lower-middle, above the platform UI.

## Clipping toolkit (built 2026-12-16, ideas from Launch Studio [35]; all free and local except the judge)
- **tools/clip_finder.py**: every window now gets a **moment type** (funny, rage, hype, hot_take, clip_farming,
  roast, fail, clutch, drama, wholesome, other), a **0-10 score**, the **hook line** and a **caption idea**.
  Clips are ranked and named `clip_<rank>_<type>_<score>_<time>.mp4`.
  - Filter: `--types funny,rage --min-score 7 --top 10`.
  - `--recut` re-ranks and re-cuts from the cache with no API calls.
  - Uses Gemini, so it uploads low-res proxies to Google; run it only with the user's OK.
- **tools/zoom_box.py**: draw a box and it zooms there.
  - `pick clip.mp4 --at 12.5` opens the frame in the browser. Drag a box; it gives you the command.
  - `apply clip.mp4 --zoom start,end,x,y,w,h` (repeatable): smooth ease-in, hold, ease-out, max 3x.
  - `frame` grabs a still so Claude can choose the box itself.
- **tools/meme_fx.py**: meme overlays from a cue list (text pop, image sticker, sfx, shake, flash).
  - Presets: boom, whoosh, pop, ding, bruh, record_scratch.
  - Claude writes the cues from a plain request ("caption 'Drake said this' when he says it, plus a boom").
  - Starter SFX in assets/sfx, all ours (ffmpeg / tools/make_sfx.py), levelled to -3 dB peak. 14 sounds + when to use each: Knowledge/sfx-library.md.
    Add licensed ones (Mixkit etc.) to the same folder and use them by name.
  - Follow the playbook: SFX on graphics, not on every cut; text ≥ 100 px; keep inside the safe zone.
- **Order:** clip_finder → trim/reframe → zoom_box → meme_fx → captions → post-everywhere.
- **Not built yet:** gaming kill-feed detection (needs footage of the user's game to tune).

### Auto-reframe 16:9 → 9:16 (tools/auto_reframe.py, built 2026-12-17)
Follows the speaker's face like a camera operator. Gap it fills: ClipsAI's reframing (from ref 40), without its stale deps.
- Run with OpenMontage's python (OpenCV 5 + YuNet face model in `assets/models/`):
  `C:/Users/swari/OpenMontage/.venv/Scripts/python.exe tools/auto_reframe.py in.mp4 -o out.mp4 [--start 120 --dur 45] [--debug]`
- How it works: YuNet face detection at 6 fps → keeps following the same person (nearest face), picks the biggest, most
  confident, SHARPEST face when it has to choose (blurred background faces, posters and TVs lose) → holds position when
  the face is lost → camera = dead zone (12 % of crop width) + critically damped spring (`--follow 5`), snaps on hard cuts.
- Knobs: `--zoom 1.3` tighter crop (face at `--eye-line 0.4`), `--deadzone`, `--follow`, `--size 1080x1920`, `--path-only`.
- `--debug` writes `<out>_debug.mp4`: the wide shot with the face (yellow) and crop window (green). Check it before posting.
- Test (synthetic: a talking head sliding across a 16:9 frame, plus a jump cut): face inside the crop in 96 % of frames
  with a face; misses only where the test slid faster than real camera moves. 35 s clip processed in ~1 min.
- **Split layout for streams** (`--layout split`, built 2026-12-17): facecam stacked on top (40 % of the height,
  `--split`), gameplay crop below. Use it when the streamer is a small corner box over gameplay.
  - Facecam auto-found: a face that stays in one spot (game characters move) AND is alive (painted faces in cover art,
    posters or menus are perfectly still: motion must be at least half the liveliest face's). Then the overlay box =
    the best combination of persistent straight edges around it (time-averaged edge map, scored by how continuous each
    side is along its whole length) or the screen edge it sits flush against, with a mild 1:1–2:1 aspect prior.
  - The tool prints the box as `--cam x,y,w,h`: paste it back to fix it, or give it by hand when auto-detect fails.
  - Gameplay crop is centred (`--game-x 0..1`, `--game-zoom`), nudged sideways up to 25 % if that clears the facecam.
  - `--cam-inset 0.02` trims the overlay border, `--divider 6` adds a black line, `--debug` writes `<out>_debug.png`.
  - Tests (synthetic, GTA VI cover art + a talking head): bordered bottom-left cam found within 2 px; borderless
    top-right cam within 2 px (after adding the liveness check: before it, a painted cover-art face won); a face
    sliding around the frame is correctly refused ("No facecam found"). 30 s renders in ~45 s.
- Neither mode is tested yet on REAL stream footage: put a clip in RAW/ and run both.
- Order with the other tools: clip_finder.py (find + cut) → auto_reframe.py (vertical) → hook_title.py → meme_fx.py /
  zoom_box.py → captions.

### Hook title burn-in (tools/hook_title.py, built 2026-12-17)
The scroll-stopper text over the first ~3 s (idea from [42] SupoClip / Opus Clip). Run AFTER auto_reframe.
- `python tools/hook_title.py clip.mp4 --text "He quit his job for this"` or, for clip_finder output,
  `python tools/hook_title.py Done/clip_*_vertical.mp4 --report Done/report.json` (uses each clip's `caption_idea`, the
  judge's max-8-word on-screen hook; matched by the clip_finder file name as a prefix). Writes `<clip>_hook.mp4`.
- Styles: `pill` (white rounded box, black Segoe UI Black, default) or `outline` (white text, black stroke).
  `--accent word|auto` puts a yellow highlight on one word; `--dur 3` seconds; slide + fade in 0.18 s, fade out 0.3 s.
- Safe zone kept: top 8 % clear, centred between 5 % left and 16 % right (the button column); shrinks to fit 3 lines.
- `--engine decisions` reports have no caption_idea: give `--text` (the tool skips clips with no title and says so).
- Tested on the reframed talking-head clip (pill, report mode) and the split stream clip (outline): renders, audio kept,
  title gone after the set time. Watch for clashes with text already in the source (move/skip the title there).
