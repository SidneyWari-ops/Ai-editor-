# SFX library: what we have and when to use it

Filed 2026-12-18 from @harrisonniap "Steal my favorite SFX for your next edit" (2026-12-09, 9 s, 647K views,
**45K saves = 7/100**: SFX lists get saved). His 10 sounds, in order, laid out on an editor timeline over a moody desk
shot with the title "Steal my favorite Sound Effects": Metallic Riser, Camera Click, Ding, Mouse Click, iPhone Charging,
Mac Typing, Gear, Camera Shutter, Punch Stop Riser, Cinematic Impact. His caption: "a camera click on the cut, a riser
right before the reveal... sound design does as much for cinematography as colour grading".
Comments ask "is it copyright free?" and "where do I get these?" (he doesn't say), so we **made our own**.

All files: `assets/sfx/`, 48 kHz mono WAV, peak -3 dBFS, synthesised by `tools/make_sfx.py` (ours, no licence issues).
Re-make or vary: `C:/Users/swari/OpenMontage/.venv/Scripts/python.exe tools/make_sfx.py [name ...] [--seed 3]`.

| File | Length | Use it on | Tips |
|---|---|---|---|
| `metallic_riser.wav` | 2.6 s | build-up before a reveal, a big claim, a before/after | end it exactly ON the reveal frame (cut it there); duck music under it |
| `punch_stop_riser.wav` | 2.0 s | riser that stops dead on a hit: title slam, "and then...", the twist | the punch lands at 1.5 s: line that up with the cut |
| `cinematic_impact.wav` | 4.2 s | the reveal itself, a hard cut to black, a big number, logo / title card | once per video max; let the tail ring under the next shot |
| `camera_click.wav` | 0.12 s | a cut to a new shot, a freeze frame, a photo appearing | the "click on the cut" trick: makes plain cuts feel designed |
| `camera_shutter.wav` | 0.3 s | screenshot / photo / polaroid pop-in, flash transition | pair with a white flash frame |
| `mouse_click.wav` | 0.05 s | UI on screen: a button, cursor click, card selected, checkbox | under 100 ms rule for UI; sync to the visual press |
| `mac_typing.wav` | 1.8 s | text typing on, a prompt being written, terminal, search bar | trim to the typing length; keep it low (-12 dB under voice) |
| `ding.wav` | 1.6 s | a correct answer, a tick, "done", a notification card | (older file, kept) |
| `charge_chime.wav` | 0.55 s | "powered up", unlock, success, level-up, a tool switching on | our own two-note blip, not Apple's charging sound |
| `gear.wav` | 1.4 s | mechanisms, "how it works", a process starting, settings, a dial turning | speeds up = something getting going |
| `whoosh.wav` | - | moves, slides, transitions | start 10-20 ms before the move, peak on the biggest change |
| `pop.wav` | - | text / sticker pop-in | under 200 ms |
| `boom.wav` | - | meme hit, big emphasis | 1-3 meme hits per minute max |
| `scratch.wav` | - | record scratch / "wait, what?" stop | before a contradiction |

Rules (from Knowledge/video-techniques.md §SFX, still apply):
- Sound on graphics and reveals, not on every bare cut. Top reels: ~0.4-0.9 audible SFX per 10 s.
- Never the same meme sound twice in a row; never on top of a spoken word.
- Cartoon shorts mix: SFX at -6 dB relative (music +3 dB).
- Use: `tools/meme_fx.py` cue lists take any file in assets/sfx; Remotion projects can import them as `<Audio>`.

Free places for more (check each file's licence): Mixkit (free licence), Pixabay sound effects, freesound.org (CC0
only), YouTube Audio Library (YouTube only). Don't rip sounds out of other people's videos.
