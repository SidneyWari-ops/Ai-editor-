import unittest
from types import SimpleNamespace

import transcribe


class TranscriptionTests(unittest.TestCase):
    def test_build_word_cues_matches_caption_schema(self):
        segments = [SimpleNamespace(words=[
            SimpleNamespace(word=" hello", start=0.12, end=0.48),
            SimpleNamespace(word=" world!", start=0.49, end=0.91),
        ])]
        cues = transcribe.build_word_cues(segments, "en")
        self.assertEqual(cues, [
            {"w": "hello", "s": 0.12, "e": 0.48, "lang": "en"},
            {"w": "world!", "s": 0.49, "e": 0.91, "lang": "en"},
        ])

    def test_build_word_cues_discards_invalid_words(self):
        segments = [SimpleNamespace(words=[
            SimpleNamespace(word="", start=0.0, end=0.2),
            SimpleNamespace(word="bad", start=0.5, end=0.4),
            SimpleNamespace(word="missing", start=None, end=0.9),
            SimpleNamespace(word="good", start=1.0, end=1.2),
        ])]
        cues = transcribe.build_word_cues(segments)
        self.assertEqual([cue["w"] for cue in cues], ["good"])

    def test_build_word_cues_sorts_by_timestamp(self):
        segments = [SimpleNamespace(words=[
            SimpleNamespace(word="later", start=2.0, end=2.2),
            SimpleNamespace(word="earlier", start=0.2, end=0.4),
        ])]
        cues = transcribe.build_word_cues(segments)
        self.assertEqual([cue["w"] for cue in cues], ["earlier", "later"])



    def test_transcribe_file_accepts_reusable_model_without_importing_backend(self):
        import json
        import tempfile
        from pathlib import Path

        class FakeModel:
            def __init__(self):
                self.calls = 0

            def transcribe(self, video, **kwargs):
                self.calls += 1
                segments = [SimpleNamespace(words=[
                    SimpleNamespace(word=" local", start=0.1, end=0.4),
                    SimpleNamespace(word=" caption", start=0.5, end=0.9),
                ])]
                return iter(segments), SimpleNamespace(language="en")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            video = root / "clip.mp4"
            video.write_bytes(b"synthetic")
            model = FakeModel()
            first = root / "first.json"
            second = root / "second.json"
            transcribe.transcribe_file(video, first, whisper_model=model)
            transcribe.transcribe_file(video, second, whisper_model=model)
            self.assertEqual(model.calls, 2)
            self.assertEqual(json.loads(first.read_text(encoding="utf-8"))[0]["w"], "local")
            self.assertEqual(json.loads(second.read_text(encoding="utf-8"))[1]["w"], "caption")

if __name__ == "__main__":
    unittest.main()
