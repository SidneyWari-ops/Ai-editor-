# Clip editing source: Lacy AI Shorts (December 2026)

What was learned while editing these clips. Labels: **[done]** built or checked in this session, **[notes]** from your own knowledge files, **[unverified]** a claim nobody has proven.

## 1. Videos built

| File | Source | Length | Idea |
|---|---|---|---|
| lacy_clix_vertical | Lacy x Clix | 51 s | Straight vertical cut |
| lacy_teaches_jarvis_vertical | Teaches Jarvis | 60 s | Straight vertical cut |
| lacy_jarvis_reference_style | Teaches Jarvis, 12.5 s onward | 30 s | Story-stage headers |
| lacy_no_waiting | Lacy x Clix, 7.3 to 20.5 s | 13 s | One outburst |
| lacy_chess_caught | Lacy chess, 5 to 30 s | 25 s | Suspicion, then end card |
| lacy_jynxzi_both_povs | Lacy + Jynxzi | 31 s | Cold open, setup, catch |
| v1_story_two_pov | Lacy + Jynxzi | 31 s | Two-line header, highlighted words, badges |
| v2_ranking | Jarvis, Clix, chess | 32 s | List fills in, order 2-5-3-4-1 |
| v3_blur_template | Lacy x Clix | 49 s | Blurred background, 3-line title |

No view or retention results for these yet.

## 2. Editing lessons [done]

- Watch the footage and transcribe it before writing a storyboard. A brief asked for a wall edit that the chosen stretch did not contain.
- A two-POV story worked well: 2 s of the payoff, the setup from one streamer, then the reaction from the other. You said you loved the first chess cut and asked for both sides.
- Confirm two angles are the same match (same game link and opening) before joining them.
- Hooks must match the footage. "AI 1v1 box fights Lacy" was wrong because Lacy was coaching.
- Put only what sources support on screen. An accusation card over the wrong match would be a false claim.
- When the screen leaves the game (desktop, stream dashboard), switch to face cams. This hides chat and account pages.
- Blur chat when the full 16:9 frame is shown.
- Keep burned-in captions from the source rather than stacking new ones on top.
- A streamer who stands up leaves the cam showing only a jersey. Don't punch in during those moments.
- Keep captions mid-screen, away from the bottom buttons.

## 3. Layouts and crop boxes (1920x1080 sources, w:h:x:y) [done]

| Source | Face cam | Gameplay or board |
|---|---|---|
| Teaches Jarvis | 430:240:30:0 | 884:1080:518:0 |
| Clix, Lacy cam | 262:272:112:0 | 858:1080:531:0 |
| Clix, Clix cam | 208:216:1690:430 | (same) |
| Lacy chess | 525:272:1395:8 | 812:812:235:150 |
| Jynxzi chess | 537:279:1383:700 | 774:774:411:187 |

Chess layout on 1080x1920: header 0 to 180, cam 1080x560 at y 180, captions near y 820, board 960x960 at y 900.

Check a full frame before trusting any crop. The first Clix cam box showed gameplay instead of the face.

## 4. Pipeline used here [done]

1. `ffprobe` for size and length.
2. Contact sheet with `ffmpeg` (`fps`, `scale`, `tile`) to find the moments.
3. Speech to text: `sherpa-onnx` with Whisper small.en and Silero voice detection.
4. Correct names by hand. "Jarvis" was often heard as "Junior"; some "Junior" lines are still unconfirmed.
5. `ffmpeg`: `crop`, `scale`, `overlay` with `enable=between(t,a,b)` for punch-ins, ASS subtitles for text.
6. `loudnorm=I=-14:TP=-1.5`.
7. Check frames from the render before sharing.

Caption word timing was estimated from phrase length, not measured.

## 5. Your local tools [notes, not run here]

- `python tools/auto_reframe.py in.mp4 -o out.mp4 --layout split --split 0.4` (add `--cam x,y,w,h` if auto-detect fails)
- `python tools/hook_title.py clip.mp4 --text "..." --dur 3`
- `python tools/zoom_box.py apply clip.mp4 --zoom start,end,x,y,w,h`
- `tools/meme_fx.py`: cue list with files from `assets/sfx`
- Order: find, reframe, hook title, zoom or effects, captions, post.

Run each with `--help` first. Earlier commands with flags such as `--input` and `--duration` were guesses and should not be used.

## 6. Format rules from your notes

- Open on the strangest moment, end on the payoff. [notes]
- A title that states the whole premise, up to 3 lines, or a two-line header. [notes]
- Ranking lists that fill in keep a reason to wait. [notes]
- End with an on-screen question. [notes]
- Sound effects on reveals, not every cut, and not over words. [notes]
- 3 to 5 hashtags, creator credit in the description. [notes]

## 7. Treat with caution

- "Format is 77% of success", upload tiers, trust-score points and clipper income figures are **[unverified]**.
- One generic upload time is not reliable. Use your own Studio audience data.
- Channel audit: Speed robot Shorts got 2,576 and 2,043 views; one Lacy Short got 297. Too small to prove a rule. The stated total of 4,609 views does not match the rows (4,938).
- Partner Program change to 20M Shorts views in 90 days in 2027: in your notes, check YouTube's own page.

## 8. News context used (December 2026, from web reports)

Reports said Lacy used OpenAI's Skydive AI in a chess game against Jynxzi, Jynxzi spotted it, Chess.com banned Lacy, and Lacy said he was testing. Recheck before quoting.
