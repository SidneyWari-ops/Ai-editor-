import unittest

from apply_approved_edits import approved_removals, keep_expression


class ApprovedEditPlanTests(unittest.TestCase):
    def test_ignores_unapproved_and_non_removal_suggestions(self):
        report = {"edit_recommendations": [
            {"start_seconds": 1, "end_seconds": 2, "operation": "remove"},
            {"start_seconds": 3, "end_seconds": 4, "operation": "remove", "approved": True},
            {"start_seconds": 5, "end_seconds": 6, "operation": "review", "approved": True},
        ]}
        self.assertEqual(approved_removals(report, 10), [(3.0, 4.0)])

    def test_merges_overlapping_and_adjacent_removals(self):
        report = {"edit_recommendations": [
            {"start_seconds": 2, "end_seconds": 4, "operation": "remove", "approved": True},
            {"start_seconds": 3.5, "end_seconds": 5, "operation": "remove", "approved": True},
            {"start_seconds": 5, "end_seconds": 6, "operation": "remove", "approved": True},
        ]}
        self.assertEqual(approved_removals(report, 10), [(2.0, 6.0)])

    def test_rejects_invalid_approved_interval(self):
        report = {"edit_recommendations": [
            {"start_seconds": -1, "end_seconds": 2, "operation": "remove", "approved": True}
        ]}
        with self.assertRaises(ValueError):
            approved_removals(report, 10)

    def test_rejects_non_finite_approved_interval(self):
        report = {"edit_recommendations": [
            {"start_seconds": float("nan"), "end_seconds": 2, "operation": "remove", "approved": True}
        ]}
        with self.assertRaises(ValueError):
            approved_removals(report, 10)

    def test_rejects_removing_entire_clip(self):
        report = {"edit_recommendations": [
            {"start_seconds": 0, "end_seconds": 10, "operation": "remove", "approved": True}
        ]}
        with self.assertRaises(ValueError):
            approved_removals(report, 10)

    def test_builds_ffmpeg_keep_expression(self):
        self.assertEqual(keep_expression([]), "1")
        self.assertEqual(keep_expression([(1, 2), (4, 5)]),
                         r"not(between(t\,1.000000\,2.000000)+between(t\,4.000000\,5.000000))")


if __name__ == "__main__":
    unittest.main()
