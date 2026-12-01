"""Unit tests for German TTS normalization without Home Assistant."""
import importlib.util
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / "custom_components/tablet_assist_for_alexa/speech_normalization.py"
SPEC = importlib.util.spec_from_file_location("speech_normalization", PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
normalize_speech = MODULE.normalize_speech


class SpeechNormalizationTests(unittest.TestCase):
    def test_times(self):
        for original, spoken in [
            ("morgen um 03:00 Uhr.", "morgen um drei Uhr."),
            ("morgen um 03:00.", "morgen um drei Uhr."),
            ("um 03:00 Uhr, bitte", "um drei Uhr, bitte"),
            ("um 16:45 Uhr.", "um sechzehn Uhr fünfundvierzig."),
            ("um 16:45 Uhr", "um sechzehn Uhr fünfundvierzig"),
            ("um 01:05 Uhr", "um ein Uhr fünf"),
            ("00:00", "null Uhr"),
            ("um 23:59", "um dreiundzwanzig Uhr neunundfünfzig"),
        ]:
            with self.subTest(original=original):
                self.assertEqual(normalize_speech(original), spoken)

    def test_quantities(self):
        self.assertEqual(normalize_speech("47,4 Cent, 800 Watt und -3 Grad"),
                         "siebenundvierzig Komma vier Cent, achthundert Watt und minus drei Grad")
        self.assertEqual(normalize_speech("690 Liter"), "sechshundertneunzig Liter")

    def test_technical(self):
        for value in ("192.168.1.1", "2026-12-01", "v1.3.7",
                      "https://example.org/03:00", "sensor.room_2", "007"):
            self.assertEqual(normalize_speech(value), value)

    def test_length(self):
        value = "03:00 Uhr " + "123456 " * 70
        result = normalize_speech(value)
        self.assertLessEqual(len(result), 500)
        self.assertTrue(result.startswith("drei Uhr"))
        self.assertTrue(result.endswith(" "))


if __name__ == "__main__":
    unittest.main()
