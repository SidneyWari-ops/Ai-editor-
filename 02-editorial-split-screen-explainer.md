# Style 02: Editorial split-screen explainer (short-form tool showcase)

Reference: dr_cintas, "I just found this open-source AI that automates YouTube content creation"
(TikTok, 0:38, 1080x1920). https://www.tiktok.com/@dr_cintas/video/7701364651250044174
Stats when analysed: 1,893 likes, 25 comments, 2,465 saves, 537 shares (saves > likes again).
Method: frame-difference scan every 0.2 s plus contact sheets; cuts accurate to about ±0.2 s.
Audio not analysed.

## The short version
The opposite of style 01: something changes on screen every ~2 s. One continuous talking-head
take sits underneath, and a designed "spec sheet" graphic layer swaps above or over it.
The edit cycles between three layouts:
- **Split:** graphic panel on top (~55%), talking head on the bottom (~45%).
- **Full graphic:** the cream panel fills the whole screen, voice continues underneath.
- **Full face:** talking head fills the screen (used 2x as a "breather"/emphasis beat).

## Look (the graphic layer)
- Background: warm off-white / cream paper, thin light vertical grid lines.
- Header strip on every panel: tiny monospace label "OPENMONTAGE" left, repo path right,
  thin orange rule under it.
- Section counter top-left, monospace: "01 — JUST FOUND", "02 — WHAT IT DOES" ... "13 — WHO YOU NEED".
  Works as a progress bar: viewer feels the video moving forward.
- Headline: big black heavy grotesk sans, sentence case, short ("Makes entire", "Voiceovers.",
  "Find footage.", "Render the final.").
- One accent colour: orange-red (the "+" in "43+", the giant "1", progress bars, a full stop).
- Big stat numbers as standalone beats: "43+" tools, "524+" skills, "15+", giant "1", "0%".
- Product screenshots/footage placed in clean rounded rectangles inside the panel, never full-bleed.
- Strikethrough reveal: "Editor / Production team / Scriptwriter" in black, then struck through
  in orange ("you don't need these anymore").
- Full-face shots get one small lower-third chip: "OPEN SOURCE | ★ 72,279 on GitHub".
- No word-by-word captions on the main body (only in the end card).

## Structure (0:38)
| Time | Layout | What's on screen |
|---|---|---|
| 0.0-2.4 | Split | Typewriter "I JUST" -> "Open" + GitHub logo. Hook line in the first 2 s |
| 2.4-8.2 | Full graphic | "Makes entire YouTube videos" + thumbnail grid -> "A full production team." role list (Producer, Director, Narrator, Composer...) |
| 8.2-10.6 | Split | App screenshots: script writer, storyboard frames |
| 10.6-15.8 | Full graphic | Pipeline tabs Find / Generate / Voice / Edit / Render: "Find footage." -> voice waveform "Voiceovers." (ElevenLabs, Piper, Fish) -> "0%" bar "Render the final." |
| 15.8-17.0 | Full face | GitHub-stars chip |
| 17.0-23.8 | Full graphic | "43+" tools list -> "524+ skills" grid -> "15+" -> "Paste a video you love." -> sources (archive.org, commons) "0/5" |
| 23.8-25.8 | Full face | Emphasis beat |
| 25.8-28.2 | Split | Giant orange "1" -> quote card "Your ideas. A whole studio to make them." / "Make the entire video for me." |
| 28.2-31.6 | Full graphic | "Editor / Production team / Scriptwriter" -> strikethrough |
| 31.6-34.6 | Split | Example outputs it made (sci-fi shot "Signal from tomorrow", 3 sample renders) |
| 34.6-38.1 | End card | Black canvas, floating rounded cards of his other videos + a screenshot of his profile "Follow" button, short word captions ("If you want", "about the", "follow"). Follow CTA |

About 17 layout changes plus ~10 content swaps inside panels: a new visual every ~1.5-2.5 s.

## Script (TikTok auto-captions) synced to visuals
Plays: 33K. The script is 14 short lines, ~95 words in 38 s (~150 wpm). Each line = one visual beat.
| Time | Spoken | On screen |
|---|---|---|
| 0.0-3.8 | "I just found an open source AI that makes entire YouTube videos" | Typewriter "I JUST" -> "Open" + GitHub logo -> "Makes entire" |
| 3.8-7.9 | "from start to finish. It's basically a full production team in one AI." | "Makes entire YouTube videos" grid -> "A full production team." role list |
| 7.9-10.4 | "It can write scripts, create storyboards," | Script-app screenshot -> storyboard frames |
| 10.4-13.2 | "find footage, generate B-rolls and voiceovers," | "Find footage." -> "Voiceovers." waveform |
| 13.2-15.6 | "edit everything and render the final video." | "0%" progress bar "Render the final." |
| 15.6-18.7 | "It also comes with over 100 production tools," | Full face + GitHub-stars chip -> number counting up (43+ caught mid-count) |
| 18.7-21.6 | "700 AI skills, reference-based creation," | "524+ skills" counting up -> "Paste a video you love." |
| 21.6-23.7 | "and built-in live web research." | Sources list (archive.org, commons) "0/5" ticking |
| 23.7-26.5 | "So I give it a YouTube channel idea and one goal:" | Full face -> giant orange "1" |
| 26.5-28.1 | "make the entire video for me." | Quote card "Make the entire video for me." |
| 28.1-30.7 | "No editor, no production team or scriptwriter." | Three words, then strikethrough |
| 30.7-34.5 | "Just AI. And it generated high-quality videos like this right here." | Example outputs |
| 34.5-38.0 | "If you want to learn about the latest AI news and tutorials, follow for more." | End-card collage + Follow button |

Takeaways from the script:
- **Visuals are literal.** Almost every noun he says appears on screen as the headline at that
  moment ("footage", "voiceovers", "render", "1 goal", "no editor").
- **Numbers count up.** The "43+" and "524+" frames are mid-animation toward 100+ and 700+.
- **Script formula:** discovery hook ("I just found…") -> what it does -> feature list as fast
  verbs -> big numbers -> personal test ("So I give it…") -> what it replaces -> proof -> follow CTA.
- The captions are TikTok's auto-captions (switchable CC), not burned in, which is why the body has no on-screen subtitles.

## Why it works
- Pattern interrupt every ~2 s, but it looks calm and premium (one palette, one font system).
- Numbers do the persuading: "43+", "524+", "72K stars" are each their own beat.
- Section counter = sense of progress, keeps people to the end.
- Face stays on screen most of the time, so it still feels personal.
- Save-bait: it's a tool reference people want to come back to.

## How to recreate (CapCut / Premiere / After Effects)
1. Record one continuous talking-head take (vertical, medium shot, soft practical lights behind).
   Tighten pauses with cuts hidden under graphic changes.
2. Build a graphic template once: 1080x1920 cream (#F2EEE6-ish) panel, faint vertical grid lines,
   header strip (tiny mono label left/right + thin orange rule), section counter "NN — LABEL".
   Fonts: heavy grotesk (Inter Black / Neue Haas Display Bold) + a monospace (JetBrains Mono / IBM Plex Mono).
   Accent orange-red (#E8552B-ish).
3. Split layout: panel 0-1050 px tall on top, talking head cropped to fill 1050-1920 below.
4. Script each sentence into one beat: one headline or one number + one screenshot per beat.
5. Alternate layouts: Split -> Full graphic (for lists/numbers) -> Full face (for the punchline),
   roughly every 2-5 s. Keep the voice continuous across every change.
6. Animate simply: typewriter on the opening words, number counts up, list items stagger in,
   strikethrough draws left to right. Hard cuts between beats.
7. End card (~3 s): dark background, collage of your other videos + follow button screenshot.

## Ideas to steal for our edits
- The numbered section counter (also fixes style 01's missing "3/10" counter).
- Big standalone stat beats with one accent colour.
- Strikethrough "you don't need X anymore" reveal.
- Lower-third credibility chip (stars, revenue, followers) on face shots.
