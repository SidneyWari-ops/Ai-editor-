# UGC Social Media Video Ad — Universal AI Editing Recipe & Production Spec

> **Specification Version**: 1.0.0 (2027 Baseline)  
> **Target Format**: 9:16 Vertical Short-Form Video (TikTok / Instagram Reels / YouTube Shorts)  
> **Engine Compatibility**: Antigravity, InVideo, Gemini Omni Flash, Kling AI, Local Python (OpenCV/FFmpeg)

---

## 1. Master Output Technical Matrix

| Parameter | Value / Standard | Description |
| :--- | :--- | :--- |
| **Canvas Dimensions** | `1080 × 1920 px` | Standard 9:16 vertical short-form video. |
| **Frame Rate** | `30.0 fps` (or `60.0 fps`) | Constant frame rate (CFR). |
| **Audio Loudness** | **`-14 LUFS`** (EBU R128) | True Peak ceiling `-1.5 dBTP`, max LRA `11`. |
| **Audio Codec** | `AAC-LC`, `44.1 kHz`, `192 kbps` | Studio stereo voiceover track. |
| **Video Codec** | `H.264 / AVC` (CRF 18) | `-preset fast`, `yuv420p` pixel format. |
| **Safe Zones** | Top 15% & Bottom 20% | Top 15% reserved for title header; Bottom 20% clear of UI buttons. |
| **Lighting Palette** | Dark Slate, Warm Key, Neon Rim | `#0f172a` slate background, Cyan (`#00DCFF`) & Magenta (`#DC00FF`) rims. |

---

## 2. Dynamic Variable Script Schema

AI models executing this recipe must parse and replace `[PAIN_POINT]`, `[AUTOMATED_SOLUTION]`, `[TIME_SAVED]`, and `[OFFER_NAME]` dynamically:

```json
{
  "script_variables": {
    "pain_point": "manual video editing by hand",
    "problem_metric": "10+ hours a week",
    "automated_solution": "automated AI video editor",
    "time_to_process": "under 60 seconds",
    "offer_name": "exclusive new year deal"
  },
  "narrative_structure": [
    {
      "segment": "HOOK",
      "time_range": "0.0s - 5.0s",
      "text": "If you're still doing {pain_point} in 2027, stop right now.",
      "expression": "Shocked / Direct eye contact",
      "visual": "Creator talking head (Eye-level MCU, dark hoodie, 1.0x camera zoom)",
      "camera_motion": "Hold direct frame"
    },
    {
      "segment": "PROBLEM",
      "time_range": "5.0s - 11.5s",
      "text": "Most people waste {problem_metric} trying to figure it out manually, and end up quitting by week two.",
      "expression": "Emphatic gesture / Talking",
      "visual": "Creator talking head (1.1x smooth camera push-in)",
      "camera_motion": "Subtle 1.1x ease-in zoom"
    },
    {
      "segment": "SOLUTION_PROOF",
      "time_range": "11.5s - 17.5s",
      "text": "I switched to this {automated_solution}, and it completely handles the process for you in {time_to_process}.",
      "expression": "Screen-recorded visual proof",
      "visual": "UI screen-recording overlay (Timeline, progress bar, metrics, tracking boxes)",
      "camera_motion": "UI animation cut"
    },
    {
      "segment": "PAYOFF_CTA",
      "time_range": "17.5s - 24.0s",
      "text": "Tap the link below to try it out for free and grab the {offer_name} before it closes!",
      "expression": "Warm smile / Pointing down",
      "visual": "Creator talking head + animated CTA arrow + 'TAP LINK BELOW' text",
      "camera_motion": "1.2x camera push-in on CTA"
    }
  ]
}
```

---

## 3. Step-by-Step AI Execution Instructions

Any AI model processing this workflow must follow these 6 sequential steps:

### Step 1: Voiceover Synthesis & EBU R128 Mastering
Synthesize the full text string using a clear, energetic male neural voice, then apply FFmpeg's `loudnorm` filter to master the output to `-14 LUFS`.

```bash
# FFmpeg Mastering Command (EBU R128 -14 LUFS)
ffmpeg -y -i input_raw_voice.mp3 \
  -af "loudnorm=I=-14:LRA=11:TP=-1.5" \
  -ar 44100 -ac 2 \
  scratch/voiceover_mastered.wav
```

### Step 2: Timestamp & Word Alignment Extraction
Extract word-level and sentence-level timestamps using Whisper (`base.en` model) to determine frame-accurate visual cut points and kinetic caption timing.

```python
import whisper

model = whisper.load_model("base")
result = model.transcribe("scratch/voiceover_mastered.wav", word_timestamps=True)

# Generate timestamps array for caption burn-in
timestamps = []
for seg in result["segments"]:
    for w in seg.get("words", []):
        timestamps.append((w["start"], w["end"], w["word"].strip()))
```

### Step 3: Render Mock UI Screen-Recording Proof Overlay
Generate a 9:16 high-tech UI overlay for the `SOLUTION_PROOF` section (`11.5s - 17.5s`) showing:
1. Header bar: `AUTO-CLIPPER AI 2027 PRO` with a live `100% DONE` processing badge.
2. Center canvas: Simulated video preview with a Magenta (`#DC00FF`) face-tracking bounding box.
3. Progress bar: Animated fill from 0% to 100%.
4. Performance metric cards: `HOOK SCORE: 98.4 / 100` and `TIME SAVED: 10.5 hrs/wk`.
5. Timeline tracks: Video track, `-14 LUFS` Audio track, and Kinetic Captions track.

### Step 4: Creator Talking Head Visual Rendering
Render 9:16 frames for the `HOOK`, `PROBLEM`, and `PAYOFF_CTA` segments with:
- **Framing**: Eye-level medium close-up (MCU), maintaining `>=65%` face presence in frame.
- **Attire**: Clean dark hoodie / crewneck (`#191919`).
- **Lighting**: Dark room with soft ambient key (`#3c3250`), left Cyan rim (`#00DCFF`), and right Magenta rim (`#DC00FF`).
- **Camera Push-In**: Scale factor $1.0 \rightarrow 1.1 \times \text{frame\_index} / \text{total\_frames}$.

### Step 5: Safe-Zone Banner & Kinetic Caption Burn-In
During final frame composition, apply two mandatory visual layers:
1. **Top 15% Safe Zone Banner** (y: `60px` to `170px`):
   - Black pill container with Cyan stroke (`3px`).
   - Line 1: `STOP MANUAL EDITING IN 2027` (White, Bold, 1.1x scale).
   - Line 2: `AUTOMATED AI TOOL PROOF` (Teal `#00DCFF`, 0.9x scale).
2. **Lower-Middle Kinetic Captions** (y: `1380px` to `1540px`):
   - Dark pill background (`#0A0A0A`) with Magenta stroke (`#DC00FF`, `3px`).
   - Line 1: Setup phrase in high-contrast White text.
   - Line 2: Core payoff phrase highlighted in bright Teal (`#00FFFF`).

### Step 6: Final Muxing & Encoding Standard
Combine the generated video frames with the mastered `-14 LUFS` audio track using FFmpeg:

```bash
ffmpeg -y \
  -i scratch/temp_ad_visuals.mp4 \
  -i scratch/voiceover_mastered.wav \
  -c:v libx264 -preset fast -crf 18 \
  -c:a aac -b:a 192000 \
  -shortest \
  Done/UGC_Social_Media_Video_Ad_9x16.mp4
```

---

## 4. Multi-Model Adaptor Configurations

If executing through specific AI video generation platforms, pass these exact model settings:

### Option A: InVideo MCP Pipeline
```json
{
  "project_title": "UGC AI Video Editor Ad 9x16",
  "timeline_specs": { "width": 1080, "height": 1920, "fps": 30 },
  "models": {
    "image_generator": "nanobanana_2",
    "talking_head_video": "heygen_photo_avatar",
    "voiceover_tts": "seed_tts_3_0"
  }
}
```

### Option B: Gemini Omni Flash API (`gemini-omni-1.2-flash`)
```bash
python scripts/video/generate_video.py \
  "A modern energetic young male creator in a dark hoodie talking directly to camera with shocked expression, cyan and magenta rim lighting, 9:16 aspect ratio" \
  --aspect-ratio 9:16 \
  --resolution 1080p \
  --duration 10 \
  --output scratch/gemini_creator_hook.mp4
```

### Option C: Higgsfield Marketing Studio
```bash
higgsfield generate create marketing_studio_video \
  --prompt "Young male creator talking to camera, dark hoodie, neon cyan and magenta rim lighting" \
  --mode ugc \
  --duration 12 \
  --aspect_ratio 9:16 \
  --resolution 720p \
  --wait
```

---

## 5. Quality Validation Checklist

Before marking an output video as production-ready, verify:
- [x] **Aspect Ratio**: Exact `1080×1920` (9:16) with zero black pillarboxes/letterboxes.
- [x] **Loudness**: Peak normalization capped at `-1.5 dBTP` and overall audio integrated at `-14 LUFS`.
- [x] **Safe Zones**: Header text stays above `y = 200px`; CTA elements stay above `y = 1720px` to clear platform UI buttons (like, comment, share, audio disc).
- [x] **Pacing & Cuts**: Visual transition occurs every `3` to `6` seconds (Hook $\rightarrow$ Problem $\rightarrow$ Screen Proof $\rightarrow$ CTA).
- [x] **Legibility**: Text overlays pass 100% contrast check on mobile screen sizes (min text height 32px).
