import unittest
import numpy as np

from smart_edit_assist import detect_beats, decode_audio_envelope, detect_face_punchins


class SmartEditAssistTests(unittest.TestCase):
    def test_silent_or_flat_envelope_has_no_beat_grid(self):
        result = detect_beats(np.zeros(500, dtype=np.float32))
        self.assertIsNone(result["bpm"])
        self.assertEqual(result["beats_seconds"], [])

    def test_periodic_envelope_produces_beat_estimate(self):
        hop = 0.02
        times = np.arange(1500) * hop
        # Strong periodic attacks at 120 BPM with a little variation.
        envelope = (0.05 + np.maximum(0, np.sin(2 * np.pi * times * 2)) ** 8).astype(np.float32)
        result = detect_beats(envelope, hop)
        self.assertIsNotNone(result["bpm"])
        self.assertGreaterEqual(result["bpm"], 60)
        self.assertLessEqual(result["bpm"], 200)
        self.assertGreater(len(result["beats_seconds"]), 10)

    def test_invalid_hop_is_rejected(self):
        with self.assertRaises(ValueError):
            detect_beats(np.ones(100), 0)

    def test_non_finite_envelope_is_rejected(self):
        values = np.ones(100)
        values[4] = np.nan
        with self.assertRaises(ValueError):
            detect_beats(values)

    def test_invalid_audio_decode_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            decode_audio_envelope(None, hop_seconds=0)

    def test_invalid_face_sampling_rate_is_rejected_even_without_opencv(self):
        with self.assertRaises(ValueError):
            detect_face_punchins(None, 10, 1920, 1080, sample_fps=0)

    def test_short_envelope_is_safe(self):
        result = detect_beats(np.ones(20, dtype=np.float32))
        self.assertIsNone(result["bpm"])


if __name__ == "__main__":
    unittest.main()
