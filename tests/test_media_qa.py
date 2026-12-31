import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import media_qa


class MediaQaTests(unittest.TestCase):
    def args(self, **overrides):
        values = dict(
            min_width=1080, min_height=1920, min_duration=5, max_duration=180,
            allow_nonvertical=False, allow_no_audio=False, scan_events=False, scan_audio_levels=False,
            black_min=0.5, silence_min=1.0, max_true_peak=-1.0,
        )
        values.update(overrides)
        return SimpleNamespace(**values)

    def test_accepts_vertical_h264_with_audio(self):
        metadata = {
            "streams": [
                {"codec_type": "video", "codec_name": "h264", "width": 1080, "height": 1920,
                 "avg_frame_rate": "30/1"},
                {"codec_type": "audio", "codec_name": "aac", "sample_rate": "48000"},
            ],
            "format": {"duration": "24.5", "size": "12000000"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.mp4"
            path.write_bytes(b"fake")
            with patch.object(media_qa, "probe", return_value=metadata):
                report = media_qa.inspect(path, self.args())
        self.assertTrue(report["passed"])
        self.assertEqual(report["resolution"], [1080, 1920])

    def test_rejects_landscape_by_default(self):
        metadata = {
            "streams": [
                {"codec_type": "video", "codec_name": "h264", "width": 1920, "height": 1080,
                 "avg_frame_rate": "30/1"},
                {"codec_type": "audio", "codec_name": "aac"},
            ],
            "format": {"duration": "24.5", "size": "12000000"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.mp4"
            path.write_bytes(b"fake")
            with patch.object(media_qa, "probe", return_value=metadata):
                report = media_qa.inspect(path, self.args())
        self.assertFalse(report["passed"])
        self.assertTrue(any("aspect_ratio" in error for error in report["errors"]))

    def test_allows_missing_audio_when_explicitly_requested(self):
        metadata = {
            "streams": [
                {"codec_type": "video", "codec_name": "h264", "width": 1080, "height": 1920,
                 "avg_frame_rate": "30/1"},
            ],
            "format": {"duration": "24.5", "size": "12000000"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.mp4"
            path.write_bytes(b"fake")
            with patch.object(media_qa, "probe", return_value=metadata):
                report = media_qa.inspect(path, self.args(allow_no_audio=True))
        self.assertTrue(report["passed"])
        self.assertTrue(any("audio_stream" in warning for warning in report["warnings"]))


    def test_loudness_scan_parses_integrated_and_true_peak(self):
        result = SimpleNamespace(
            returncode=0,
            stderr='''[Parsed_loudnorm_0]\n{
                "input_i" : "-15.2",
                "input_tp" : "-0.8",
                "input_lra" : "4.1",
                "input_thresh" : "-25.0"
            }'''
        )
        with patch.object(media_qa.subprocess, "run", return_value=result):
            report = media_qa.scan_loudness(Path("sample.mp4"))
        self.assertEqual(report["integrated_lufs"], -15.2)
        self.assertEqual(report["true_peak_dbtp"], -0.8)
        self.assertEqual(report["loudness_range_lu"], 4.1)



    def test_true_peak_above_ceiling_is_warning_not_hard_failure(self):
        metadata = {
            "streams": [
                {"codec_type": "video", "codec_name": "h264", "width": 1080, "height": 1920,
                 "avg_frame_rate": "30/1"},
                {"codec_type": "audio", "codec_name": "aac"},
            ],
            "format": {"duration": "24.5", "size": "12000000"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.mp4"
            path.write_bytes(b"fake")
            with patch.object(media_qa, "probe", return_value=metadata):
                with patch.object(media_qa, "scan_loudness", return_value={
                    "integrated_lufs": -14.2, "true_peak_dbtp": -0.8,
                    "loudness_range_lu": 4.0, "measurement_threshold_lufs": -24.0
                }):
                    report = media_qa.inspect(path, self.args(scan_audio_levels=True, max_true_peak=-1.0))
        self.assertTrue(report["passed"])
        self.assertTrue(any("true_peak_headroom" in warning for warning in report["warnings"]))
        self.assertEqual(report["audio_levels"]["true_peak_dbtp"], -0.8)

    def test_audio_scan_handles_non_finite_measurements(self):
        result = SimpleNamespace(
            returncode=0,
            stderr='''[Parsed_loudnorm_0]
{
                "input_i" : "-inf",
                "input_tp" : "inf",
                "input_lra" : "inf",
                "input_thresh" : "-inf"
            }'''
        )
        with patch.object(media_qa.subprocess, "run", return_value=result):
            report = media_qa.scan_loudness(Path("sample.mp4"))
        self.assertIsNone(report["integrated_lufs"])
        self.assertIsNone(report["true_peak_dbtp"])
        self.assertIsNone(report["loudness_range_lu"])

if __name__ == "__main__":
    unittest.main()
