# Knowledge base index and evidence policy

The repository contains several overlapping editorial references. This index assigns each document a role without deleting source material that may contain unique observations.

## Canonical working references

| Topic | Primary reference | Supporting material / status |
|---|---|---|
| General editing patterns | `edit-recipes.md` | `00-patterns.md`, `video-techniques.md`; treat these as a pattern library, not universal algorithm rules |
| Clip selection | `clip_rubric.md` | `ai-clip-finder.md` explains the tool and workflow |
| UGC ad reconstruction | `AI_EDITOR_UGC_AD_REBUILD_MASTER_PROMPT.md` | `AI_EDITOR_KNOWLEDGE_BASE_UGC_REBUILD_ADDENDUM.md` contains retrospective learning and limitations |
| UGC recipe | `ugc-video-ad-recipe.md` | `ugc_ad_recipe_artifact.md` is retained as a compatibility pointer to the canonical recipe |
| Sound effects | `sfx-library.md` | Audio files and `make_sfx.py` |
| Platform / channel research | `clip-editing-source-2026-12.md`, `vidiq-research-2026-12-18.md`, `youtube-platform-updates-2026-12.md` | Time-sensitive; re-check before operational use |
| Channel setup / packaging | `youtube-channel-setup.md`, `clip-channel-clipvolume.md` | Channel-specific notes; do not generalize without fresh data |

## Evidence labels required for future additions

Every claim that affects editing decisions should be marked as one of:

- **Observed** — directly inspected in footage, analytics, an export, or a documented experiment.
- **Sourced** — supported by a named, dated, accessible source.
- **Hypothesis** — plausible explanation that has not been tested.
- **Heuristic** — practical starting point, not a platform guarantee.
- **Unknown** — not verified; do not present as fact.

For experiments, record the sample size, date range, channel / niche, metric definition, and comparison method. Avoid causal language when the evidence is correlational.

## Claims that must not be treated as established rules

The current `ai-editor-knowledge-base.md` contains precise claims about recommendation algorithms, a 77% success factor, a 1,000-view ceiling, a fixed “five-hit streak,” posting cadence, satisfaction surveys, and future monetization thresholds. The repository snapshot does not provide enough primary evidence to validate these as universal platform mechanics. Treat them as hypotheses or remove them from production decision logic until each is supported by current official documentation or a reproducible dataset.

Similarly, fixed title layouts, exact caption word counts, clip counts, and mandatory end questions should be tested as format choices—not imposed on every video.

## Learning loop

For each published edit, capture:
1. Source and format.
2. Hook / story structure and editing changes.
3. Export QA results.
4. Platform and publication date.
5. Analytics with metric definitions and observation window.
6. What changed versus a comparable baseline.
7. What can be inferred, what remains uncertain, and the next test.

One successful or unsuccessful upload is not enough to establish a universal rule.
