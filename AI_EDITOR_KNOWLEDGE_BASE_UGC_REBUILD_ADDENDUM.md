# AI Editor Knowledge Base — UGC Rebuild Retrospective and QA Addendum

**Version:** 1.0  
**Added:** 2026-12-29  
**Scope:** Short-form UGC / AI product ads; applies across TikTok, Instagram Reels, and YouTube Shorts.

This addendum supplements the existing AI Editor Knowledge Base and UGC Social Media Video Ad Recipe. It does not silently replace all prior guidance. Where older recipe instructions conflict with this addendum—especially unsupported claims, fabricated UI proof, or unverified QA checkmarks—this addendum takes precedence.

---

## 1. Retrospective: what happened in the rebuild

The previous rebuild started with an existing 24.3-second vertical ad. The source was inspected and transcribed. Its original copy contained strong factual-sounding claims, including time savings, automated completion time, and a free / limited-time offer. Those claims were not substantiated by the available project evidence, so they were not carried into the new cut.

A new direction was built around a creator portrait, one generated product-demo clip, a custom illustrated / animated workflow dashboard, a text-led narrative, and an original electronic soundbed. The final delivered file was 25 seconds, 1080 × 1920, 30 fps, H.264 video with AAC audio. The file's technical metadata and remote upload were confirmed.

Important limitation: the final render was not successfully inspected frame-by-frame or watched through by the model. Technical metadata was verified; visual and creative quality were not. The result must therefore not be recorded as a visually approved or five-star ad.

## 2. What worked

| Practice | Observed result | Reusable lesson |
|---|---|---|
| Inspect and transcribe source | Unsupported claims were identified before reuse | Audit source content before writing a new script |
| Change the narrative | The rebuild was not merely a color / contrast pass | Rebuild the idea, story, and visual language when the source concept is weak |
| Add new generated material | A creator portrait and one generated demo clip were produced | Use generated assets to fill specific creative gaps, not as decoration |
| Build custom workflow graphics | The new cut had a clearer product-workflow metaphor | Custom graphics can communicate process when authentic screen capture is unavailable |
| Avoid poor TTS fallback | A failed TTS install did not force a robotic voice into the ad | If clean voice is unavailable, design a deliberate text-led version |
| Verify export metadata and upload | The MP4 format and delivery were confirmed | Keep technical verification as a separate QA stage |
| Remove unsubstantiated performance claims | New script avoided inherited time-saving promises | Claim discipline protects credibility and reduces compliance risk |

## 3. What failed or was not proven

| Issue | Evidence / status | Required correction |
|---|---|---|
| Video generation capacity | Four generation jobs were attempted; only one completed | Test a short shot first and design a fallback before building the edit |
| Presenter motion | Portrait was a still with camera movement, not a lip-synced / animated presenter | Label it as a portrait bookend; use real or generated motion if presenter performance is required |
| TTS workflow | `edge-tts` installation was blocked by environment permissions | Do not assume package installation will work; test voice pipeline early and keep text-led fallback |
| Final visual inspection | Contact-sheet / still inspection did not return successfully; full playback review was not completed | Do not mark creative QA passed; generate a contact sheet and review the exported file |
| Mock dashboard | Custom UI was illustrative, not authenticated product capture | Never frame mock metrics or states as real product evidence |
| Local artifact path | A `file:///C:/...` path was not accessible to the remote environment | Use attached / uploaded files; explicitly report inaccessible local paths |
| Five-star quality | No full visual review or scored QA occurred | Record as technically delivered, visually unverified |

## 4. Corrected production process

### Phase A — Source audit
- Inventory all files and verify access.
- Probe media metadata and inspect scene changes.
- Transcribe audio and manually check critical lines.
- Extract product facts, offer details, and CTA destination.
- Classify claims as verified, user-provided but unverified, unknown, or prohibited.
- Do not use unsupported numbers, savings, results, testimonials, urgency, or feature claims.

### Phase B — Creative development
- Identify audience, pain point, one promise, proof, and CTA.
- Create three distinct concepts, varying narrative and visual metaphor.
- Score concepts for clarity, originality, proof potential, feasibility, and risk.
- Select the strongest route and write a beat sheet before visual production.
- Avoid copying a reference's exact design, script, characters, or distinctive identity.

### Phase C — Asset and tool plan
- Prioritize real product screen recordings, real footage, and authentic assets.
- Use generated video only where motion adds meaningful value.
- Generate a short test shot before committing credits or building the full timeline.
- If generation fails, redesign the shot: kinetic typography, editorial collage, 2D/3D graphics, authentic footage, or UI animation.
- If voice generation is unavailable or poor, use a deliberate text-led concept rather than low-quality narration.
- Keep a record of failed jobs, fallback decisions, and tool limitations.

### Phase D — Edit and sound
- Make the first frame clear with sound off.
- Use one dominant focal point and one primary message at a time.
- Use captions that match actual speech; do not invent dialogue.
- Keep motion motivated and transitions varied but restrained.
- Make product proof legible and truthful.
- Use licensed / original audio, duck music under speech, and mix for clean mobile playback.
- Use -14 LUFS integrated and ≤ -1.5 dBTP as a practical starting target; verify the actual export.

### Phase E — QA and delivery
Separate two gates:

**Technical QA**
- 9:16 dimensions and correct orientation.
- Correct frame rate and duration.
- H.264 / MP4, compatible pixel format, AAC audio.
- No unintended black bars, missing frames, corrupt frames, sync errors, clipping, or accidental silence.
- Captions / CTA clear of platform UI.
- File opens and plays end-to-end.

**Creative QA**
- First-frame comprehension.
- Story clarity and pace.
- Authentic proof and factual accuracy.
- Mobile readability.
- Visual continuity and art direction.
- Sound quality and purposeful SFX.
- CTA clarity and credibility.
- Full-speed playback reviewed, not just a metadata probe.

A file can pass technical QA while failing creative QA. Do not collapse the two.

## 5. Quality scorecard

Rate each from 1 to 5, with a specific reason:

1. Hook clarity and interruption.
2. Audience relevance.
3. Narrative coherence.
4. Authentic product proof.
5. Visual art direction.
6. Motion and pacing.
7. Mobile legibility / safe zones.
8. Audio mix.
9. CTA credibility.
10. Technical integrity.

**Production-ready rule:** no category below 3; hook, proof, visual craft, audio, and technical integrity at least 4; no unresolved rights or factual issues; exported file visually and audibly reviewed. If not checked, mark `NOT VERIFIED` rather than assigning a score.

## 6. Practical tips and tricks

- Pause on frame one. If the viewer cannot identify the subject or tension instantly, change it.
- Watch muted. The story should still be understandable.
- Watch at phone size. Remove detail that becomes visual noise.
- For each product claim, identify the exact source or frame that proves it.
- Keep one audience, one promise, one main message, one CTA.
- Never use a generated still as proof of motion or presenter performance.
- Never use mock UI metrics as real evidence.
- Generate only the shots that need generation; use real footage and graphics where they are stronger.
- If the voice pipeline fails, switch deliberately to text-led storytelling.
- Test a generator with one short shot before committing the whole concept.
- Create a contact sheet from the final export, inspect scene boundaries and the densest text frame, then watch the full video.
- Preserve a known-good render and version every revision.
- Never tick a QA box because a script intended to perform the check; tick it only after checking the output.

## 7. Superseded or cautionary guidance from the earlier recipe

The older recipe includes a sample script with claims such as “10+ hours a week,” “under 60 seconds,” and a “free” / limited-time offer; a mock UI with “100% DONE,” “HOOK SCORE: 98.4 / 100,” and “TIME SAVED: 10.5 hrs/wk”; and a quality checklist with boxes already marked complete.

These elements are examples only and must not be treated as verified product facts. They must not be copied into an ad unless independently confirmed. Pre-checked QA boxes are invalid; all checks must be performed on the final render.

## 8. Evidence status for this case study

- **Observed:** original ad transcript; unsupported claims were removed; one generated product-demo clip completed; creator portrait generated; custom dashboard / workflow graphics created; text-led edit and soundbed produced; 25-second 1080 × 1920, 30 fps H.264/AAC output; metadata and upload confirmed.
- **Observed limitation:** four generation jobs attempted, one completed; voice package installation failed due permissions; local Windows file URI was inaccessible.
- **Not verified:** full visual review, full-speed playback review, final mobile readability, final creative score, actual ad performance, conversion performance.
- **Inference:** text-led storytelling was a reasonable fallback to poor TTS; the dashboard gave a coherent process metaphor. These are production judgments, not measured performance results.

## 9. Future learning log

For every new project, record:
- concept and why it was chosen;
- concepts rejected and why;
- assets and tools actually used;
- generation failures and fallbacks;
- verified product claims;
- render versions and exact changes;
- technical QA status;
- creative QA status;
- user feedback;
- later performance data, if available.

Do not generalize a single project's outcome into a universal algorithm rule. Promote a technique to “proven” only after repeated, comparable evidence. Otherwise label it as a hypothesis or useful heuristic.
