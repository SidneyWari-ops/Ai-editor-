import json
import tempfile
import unittest
from pathlib import Path

import editorial_qa


class EditorialQaTests(unittest.TestCase):
    def write_cues(self, rows):
        tmp = tempfile.TemporaryDirectory()
        path = Path(tmp.name) / "words.json"
        path.write_text(json.dumps(rows), encoding="utf-8")
        self.addCleanup(tmp.cleanup)
        return path

    def test_caption_cues_report_large_gaps_and_overlaps(self):
        path = self.write_cues([
            {"w": "HEY", "s": 0.0, "e": 0.4},
            {"w": "WAIT", "s": 0.2, "e": 0.7},
            {"w": "WHAT", "s": 2.5, "e": 2.8},
        ])
        report = editorial_qa.load_cues(path, duration=4.0, max_gap=1.0)
        self.assertEqual(report["cue_count"], 3)
        self.assertEqual(report["overlap_count"], 1)
        self.assertEqual(len(report["large_gaps"]), 1)
        self.assertTrue(report["warnings"])

    def test_caption_cues_reject_out_of_bounds_and_bad_intervals(self):
        path = self.write_cues([
            {"w": "BAD", "s": 1.0, "e": 0.5},
            {"w": "LATE", "s": 3.0, "e": 5.0},
        ])
        report = editorial_qa.load_cues(path, duration=4.0)
        self.assertEqual(len(report["errors"]), 2)

    def test_caption_schema_matches_premium_captions(self):
        path = self.write_cues([{"w": "GO", "s": 0.1, "e": 0.5}])
        report = editorial_qa.load_cues(path, duration=2.0)
        self.assertEqual(report["cue_count"], 1)
        self.assertFalse(report["errors"])

    def test_out_of_order_source_cues_are_an_error(self):
        path = self.write_cues([
            {"w": "SECOND", "s": 1.0, "e": 1.2},
            {"w": "FIRST", "s": 0.1, "e": 0.3},
        ])
        report = editorial_qa.load_cues(path, duration=2.0)
        self.assertEqual(report["out_of_order_count"], 1)
        self.assertTrue(any("chronological order" in e for e in report["errors"]))

    def test_fast_caption_pace_is_reported(self):
        path = self.write_cues([
            {"w": "ONE TWO THREE FOUR FIVE SIX", "s": 0.0, "e": 0.5},
        ])
        report = editorial_qa.load_cues(path, duration=1.0)
        self.assertGreater(report["reading_speed_words_per_second"], 5.5)
        self.assertTrue(any("words/sec" in w for w in report["warnings"]))


if __name__ == "__main__":
    unittest.main()
