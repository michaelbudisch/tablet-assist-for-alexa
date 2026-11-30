"""The TAFA Admin diagnostics panel safely escapes backend metadata."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import voice_diagnostics_ui as ui


class DiagnosticsPanelTests(unittest.TestCase):
    def test_unavailable_backend_is_visible_but_not_fatal(self):
        with patch.object(ui, "snapshot", side_effect=RuntimeError("offline")):
            html = ui.render_panel("token", "de")
        self.assertIn("Sprachdiagnose momentan nicht erreichbar", html)

    def test_empty_state_distinguishes_ttl_expiry_from_no_events(self):
        expired = {"items": [], "statistics": {"observed_total": 3,
                   "uptime_seconds": 1200, "last_event_seconds_ago": 920}}
        with patch.object(ui, "snapshot", return_value=expired):
            page = ui.render_panel("token", "de")
        self.assertIn("letzten 15 Minuten", page)
        self.assertIn("insgesamt 3", page)
        self.assertIn("Aktualisieren", page)
        self.assertNotIn("Noch keine Sprachereignisse seit dem letzten Neustart", page)

    def test_known_wake_reason_is_safe_and_noncorrelated(self):
        data = {"items": [{"kind": "wakeword", "status": "miss",
                "reason": "other_device_won", "device_id": "id",
                "duration_ms": 0, "correlated": False, "steps": []}],
                "statistics": {"observed_total": 1, "uptime_seconds": 10}}
        with patch.object(ui, "snapshot", return_value=data):
            html = ui.render_panel("token", "de")
        self.assertIn("Anderes Tablet hat Vorrang", html)
        self.assertIn("nicht korreliert", html)

    def test_stage_rows_are_escaped(self):
        data = {"items": [{"kind": "conversation", "status": "ok",
                "device_id": "<script>wrong</script>", "route": "sensor",
                "duration_ms": 27, "steps": [{"stage": "local_data",
                "status": "ok", "duration_ms": 12}]}]}
        with patch.object(ui, "snapshot", return_value=data):
            html = ui.render_panel("token", "de")
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertIn("TAFA-Intent / Hausdaten", html)


if __name__ == "__main__":
    unittest.main()
