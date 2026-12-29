# AI clip finder: notes from @ashenbot ("Clip Farm")

Source: https://www.tiktok.com/@ashenbot/video/7716948907946741005 (posted 12-8, 1:13).
Notes come from TikTok's auto-captions, so the model names below are probably garbled.

## The idea

Most auto-clippers use old heuristics (chat spikes, loudness, keyword lists) to guess which
moments of a stream are good. Ashen's approach:

1. **A cheap video-understanding model watches every second** of the VOD, whether it's 8 or 20 hours long.
   This only works because the model is cheap enough to run over the whole thing.
2. **It acts as a yes/no judge, not a creative model.** For each moment you ask:
   *"Is this a moment worth clipping, based on our rules? Yes or no."*
   (The captions call it "Gemini Decisions", a decision model that doesn't write code.)
3. **Separate, stronger models build the pipeline**: "Quinn 4", probably Qwen, plus Gemini.
   They write the tooling. They don't judge the clips.
4. Your own rules decide the yes or no. That set of rules is the product, and it's what makes one clipper better than another.

## What we take from it

- Judge **fixed windows** (e.g. 30 s, overlapping) one at a time. Ask for a **strict yes/no** with a
  confidence and a short reason. Don't ask for open-ended "find the best moments".
- Keep the rules in **one editable file** so we can tune what "worth clipping" means.
- Join yes windows that sit next to each other into one clip, add some lead-in and tail, then cut with ffmpeg.
- Watch the cost: use low resolution and about 1 fps. Most windows will be "no", so a cheap model wins here.
- Save every verdict so a long VOD can resume after a crash and we can tune thresholds without re-running the model.

## Our version

`tools/clip_finder.py` (rules in `tools/clip_rubric.md`). How to run it is in the top section of the script.
Workflow: put a VOD in `RAW/`, run the script, and clips plus a `report.json` land in `Done/<video-name>/`.

## Update 2026-12-17: "Gemini Decisions" is real
- Google launched the **Gemini Decisions API** on 2026-11-11, powered by **Gemini Decision 1**.
  It answers up to 1,000 yes/no, multiple-choice or rubric-score questions in one fast pass
  over text, images, audio, video or PDFs, and returns a **probability** for yes/no instead of a bare 1/0.
- Closed model, 262K-token context. Reported weak spots: audio emotion detection, and spotting
  AI-generated video. No published long-video benchmark yet.
- One third-party test: 160 clips x 9 yes/no checks, top 7 picked, for about 1.5 cents total (unverified).
- "Quinn 4" in his captions is probably Qwen, used to build the tooling, not to judge.
- **Upgrade path for clip_finder.py:** our judge is `gemini-2.5-flash-lite` asked for a yes/no via
  structured output. Decision 1 is built for exactly this job: every rubric line becomes its own
  yes/no question per window, and the probabilities give a ranking instead of a hard cut-off.
  Not done yet. Needs the Decisions API request format and pricing checked first.

## Ideas for later

- Pre-filter with free local signals (audio loudness spikes, Whisper transcript) to skip dead air before paying for model calls.
- Second pass: send yes windows to a stronger model to set exact in and out points and a title.
- Reframe each clip to 9:16 with face tracking, then add captions (Whisper → burned-in subs, or Remotion/HyperFrames).
