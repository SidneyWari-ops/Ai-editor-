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
            allow_nonvertical=False, allow_no_audio=False, scan_events=False,
            black_min=0.5, silence_min=1.0,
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


if __name__ == "__main__":
    unittest.main()
