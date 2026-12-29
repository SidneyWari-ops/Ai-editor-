import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pipeline


class PipelineTests(unittest.TestCase):
    def test_run_step_dry_run_does_not_execute(self):
        with patch.object(pipeline.subprocess, "run") as run:
            pipeline.run_step("example", ["python", "tool.py", "--help"], dry_run=True)
        run.assert_not_called()

    def test_discovery_uses_expected_report_path_in_dry_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "stream.mp4"
            source.write_bytes(b"fake")
            clips, report = pipeline.discover_clips(source, Path(tmp) / "out", ["--top", "2"], True)
        self.assertEqual(clips, [])
        self.assertEqual(report.name, "report.json")
        self.assertEqual(report.parent.name, "stream")

    def test_dry_run_does_not_require_ffmpeg_or_ffprobe(self):
        with patch.object(pipeline.shutil, "which", return_value=None):
            pipeline.require_tools(check_ffmpeg=False)

    def test_normal_run_requires_ffmpeg_and_ffprobe(self):
        with patch.object(pipeline.shutil, "which", return_value=None):
            with self.assertRaises(pipeline.PipelineError):
                pipeline.require_tools(check_ffmpeg=True)

    def test_pipeline_rejects_missing_input(self):
        with patch("sys.argv", ["pipeline.py", "missing.mp4"]):
            with self.assertRaises(SystemExit):
                pipeline.main()


if __name__ == "__main__":
    unittest.main()
