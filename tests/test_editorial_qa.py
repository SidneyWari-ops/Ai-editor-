import json
import tempfile
import unittest
from pathlib import Path

import editorial_qa


class EditorialQaTests(unittest.TestCase):
    def test_caption_cues_report_large_gaps_and_overlaps(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "words.json"
            path.write_text(json.dumps([
                {"w": "HEY", "s": 0.0, "e": 0.4},
                {"w": "WAIT", "s": 0.2, "e": 0.7},
                {"w": "WHAT", "s": 2.5, "e": 2.8},
            ]), encoding="utf-8")
            report = editorial_qa.load_cues(path, duration=4.0, max_gap=1.0)
        self.assertEqual(report["cue_count"], 3)
        self.assertEqual(report["overlap_count"], 1)
        self.assertEqual(len(report["large_gaps"]), 1)
        self.assertTrue(report["warnings"])

    def test_caption_cues_reject_out_of_bounds_and_bad_intervals(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "words.json"
            path.write_text(json.dumps([
                {"w": "BAD", "s": 1.0, "e": 0.5},
                {"w": "LATE", "s": 3.0, "e": 5.0},
            ]), encoding="utf-8")
            report = editorial_qa.load_cues(path, duration=4.0)
        self.assertEqual(len(report["errors"]), 2)

    def test_caption_schema_matches_premium_captions(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "words.json"
            path.write_text(json.dumps([{"w": "GO", "s": 0.1, "e": 0.5}]), encoding="utf-8")
            report = editorial_qa.load_cues(path, duration=2.0)
        self.assertEqual(report["cue_count"], 1)
        self.assertFalse(report["errors"])


if __name__ == "__main__":
    unittest.main()
