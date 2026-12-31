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

    def test_approved_edit_stage_is_included_before_final_qa_in_dry_run(self):
        from types import SimpleNamespace

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "clip.mp4"
            plan = root / "approved.json"
            source.write_bytes(b"source")
            plan.write_text(json.dumps({"edit_recommendations": []}), encoding="utf-8")
            args = SimpleNamespace(
                resume=False, size="1080x1920", layout="follow", split=0.4,
                hook_text=None, hook_duration=3.0, captions_dir=None, transcribe=False,
                transcription_model="base", transcription_language="en",
                transcription_device="cpu", transcription_compute_type="int8",
                effects_dir=None, smart_edit_analysis=False, smart_edit_sample_fps=1.5,
                scan_events=False, scan_audio_levels=False, allow_no_audio=False, visual_samples=4,
                visual_scan_fps=1.0, editorial_intelligence=False,
                editorial_model="gemini-2.5-flash", approved_edit_plan=plan,
            )
            result = pipeline.process_clip(source, root / "out", None, args, dry_run=True)

            stages = [step["stage"] for step in result["steps"]]
            self.assertIn("approved_edits", stages)
            approved_index = stages.index("approved_edits")
            self.assertLess(approved_index, stages.index("qa"))
            self.assertEqual(result["steps"][stages.index("qa")]["input"],
                             str(root / "out" / "clip_approved.mp4"))

    def test_approved_edit_tool_is_required_when_enabled(self):
        original_root = pipeline.ROOT
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                for name in ("auto_reframe.py", "hook_title.py", "premium_captions.py",
                             "meme_fx.py", "media_qa.py", "editorial_qa.py",
                             "visual_qa.py", "editorial_intelligence.py"):
                    (root / name).write_text("# fixture", encoding="utf-8")
                pipeline.ROOT = root
                with self.assertRaisesRegex(pipeline.PipelineError, "apply_approved_edits.py"):
                    pipeline.require_tools(check_ffmpeg=False, approved_edits=True)
                (root / "apply_approved_edits.py").write_text("# fixture", encoding="utf-8")
                pipeline.require_tools(check_ffmpeg=False, approved_edits=True)
        finally:
            pipeline.ROOT = original_root

    def test_transcribe_tool_is_required_when_enabled(self):
        pipeline.require_tools(check_ffmpeg=False, transcribe=True)

    def test_transcribe_requires_captions_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "clip.mp4"
            source.write_bytes(b"fake")
            with patch("sys.argv", ["pipeline.py", str(source), "--transcribe"]):
                with self.assertRaises(SystemExit):
                    pipeline.main()



    def test_collect_input_clips_sorts_supported_files_and_ignores_other_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "clip_b.MOV").write_bytes(b"b")
            (root / "clip_a.mp4").write_bytes(b"a")
            (root / "notes.txt").write_text("not a video", encoding="utf-8")
            clips = pipeline.collect_input_clips(root)
        self.assertEqual([clip.name for clip in clips], ["clip_a.mp4", "clip_b.MOV"])

    def test_batch_continues_after_one_clip_fails_and_records_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_dir = root / "clips"
            source_dir.mkdir()
            (source_dir / "clip_01.mp4").write_bytes(b"one")
            (source_dir / "clip_02.mp4").write_bytes(b"two")
            out = root / "out"

            def fake_process(clip, output_dir, report, args, dry_run):
                if clip.name == "clip_01.mp4":
                    raise pipeline.PipelineError("synthetic clip failure")
                return {"source": str(clip), "final": str(output_dir / "final.mp4"), "steps": []}

            with patch.object(pipeline, "require_tools"):
                with patch.object(pipeline, "process_clip", side_effect=fake_process) as process:
                    with patch("sys.argv", ["pipeline.py", str(source_dir), "--out", str(out)]):
                        exit_code = pipeline.main()

            self.assertEqual(exit_code, 1)
            self.assertEqual(process.call_count, 2)
            manifest = json.loads((out / "pipeline_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["results"]), 1)
            self.assertEqual(len(manifest["failures"]), 1)
            self.assertIn("synthetic clip failure", manifest["failures"][0]["error"])

    def test_editorial_intelligence_is_only_required_when_enabled(self):
        original_root = pipeline.ROOT
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                required = ("auto_reframe.py", "hook_title.py", "premium_captions.py",
                            "meme_fx.py", "media_qa.py", "editorial_qa.py", "visual_qa.py")
                for name in required:
                    (root / name).write_text("# fixture", encoding="utf-8")
                pipeline.ROOT = root
                pipeline.require_tools(check_ffmpeg=False)
                with self.assertRaisesRegex(pipeline.PipelineError, "editorial_intelligence.py"):
                    pipeline.require_tools(check_ffmpeg=False, editorial_intelligence=True)
                (root / "editorial_intelligence.py").write_text("# fixture", encoding="utf-8")
                pipeline.require_tools(check_ffmpeg=False, editorial_intelligence=True)
        finally:
            pipeline.ROOT = original_root


    def test_transcript_is_usable_rejects_empty_and_malformed_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "words.json"
            path.write_text("[]", encoding="utf-8")
            self.assertFalse(pipeline.transcript_is_usable(path))
            path.write_text("{bad json", encoding="utf-8")
            self.assertFalse(pipeline.transcript_is_usable(path))
            path.write_text(json.dumps([{"w": "hello", "s": 1.0, "e": 1.2}]), encoding="utf-8")
            self.assertTrue(pipeline.transcript_is_usable(path))


    def test_transcription_dry_run_does_not_delete_invalid_existing_json(self):
        from types import SimpleNamespace

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "clip.mp4"
            source.write_bytes(b"synthetic")
            captions = root / "captions"
            captions.mkdir()
            words = captions / "clip.json"
            words.write_text("{invalid", encoding="utf-8")
            args = SimpleNamespace(
                resume=False, size="1080x1920", layout="follow", split=0.4,
                hook_text=None, hook_duration=3.0, captions_dir=captions, transcribe=True,
                transcription_model="base", transcription_language="en",
                transcription_device="cpu", transcription_compute_type="int8",
                effects_dir=None, smart_edit_analysis=False, smart_edit_sample_fps=1.5,
                scan_events=False, scan_audio_levels=False, allow_no_audio=False,
                visual_samples=2, visual_scan_fps=1.0,
                editorial_intelligence=False, editorial_model="gemini-2.5-flash",
                approved_edit_plan=None,
            )
            pipeline.process_clip(source, root / "out", None, args, dry_run=True)
            self.assertEqual(words.read_text(encoding="utf-8"), "{invalid")


    def test_load_clip_config_reads_per_clip_hook_options(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config_path = root / "clip_01.json"
            config_path.write_text(json.dumps({
                "hook_text": "THAT REACTION WAS INSANE",
                "hook_duration": 2.4,
                "hook_style": "outline",
                "hook_accent": "INSANE"
            }), encoding="utf-8")
            config, actual_path = pipeline.load_clip_config(root, "clip_01")
        self.assertEqual(config["hook_text"], "THAT REACTION WAS INSANE")
        self.assertEqual(config["hook_duration"], 2.4)
        self.assertEqual(config["hook_style"], "outline")
        self.assertEqual(config["hook_accent"], "INSANE")
        self.assertEqual(actual_path, config_path)

    def test_load_clip_config_rejects_unknown_settings_and_bad_duration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "clip.json"
            path.write_text(json.dumps({"hook_text": "HELLO", "hook_colour": "red"}), encoding="utf-8")
            with self.assertRaisesRegex(pipeline.PipelineError, "Unknown setting"):
                pipeline.load_clip_config(root, "clip")
            path.write_text(json.dumps({"hook_duration": 99}), encoding="utf-8")
            with self.assertRaisesRegex(pipeline.PipelineError, "hook_duration"):
                pipeline.load_clip_config(root, "clip")

    def test_per_clip_hook_config_overrides_global_hook_in_dry_run(self):
        from types import SimpleNamespace

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "clip_01.mp4"
            source.write_bytes(b"synthetic")
            configs = root / "clips"
            configs.mkdir()
            (configs / "clip_01.json").write_text(json.dumps({
                "hook_text": "THIS REACTION CHAIN IS CRAZY",
                "hook_duration": 2.5,
                "hook_style": "outline",
                "hook_accent": "CRAZY"
            }), encoding="utf-8")
            args = SimpleNamespace(
                resume=False, size="1080x1920", layout="follow", split=0.4,
                hook_text="DEFAULT SHARED HOOK", hook_duration=3.0, clip_config_dir=configs,
                captions_dir=None, transcribe=False, transcription_language="en",
                effects_dir=None, approved_edit_plan=None, smart_edit_analysis=False,
                smart_edit_sample_fps=1.5, scan_events=False, scan_audio_levels=False,
                allow_no_audio=False, visual_samples=2, visual_scan_fps=1.0,
                editorial_intelligence=False, editorial_model="gemini-2.5-flash",
            )
            with patch.object(pipeline, "run_stage", return_value=False) as stage:
                pipeline.process_clip(source, root / "out", None, args, dry_run=True)
            hook_calls = [call.args for call in stage.call_args_list if call.args[0] == "hook_title"]
        self.assertEqual(len(hook_calls), 1)
        command = hook_calls[0][1]
        self.assertIn("THIS REACTION CHAIN IS CRAZY", command)
        self.assertIn("2.5", command)
        self.assertIn("outline", command)
        self.assertIn("CRAZY", command)
        self.assertIn(str(configs / "clip_01.json"), hook_calls[0][3])

if __name__ == "__main__":
    unittest.main()
