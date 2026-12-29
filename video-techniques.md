# Video techniques playbook

What the video-making repos actually teach, read from their source docs on 2026-12-16.
Use this on every edit. Tags: **[D]** durable principle, **[T]** current trend or house style,
**[?]** stated without a checkable source. Repo key:
- **GE**: Ghost Editor (kurbaitaev/ghost-editor). Its numbers come from audits of real reels.
- **BM**: bang-motion.
- **OM**: OpenMontage.
- **MS**: motion-skills (iart-ai).
- **CAS**: Claude Animated Shorts (mromidev). Its numbers come from 20 reference videos.
- **CS**: claude-shorts.
- **HF**: HyperFrames.

## 0. Before touching the edit
- **Brief in 9 lines** [D] (MS): piece, audience, ONE message, platform, duration, **3 mood adjectives**,
  brand cues, constraints, references (+ what to borrow from each). The 3 adjectives settle later calls:
  "confident, precise, warm" rules out bouncy overshoot AND cold linear snaps.
- **Borrow the rhythm, not the skin** [D] (BM): from a reference take shot length, transition types, attention order,
  energy. Don't take its palette, fonts, layout, lines or one-off gimmicks.
- **Measure a reference before copying it** [D] (GE): an AI "edit log" claimed a lo-fi bed and ~25 sound hits; the real mix
  had no bed and 3 hits. Check on frames/audio, not on a description. Check geometry on full-res frames too.
- **Write the cause, not the feeling** [D] (OM): "music drops out at 0:42, 1.5 s silence, returns at half tempo", not
  "powerful moment".

## 1. Opening (first 1-3 s)
- Frame 1 has something moving and something to read; no logo, no "hey guys", no silent build-up [D] (OM).
- Text on screen within 0.5 s; voice starts at once [D] (OM).
- Hook types that score highest [D] (CS rubric): bold/contrarian, curiosity gap, value promise, pattern interrupt.
  Weak: "So today I want to talk about…". Boosters: a specific number, a named tool/person, "I tested…".
- Story shorts open on **the absurd fact in one line** [D] (CAS): "74 soldiers knocked down an iron bridge just by walking across it."
- Kinetic hook: a giant cropped word at frame 0 [T] (GE `textfx hook`).
- **Hook words** [D] (Kallaway via the hook-doctor skill): topic in line 1 (no delay); plain 6th-grade words (no confusion);
  "you" + a pain point (no irrelevance); contrast A vs B, stated or implied (no disinterest). Hook = 2-3 lines.
- [?] OM's "3-second retention → 2.8x views" table and completion-rate figures have no checkable source; don't quote them as fact.

## 2. Structure templates
- **Short tip, 15 s** (OM): hook 0-1 s → context 1-3 → content 3-12 → payoff/CTA 12-15.
- **Explainer, 30 s** (OM): hook → problem (to 5 s) → solution, visual change every 2-3 s → result → CTA.
- **Mini tutorial, 60 s** (OM): show the finished result first → "X in N steps" → 3-5 steps, ~8 s each → before/after → CTA that loops to the start.
- **Story short, 55-70 s, ~3.7 words/s** (CAS): hook (absurd fact) → setting (year, place, pride) → 3-4 escalating
  beats → the snap → deadpan "Luckily… / Unluckily…" → one idea through an everyday analogy → consequence → callback twist.
  Never narrate what the viewer already sees.
- **Long explainer** (OM): hook → tension/"what most people think" → concept 1 → concept 2 (the wrinkle) →
  palette cleanser (a short break) → key insight + 1-3 s silence → proof → so-what → callback to the hook.
  Connect sections with **"but" / "therefore"**, never "and then" [D]. Hook + tension done by 0:30.
- **Word budgets** (OM): 15 s ≈ 35-40 words, 30 s ≈ 70-80, 60 s ≈ 125-150; short-form VO 180-200 wpm.

## 2b. Retention (Learn By Leo via the retention-pass skill) [D]
- At every moment the viewer must know what they'll miss by leaving.
- Show the most extraordinary thing first: proof, not "watch till the end".
- Fact → question → fact rhythm. Plant a mystery and pay it off later. Make the counterintuitive the hook.
- Stakes, time limits, what could go wrong, competition. When it goes stale, add a new challenge.
- Montage the parts with no conflict. Keep progress visible (worst → best, countdown). Add a VO or text when clarity drops.
- Change the music when the mood changes.

## 2c. Dense 3D product-explainer spec (sina.growthtech, video 7717562597469424909) [T]
His "screenshot this" chart for agent-made animated explainers, read from the frame at 0:35:
| What | Required | Per second |
|---|---|---|
| Key animations (one component acts → another answers → a readable result) | 3+ per scene, 1 per 0.75 s | ~1.3/s |
| Different kinds of move (never the same one twice in a scene) | 4+ per scene, 1 per 0.6 s | ~1.7/s |
| Actions on every word | 2+ per word, 2.5 on average | ~8-10/s (voice at 3-4 words/s) |
| Components working together | 12+ per scene | — |
| Scenes with real 3D | at least half the video | — |

The 30 s beat breakdown he shows: 01 HOOK 3 s → 02 PROBLEM 7 s → 03 SHIFT 6 s → 04 PROOF 9 s → 05 CTA 5 s.
Example: "You've saved 200 recipes. You still order takeout." / "Every recipe assumes you have time…" / "So start with
one dish…" / "Week one: eggs…" / "Pick your dish tonight."

Realistic 3D components: identify the object in the scene → search a real photo of it → model from the photo (no guessing).
Animate with GSAP, including parts moving inside the components. Our version: Sculta or three.js for the model and GSAP/HyperFrames for motion.

When it applies: fully animated faceless explainers (tech, products). It conflicts with GE's talking-head data (hard cuts, face
≥ 65 %); that data is for talking heads. Treat the density numbers as one creator's house style, not a law. Calm or editorial
pieces should use the MS tone cells instead. He sells the "skill folders" (link in bio); not checked.

## 3. Talking head: what the picture shows (MS + GE)
Give every line one treatment [D]:
- **A. Speaker:** nothing over them. Use for the opening line, opinions, stories, emotional beats, the CTA and the close.
- **B. Overlay:** keyword, number counting up, icon, arrow, a short list building.
- **C. Cover:** a full-frame graphic while the voice continues. Use for numbers, comparisons, processes, how something works.

Rhythm rules:
- Open on A and close on A.
- No A stretch longer than ~8 s.
- C stretches run 3-8 s, with a return to the face between them, or it becomes a slideshow.
- Measured limits from GE's audit of 29 reels:
  - B-roll inserts: ≤ 3 per minute, ≤ 25 % of the reel full-screen.
  - **The speaker's face is on screen ≥ 65 % of the time.**
  - B-roll is 20-35 % of runtime.
- **One idea, one image.** A spoken list becomes typography, not B-roll.
- **B-roll sources, in order:** the user's own footage (unused frames count), then stills in one look, then stock that matches. Never 720p.
- Don't hide small glances. Cover only real look-aways (> 0.5 s or > 12°).

**Graphic timing per beat** [D] (MS):
| What it is | When it lands |
|---|---|
| Context the eye can prepare (axes, cards, structure) | ~6 frames early (~0.2 s) |
| A new key fact (amount, %, price, rank) | readable exactly on the word |
| A punchline, negation, answer or conclusion | only on the revealing word |

## 4. Cutting and pacing
- **Hard cuts are the default** [D]: 113 of 119 transitions in top reels were hard cuts, with a median shot of ~3 s (GE).
  Save blur, expand, wipe and glitch for section changes.
- **Visual change every 1-3 s on short-form; no static hold over 3 s** [D] (OM). Pattern interrupts every 2-4 s.
- **Cut on word times, never segment times** [D] (GE). Re-transcribe after cutting: Whisper merges restarts and smears times.
  A long voiced stretch with few words is a hidden retake.
- **Keep ~0.2 s of breath between sentences** (GE). Trim dead air over 1.5 s down to ~0.5 s (OM).
  Keep natural 0.3-0.8 s pauses and emphasis pauses.
- **J-cut / L-cut ~0.5 s** to smooth joins; a hard cut at a topic change [D] (OM).
- **Hide jump cuts with short dissolves, not a zoom on every cut** [D]. Use at most 3 comic punch-ins (GE).
  4K vertical gives two shot sizes (wide/tight) from one camera.
- **Speed ramps:** 1.2-1.5x for setup, 1.0x for the payoff (OM).
- **Cut picture and voice at the same frame-snapped times,** or the voice drifts (GE).

## 5. Captions and on-screen text
**Sizes at 1080 wide** [D]:
| Element | Minimum | Source |
|---|---|---|
| Captions | 42 px+ | OM |
| Body copy | 44 px | BM |
| Labels | 34 px | BM |
| Titles | 100 px+ | BM |
| Anything | never below 30 px | BM |

If something doesn't fit, split it into another beat; don't shrink it.

**Safe zones (1080×1920)** [D]:
- Universal: keep text inside the centred 900×1400 area.
- TikTok: 108 px top, 320 px bottom and 120 px right are dead.
- Reels: 210 px top and 310 px bottom are dead.
- Shorts: 120 px top and 300 px bottom are dead.

**Cue length** [D] (OM):
- Vertical: 3-4 words per cue, ≤ 20 characters per line.
- Horizontal: 6-8 words per cue, ≤ 42 characters per line.
- Dwell time: about 13-15 characters per second, 0.5 s minimum and 5 s maximum per cue.

**Rules** [D] (GE, BM):
- Never cover the face. Use face-aware placement: below the chin or above the head, never on the eyes or mouth.
- Hide the captions while a headline says the same words.
- One emphasis mechanism per video. Choose one:
  - **none:** dim words brightening;
  - **pill**;
  - **underline**;
  - **marker:** a highlighter stroke;
  - **box**;
  - **colour:** the word's colour changes;
  - **strike:** "not X → Y".
- Light accent colours need dark text.
- No em dashes on screen.
- Short lines get no full stop; use punctuation only when it changes the meaning.
- Use sentence case at weight 500-600; save ALL CAPS bold for one emphasis scene (BM).
- A claim over ~6 words becomes two beats or a visual (BM).
- Hierarchy per beat: the sentence first, the main object next, details last.

**On-screen text (not captions):** 3-5 words, in the top 40 % of the safe zone, entering with a 0.2-0.3 s pop (OM).

**Fonts:**
- Captions: plain bold sans is fine (Inter, Montserrat).
- Titles and display text: pick a font with character. BM bans Inter, Poppins, Montserrat and Roboto for display.
- Use 1-2 families per video [D].

**Caption styles** [T] (CS):
- **Bold:** Montserrat 800, upper case, 72 px, 2-3 words, white with a yellow active word, 3 px outline, spring pop ~1.05.
- **Bounce:** Bangers 84 px, 1-2 words, rotating colours.

These are the common "guru" looks. Fine to use, but they don't stand out.

## 6. Motion and easing
- **Asymmetric in/out** [D] (BM): enter slow-firm in 0.7-1.3 s (`power4.out`) and exit fast in 0.35-0.55 s (`power2.in`).
  Symmetric motion feels mechanical.
- **Strong ease-out** [D] (MS): ~15-25 % influence on the launch and **80-90 % on the settle**. Easy Ease (33/33) is only a start.

**Tone cells** (MS, CSS cubic-bezier, mapped to GSAP):
| Tone | Easing | Base duration | Stagger | Travel / scale |
|---|---|---|---|---|
| Calm + soft | (0.4,0,0.2,1) | 0.6 s | 120 ms | ≤ 16 px, no overshoot |
| Calm + sharp | (0.22,1,0.36,1), exits (0.4,0,1,1) | 0.4 s | 60 ms | ≤ 24 px, overshoot ≤ 2 % |
| Kinetic + sharp | (0.16,1,0.3,1) | 0.25 s | 40 ms | big moves, 1.18→1 overshoot, hard cuts on beats |
| Kinetic + soft | (0.34,1.56,0.64,1) or a spring | 0.4 s | 80 ms, irregular | bouncy |

**Camera** [D] (CAS measured on 20 reference cartoons):
- Moves: ~6 per 10 s, median peak ~14 px/frame.
- Attack and release: ~10 frames each, roughly symmetric. A 3-frame snap reads as a glitch.
- Moves are small: ~100 px or ~23 % zoom.
- In quiet moments the camera keeps a slow push-in (~0.14 %/frame); push-ins outnumber pull-outs 2:1.
- No hand-held float.
- Impact shake: the offset flips every frame (15 Hz), ~3 px, gone in 6-8 frames.
- Whip pans are rare (~0.5 per minute), with heavy motion blur.

**Shot size = "zoom"** [D] (BM): move the camera to the element that is talking (wide → medium close-up → close-up).
- Text appears after the camera arrives.
- Don't bounce between near and far faster than people can read.
- Hold shots get a slow push so they never freeze.

**Transitions** (BM menu): push-through 3D, a card rotating in, an object passing the lens with thickness, a light sweep covering 40-60 % of the frame, a mask reveal through a brand shape, a whip with directional blur (120-200 px, 18 px blur, 0.3 s), rack focus, overlapping element choreography, a background change behind a cover.
- Use at least 2 kinds per video, with at least one that has depth.
- Use a wipe at most twice.
- Rejected as defaults: flat colour bars sweeping the frame, and the same transition on every cut.

**Anti-slideshow test** [D] (BM). Screenshot a frame and ask:
- Could it be a corporate slide unchanged?
- Does the eye know where to look within 0.2 s?
- With the text hidden, is the background still alive but quiet?
- Does something move because of the camera, not only its own animation?
- Fail signs: 3 levels of text in one scene; Ken Burns as the only motion; every scene fading in and out like a slide.

**Use 1-2 "special moments"** [D] (BM): save the most expensive effect for once or twice per video.

**Backgrounds** [D] (BM, MS):
- Never flat or static: use gradients, light, grain or slow drift.
- Behind text, keep the background dark (≤ 25 % luminance) or bright (≥ 80 %), never mid-busy.
- Default to light surfaces. Neon-on-black is the AI-video cliché; use dark only for code, night or cinema subjects.
- Don't let every video share one look: vary at least 3 of palette, font, background style and signature motion between projects.

## 7. Sound
**Loudness** [D] (OM, GE):
- Final mix at -14 LUFS (talky content -16 to -14), true peak ≤ -1 dBTP.
- Level the voice first; never add gain to the finished mix.
- Denoise capped at ~20 dB (full strength sounds watery).

**Music under speech** [D] (OM):
- Duck it 18-20 dB below the voice.
- EQ out 2-4 kHz on the music so speech stays clear.
- Use instrumentals only under voice, with even tracks (no drops).
- Tempo: 90-110 BPM for explainers, 120-140 for energetic pieces.

**SFX** [D] (OM, GE):
- Whoosh: 400-500 ms, starting 10-20 ms before the visual, with its peak on the biggest visual change.
- Pop under 200 ms for text; click under 100 ms for UI; impact under 300 ms for a reveal.
- **Put sound on graphics, not on bare cuts.**
  - Top reels have ~0.4-0.9 audible SFX per 10 s.
  - Meme sounds: 1-3 per minute, never the same one twice, never on a word.
- Licensing: Mixkit is free. Other people's meme clips are risky, and on YouTube they trigger Content ID.

**Matt D'Avella style** (see 00-patterns): tonal SFX and one licensed song.

## 8. Checking before you post
- **Snapshot every beat and look before rendering** [D] (GE, BM, MS). Lint passed six visual bugs in GE's first build.
  Our tools: Playwright, `/watch` on our own draft, bang-motion `scripts/snap.mjs`.
- Show the user an approval sheet (a frame at every cut) and a low-res phone preview before the final render [D] (GE).
  Allow at most 3 fix rounds, then the user decides.
- Check that no caption or overlay touches the face, that everything is inside the safe zone, that captions say what was said,
  and that no numbers or quotes are made up (MS).
- Upload as H.264 MP4 at 8-15 Mbps (below 5 Mbps gets downgraded) (OM).
- Keep a taste log: record every correction in the user's words and apply it next time (GE).

## 9. Which tool for which job
| Job | Tool |
|---|---|
| Talking-head reel with captions, cards, B-roll | Ghost Editor recipes (not installed; needs Gemini keys) or OpenMontage talking-head + Remotion |
| B-roll layer over a finished talking head | motion-skills `talking-head-b-roll` (not installed) |
| Opener, promo, kinetic type, 30-90 s explainer | bang-motion (installed) |
| Illustrated stills / draw-on GIFs, free | claude-drawing (installed) |
| Cartoon story short (2D characters, 3D world) | Claude Animated Shorts (three.js + Remotion) |
| Long video → clips | claude-shorts (scoring rubric above), our clip_finder |
| Study a reference or our draft | `/watch`, OM video-reference-analyst |
| HTML → MP4 | HyperFrames (free core). Its reverse-any-video and style templates are **Pro (paid)** and send a usage beacon. |

## 10. Cost and workflow lessons (GE, measured)
- Context is the cost: start one fresh helper per reel instead of building reel 3 in a session that holds reels 1 and 2.
- Use a strong model for creative calls (takes, hook, beats) and a cheaper one for renders, QA and file moves.
- Block on renders in one call; don't poll them turn by turn.
