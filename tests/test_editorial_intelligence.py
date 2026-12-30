import json
import tempfile
import unittest
from pathlib import Path

import editorial_intelligence


class EditorialIntelligenceTests(unittest.TestCase):
    def test_loads_word_timed_caption_json_in_time_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "words.json"
            path.write_text(json.dumps([
                {"w": "world", "s": 1.0, "e": 1.2},
                {"w": "hello", "s": 0.1, "e": 0.4},
            ]), encoding="utf-8")
            transcript = editorial_intelligence.load_transcript(path)
        self.assertTrue(transcript.index("hello") < transcript.index("world"))
        self.assertIn("[0.10-0.40]", transcript)

    def test_rejects_unknown_transcript_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "words.json"
            path.write_text('{"words": []}', encoding="utf-8")
            with self.assertRaises(ValueError):
                editorial_intelligence.load_transcript(path)

    def test_drops_out_of_range_and_malformed_edit_recommendations(self):
        report = {
            "edit_recommendations": [
                {"start_seconds": 1, "end_seconds": 2, "action": "trim"},
                {"start_seconds": -1, "end_seconds": 2, "action": "bad"},
                {"start_seconds": 5, "end_seconds": 4, "action": "bad"},
                {"start_seconds": "oops", "end_seconds": 7},
            ]
        }
        result = editorial_intelligence.validate_report(report, 10)
        self.assertEqual(len(result["edit_recommendations"]), 1)
        self.assertEqual(result["validation"]["discarded_invalid_recommendations"], 3)
        self.assertTrue(result["validation"]["requires_human_approval"])

    def test_clamps_small_end_overrun_and_sorts_recommendations(self):
        report = {"edit_recommendations": [
            {"start_seconds": 7, "end_seconds": 10.05, "action": "hold"},
            {"start_seconds": 1, "end_seconds": 2, "action": "trim"},
        ]}
        result = editorial_intelligence.validate_report(report, 10)
        self.assertEqual(result["edit_recommendations"][0]["start_seconds"], 1)
        self.assertEqual(result["edit_recommendations"][1]["end_seconds"], 10)
        self.assertEqual(result["status"], "model_review_complete_human_approval_required")


if __name__ == "__main__":
    unittest.main()
