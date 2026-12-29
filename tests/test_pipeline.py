import json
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

    def test_stage_resume_requires_matching_fingerprint_and_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, output, manifest = root / "in.mp4", root / "out.mp4", root / "stage.json"
            source.write_bytes(b"source")
            output.write_bytes(b"rendered")
            command = ["python", "tool.py", str(source), "--out", str(output)]
            fingerprint = pipeline.stage_fingerprint(command, [source])
            state = {"stages": {"render": {"status": "completed", "fingerprint": fingerprint,
                                    "output_signature": pipeline.file_signature(output)}}}
            pipeline.atomic_json(manifest, state)
            with patch.object(pipeline.subprocess, "run") as run:
                reused = pipeline.run_stage("render", command, output, [source],
                                            state, manifest, resume=True)
            self.assertTrue(reused)
            run.assert_not_called()

    def test_stage_reruns_when_input_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, output, manifest = root / "in.mp4", root / "out.mp4", root / "stage.json"
            source.write_bytes(b"source")
            output.write_bytes(b"rendered")
            command = ["python", "tool.py", str(source), "--out", str(output)]
            state = {"stages": {"render": {"status": "completed", "fingerprint": "stale"}}}
            with patch.object(pipeline.subprocess, "run") as run:
                run.return_value.returncode = 1
                with self.assertRaises(pipeline.PipelineError):
                    pipeline.run_stage("render", command, output, [source],
                                       state, manifest, resume=True)
            self.assertEqual(state["stages"]["render"]["status"], "failed")

    def test_stage_reruns_if_output_was_modified_after_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, output, manifest = root / "in.mp4", root / "out.mp4", root / "stage.json"
            source.write_bytes(b"source")
            output.write_bytes(b"tampered")
            command = ["python", "tool.py", str(source), "--out", str(output)]
            fingerprint = pipeline.stage_fingerprint(command, [source])
            state = {"stages": {"render": {"status": "completed", "fingerprint": fingerprint,
                                            "output_signature": {"path": str(output.resolve()), "exists": True,
                                                                 "size": 8, "mtime_ns": 0}}}}
            with patch.object(pipeline.subprocess, "run") as run:
                def render_again(*args, **kwargs):
                    output.write_bytes(b"fresh")
                    return type("Result", (), {"returncode": 0})()
                run.side_effect = render_again
                reused = pipeline.run_stage("render", command, output, [source],
                                            state, manifest, resume=True)
            self.assertFalse(reused)

    def test_stage_reruns_if_output_missing_even_with_matching_fingerprint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, output, manifest = root / "in.mp4", root / "out.mp4", root / "stage.json"
            source.write_bytes(b"source")
            command = ["python", "tool.py", str(source), "--out", str(output)]
            fingerprint = pipeline.stage_fingerprint(command, [source])
            state = {"stages": {"render": {"status": "completed", "fingerprint": fingerprint}}}
            with patch.object(pipeline.subprocess, "run") as run:
                def create_output(*args, **kwargs):
                    output.write_bytes(b"rendered")
                    return type("Result", (), {"returncode": 0})()
                run.side_effect = create_output
                reused = pipeline.run_stage("render", command, output, [source],
                                            state, manifest, resume=True)
            self.assertFalse(reused)
            self.assertEqual(state["stages"]["render"]["status"], "completed")

    def test_transcribe_tool_is_required_when_enabled(self):
        pipeline.require_tools(check_ffmpeg=False, transcribe=True)

    def test_transcribe_requires_captions_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "clip.mp4"
            source.write_bytes(b"fake")
            with patch("sys.argv", ["pipeline.py", str(source), "--transcribe"]):
                with self.assertRaises(SystemExit):
                    pipeline.main()


if __name__ == "__main__":
    unittest.main()
