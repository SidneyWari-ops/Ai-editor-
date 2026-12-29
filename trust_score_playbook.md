# Trust Score playbook

Notes taken from Apex Empire's TikTok "If You Master Trust Score, You Master Views on YouTube"
(Devin Sinath, faceless YouTube Shorts operator). These are one operator's field rules, not
official YouTube numbers. `ytagent/playbook.py` encodes them; tune them against your own analytics.

## Upload cadence
- Start at **1 Short / day**. Time of day doesn't matter; never let **24 h** pass without an upload
  (a missed day lowers trust).
- When the channel's **48-hour mark** (views a Short gets in its first 48 h, shown in Studio)
  reaches **50K** → **3 / day, 2 h apart**.
- At **150K** → **5 / day**. Then pause and evaluate.
- If views per video drop after stepping up (diminishing returns), **step back down**. Every channel
  differs; test.
- High-trust channels can shorten the gaps later. A new channel posting dozens a day gets suppressed.

## Swipe ratio (viewers who stay instead of swiping away)
| Niche | Target |
|---|---|
| Ranking | 70–75% works, 78%+ gets pushed, 80%+ does well regardless |
| Minecraft / meme commentary | ~81% |
| Commentary (general) | 75–83% |
| Animation | ~81% |
| Storytelling / face content | 75–85% |
Broad, high-demand niches (large total addressable market) can get away with lower swipe ratios.

## Average view duration vs length of video
- Very short (≈7–10 s): **200–300%** (rewatches/loops).
- 10–30 s: above **100%** (10 s → 11 s+, 25 s → 26 s+).
- 30–50 s: **100%+**.
- 60 s+: under 100% is fine (a 60 s Short at ~50 s AVD still performs).
- Story-driven longer Shorts: don't over-edit for retention; let the story breathe.

## Engagement (rough point weights; comments matter most right now)
Like ≈1 · Comment ≈4 · Subscribe ≈1 · Share ≈2 · Sound click ≈2 · Full rewatch ≈2 ·
Visit channel and watch more ≈3–4.

Targets per **1,000 views**: **10 likes**, **5 subs**, **3 comments** (3 is hard; aim for it).
A Short at 1M views with zero comments is unlikely to be pushed further.

## Views per viewer (VPV)
Golden number **2.0**. Use the Shorts **related video** link to send viewers to more of your videos.
Find it in Studio → Analytics → Content → "Average views per viewer".

## Protection
- RPM does **not** affect trust score.
- Don't spam viral hashtags (shadow-ban risk). A geo hashtag like **#USA goes in the description,
  not the title**.
- Never reuse the same title; avoid templated content; change formats now and then.
- AI voices are fine if the content is transformative. Vary voices and scripts. YouTube matches
  repeated audio and pixels across uploads.

## Deliberately left out
The video also suggests listing the US as country of residence regardless of where you live, and
using a different phone number/ID after a ban. Both break YouTube's terms (misrepresentation and
ban evasion), so the agent does not do or recommend either.
