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


if __name__ == "__main__":
    unittest.main()
