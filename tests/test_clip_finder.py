import unittest

import clip_finder


class ClipFinderTests(unittest.TestCase):
    def test_fmt_formats_hours_minutes_seconds(self):
        self.assertEqual(clip_finder.fmt(3661), "01h01m01s")

    def test_windows_cover_duration_with_overlap(self):
        self.assertEqual(
            list(clip_finder.windows(55, size=30, step=20)),
            [(0.0, 30), (20.0, 50), (40.0, 55)],
        )

    def test_norm_type_sanitizes_unknown_values(self):
        self.assertEqual(clip_finder.norm_type({"moment_type": "Hot Take"}), "hot_take")
        self.assertEqual(clip_finder.norm_type({"moment_type": "not-real"}), "other")

    def test_score_falls_back_to_confidence_for_old_cache(self):
        self.assertEqual(clip_finder.score_of({"confidence": 0.8}), 8.0)

    def test_merge_joins_nearby_windows_and_keeps_best_score_metadata(self):
        hits = [
            {"start": 0, "end": 30, "confidence": 0.75, "score": 6,
             "moment_type": "funny", "hook_line": "first", "caption_idea": "first hook", "reason": "a"},
            {"start": 20, "end": 50, "confidence": 0.9, "score": 9,
             "moment_type": "clutch", "hook_line": "second", "caption_idea": "second hook", "reason": "b"},
        ]
        spans = clip_finder.merge(hits, gap=20, pad_before=2, pad_after=3, total=60, max_len=90)
        self.assertEqual(len(spans), 1)
        self.assertEqual((spans[0]["start"], spans[0]["end"]), (0.0, 53.0))
        self.assertEqual(spans[0]["moment_type"], "clutch")
        self.assertEqual(spans[0]["caption_idea"], "second hook")
        self.assertEqual(spans[0]["reasons"], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
