import unittest

import visual_qa


class VisualQaTests(unittest.TestCase):
    def test_reports_dark_and_low_sharpness_frames(self):
        samples = [
            {"timestamp": 0.0, "mean_luma": 2.0, "dark_fraction": 0.99,
             "sharpness": 3.0, "diff_from_previous": None},
            {"timestamp": 0.5, "mean_luma": 100.0, "dark_fraction": 0.01,
             "sharpness": 8.0, "diff_from_previous": 20.0},
            {"timestamp": 1.0, "mean_luma": 120.0, "dark_fraction": 0.0,
             "sharpness": 80.0, "diff_from_previous": 20.0},
        ]
        report = visual_qa.summarize_samples(samples, blur_threshold=35)
        self.assertEqual(report["dark_frame_count"], 1)
        self.assertEqual(report["low_sharpness_frame_count"], 2)
        self.assertEqual(len(report["warnings"]), 2)

    def test_hard_fails_when_half_of_samples_are_dark(self):
        samples = [
            {"mean_luma": 2.0, "dark_fraction": 0.99},
            {"mean_luma": 4.0, "dark_fraction": 0.95},
            {"mean_luma": 90.0, "dark_fraction": 0.01},
        ]
        failures = visual_qa.hard_failures_for_samples(samples, expected_samples=3)
        self.assertEqual(len(failures), 1)
        self.assertIn("half", failures[0])

    def test_hard_fails_when_at_least_ten_percent_of_samples_are_missing(self):
        samples = [{"mean_luma": 90.0, "dark_fraction": 0.0} for _ in range(8)]
        failures = visual_qa.hard_failures_for_samples(samples, expected_samples=10)
        self.assertEqual(len(failures), 1)
        self.assertIn("decoded", failures[0])

    def test_does_not_hard_fail_for_a_few_dark_frames(self):
        samples = [
            {"mean_luma": 2.0, "dark_fraction": 0.99},
            {"mean_luma": 90.0, "dark_fraction": 0.0},
            {"mean_luma": 90.0, "dark_fraction": 0.0},
            {"mean_luma": 90.0, "dark_fraction": 0.0},
        ]
        self.assertEqual(visual_qa.hard_failures_for_samples(samples, 4), [])

    def test_flags_text_near_platform_ui_safe_area(self):
        report = visual_qa.assess_overlay_boxes([(900, 1700, 150, 50)], [], 1080, 1920)
        self.assertEqual(report['unsafe_text_box_indices'], [0])

    def test_flags_small_text(self):
        report = visual_qa.assess_overlay_boxes([(100, 100, 200, 10)], [], 1080, 1920)
        self.assertEqual(report['possibly_small_text_box_indices'], [0])

    def test_flags_text_face_intersection(self):
        report = visual_qa.assess_overlay_boxes([(100, 100, 200, 100)], [(150, 120, 200, 200)], 1080, 1920)
        self.assertEqual(len(report['face_overlap_candidates']), 1)

    def test_semantic_review_is_explicitly_human_required(self):
        report = visual_qa.semantic_review_template()
        self.assertEqual(report['status'], 'human_review_required')
        self.assertIsNone(report['scores']['hook_clarity_1_to_5'])
    def test_reports_near_static_segments(self):
        samples = [
            {"timestamp": 0.0, "mean_luma": 90, "dark_fraction": 0,
             "sharpness": 80, "diff_from_previous": None},
            {"timestamp": 0.5, "mean_luma": 90, "dark_fraction": 0,
             "sharpness": 80, "diff_from_previous": 0.2},
            {"timestamp": 1.0, "mean_luma": 90, "dark_fraction": 0,
             "sharpness": 80, "diff_from_previous": 0.3},
            {"timestamp": 1.5, "mean_luma": 90, "dark_fraction": 0,
             "sharpness": 80, "diff_from_previous": 0.2},
            {"timestamp": 2.0, "mean_luma": 90, "dark_fraction": 0,
             "sharpness": 80, "diff_from_previous": 30.0},
        ]
        report = visual_qa.summarize_samples(samples, freeze_min_seconds=1.0)
        self.assertEqual(len(report["near_static_segments"]), 1)
        self.assertGreaterEqual(report["near_static_segments"][0]["duration"], 1.0)


if __name__ == "__main__":
    unittest.main()
