import unittest

from apply_approved_edits import approved_removals, build_concat_filter, keep_expression, kept_intervals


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

    def test_computes_kept_intervals_complement(self):
        self.assertEqual(kept_intervals([], 6.0), [(0.0, 6.0)])
        self.assertEqual(kept_intervals([(3.0, 3.5)], 6.0), [(0.0, 3.0), (3.5, 6.0)])
        self.assertEqual(kept_intervals([(0.0, 1.0), (5.0, 6.0)], 6.0), [(1.0, 5.0)])

    def test_builds_trim_concat_filtergraph(self):
        single, single_maps = build_concat_filter([(1.0, 5.0)], has_audio=True)
        self.assertIn("trim=start=1.000000:end=5.000000", single)
        self.assertIn("atrim=start=1.000000:end=5.000000", single)
        self.assertNotIn("concat=", single)
        self.assertNotIn("aselect", single)
        self.assertEqual(single_maps, ["-map", "[v]", "-map", "[a]"])

        multi, multi_maps = build_concat_filter([(0.0, 3.0), (3.5, 6.0)], has_audio=True)
        self.assertIn("[0:v:0]split=2[vs0][vs1]", multi)
        self.assertIn("[0:a:0]asplit=2[as0][as1]", multi)
        self.assertIn("[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]", multi)
        self.assertNotIn("aselect", multi)
        self.assertEqual(multi_maps, ["-map", "[v]", "-map", "[a]"])

        vonly, vonly_maps = build_concat_filter([(0.0, 3.0), (3.5, 6.0)], has_audio=False)
        self.assertIn("[0:v:0]split=2[vs0][vs1]", vonly)
        self.assertNotIn("asplit", vonly)
        self.assertIn("[v0][v1]concat=n=2:v=1:a=0[v]", vonly)
        self.assertEqual(vonly_maps, ["-map", "[v]"])


if __name__ == "__main__":
    unittest.main()
