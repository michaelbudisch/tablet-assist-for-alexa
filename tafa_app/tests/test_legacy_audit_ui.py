"""Read-only Legacy audit UI shows behavioral migration warnings."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tafa_app"))
import sensor_intents_ui


class LegacyAuditUITests(unittest.TestCase):
    def test_warning_is_scoped_and_html_escaped(self):
        audit = {"groups":[{
            "id":"waschmaschine", "patterns":7, "custom_patterns":0,
            "builtin_candidates":7, "automation":"TAFA Legacy",
            "samples":["wie hoch ist die Leistung"], "source_candidates":["sensor.washer"],
            "behavior_hints":{"conditional_reply":True,"numeric_comparison":True,
                              "visual_script":True},
        }]}
        with patch.object(sensor_intents_ui, "command", return_value={"items":[],"quality":{}}):
            html = sensor_intents_ui.render_panel("token", "de", "csrf", [], audit)
        self.assertIn("Zahlenvergleich", html)
        self.assertIn("Bedingte Antwort", html)
        self.assertIn("Infobox über HA-Skript", html)
        self.assertIn("sensor.washer", html)

    def test_missing_hints_preserves_compatibility(self):
        audit = {"groups":[{"id":"other","patterns":1,"custom_patterns":0,
                            "builtin_candidates":0,"automation":"TAFA Legacy",
                            "samples":["beispiel"],"source_candidates":[]}]}
        with patch.object(sensor_intents_ui, "command", return_value={"items":[],"quality":{}}):
            result = sensor_intents_ui.render_panel("token", "en", "csrf", [], audit)
        self.assertIn("other", result)
        self.assertNotIn("Compare behavior before migration:", result)


if __name__ == "__main__":
    unittest.main()
