"""Daily multiroom greeting safety and per-device independence."""
import importlib.util
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "custom_components" / "tablet_assist_for_alexa" / "room_greeting_rules.py"
spec = importlib.util.spec_from_file_location("tafa_greeting_rules", SOURCE)
rules = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rules)


class GreetingRulesTests(unittest.TestCase):
    def test_strict_settings_and_no_cross_device_defaults(self):
        default = dict(rules.DEFAULTS)
        self.assertFalse(default["enabled"])
        self.assertEqual(default["max_per_day"], 1)
        self.assertEqual(rules.validate_settings(default), default)
        for changes in ({"enabled": 1}, {"start": "25:00"}, {"end": "06:00"},
                        {"max_per_day": 0}, {"max_per_day": 4}, {"camera_enabled": True},
                        {"personal_names": "true"}, {"start": "06:00", "end": "06:00"}):
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    rules.validate_settings({**default, **changes})

    def test_time_windows_and_daily_counter(self):
        self.assertTrue(rules.in_window("06:00", "10:00", "06:00"))
        self.assertFalse(rules.in_window("06:00", "10:00", "10:00"))
        self.assertTrue(rules.in_window("23:00", "06:00", "01:00"))
        self.assertFalse(rules.in_window("23:00", "06:00", "12:00"))
        first = {"date":"2026-11-30", "count":1}
        second = {"date":"2026-11-29", "count":1}
        self.assertFalse(rules.daily_due(first, "2026-11-30", 1))
        self.assertTrue(rules.daily_due(second, "2026-11-30", 1))
        self.assertTrue(rules.daily_due(first, "2026-11-30", 2))

    def test_no_face_identification_or_uncertain_category(self):
        names={"man":"Micha","woman":"Sarah","child":"Leander"}
        base={"person_count":1,"uncertain":False}
        self.assertEqual(rules.greeting_name(base, ["person","man"],names), "Micha")
        self.assertEqual(rules.greeting_name(base, ["person","woman"],names), "Sarah")
        self.assertEqual(rules.greeting_name(base, ["person","child"],names), "Leander")
        self.assertEqual(rules.greeting_name({**base,"uncertain":True}, ["person","man"],names),"")
        self.assertEqual(rules.greeting_name({**base,"person_count":2}, ["person","man"],names),"")
        self.assertEqual(rules.greeting_name(base, ["person","man","woman"],names),"")
        self.assertEqual(rules.greeting_name(base, ["dog"],names),"")
        self.assertIn("Micha",rules.greeting_text("Micha", False))
        self.assertIn("regnen",rules.greeting_text("", True))


if __name__ == "__main__":
    unittest.main()
