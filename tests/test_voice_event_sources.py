"""Guard actual TAFA wake and confirmed light event instrumentation."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HA = ROOT / "custom_components" / "tablet_assist_for_alexa"
BUNDLE = ROOT / "tafa_app" / "bundle" / "tablet_assist_for_alexa"


class VoiceEventSourceTests(unittest.TestCase):
    def test_device_bridge_records_native_and_legacy_wake_without_text(self):
        src = (HA / "relay/relay_wake_devices.py").read_text()
        self.assertIn('diagnostics.record("wakeword"', src)
        self.assertIn('reason="other_device_won"', src)
        self.assertIn('reason="wrong_phrase"', src)
        self.assertIn('origin="native"', src)
        self.assertIn('origin="legacy"', src)
        self.assertNotIn('diagnostics.record("wakeword", backend=detected', src)

    def test_state_change_not_speech_text_is_confirmation(self):
        src = (HA / "switch_intent_bridge.py").read_text()
        self.assertIn('diagnostics.record("action", backend="native_assist"', src)
        self.assertIn('reason="state_confirmed"', src)
        self.assertIn("if not confirmed_transition(entity_id, previous, desired):", src)
        self.assertLess(src.index("if not confirmed_transition("), src.index("notify(route, entity_id, previous, desired, context, new_state)"))
        self.assertNotIn('diagnostics.record("action", backend=user_input.text', src)

    def test_sanitized_diagnostic_schema_is_included_in_app_bundle(self):
        for file in ("voice_diagnostics.py", "voice_diagnostics_ws.py",
                     "relay/relay_wake_devices.py", "switch_intent_bridge.py",
                     "frontend/dashboard.js", "frontend/panel.js"):
            self.assertEqual((HA / file).read_bytes(), (BUNDLE / file).read_bytes())
        core = (HA / "voice_diagnostics.py").read_text()
        self.assertIn('_REASONS = frozenset', core)
        self.assertIn("observed_total", core)
        self.assertIn("last_event_seconds_ago", core)


if __name__ == "__main__":
    unittest.main()
