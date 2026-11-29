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
        self.assertIn("Noch keine Diagnosedaten", html)

    def test_stage_rows_are_escaped(self):
        data = {"items": [{"kind": "conversation", "status": "ok",
                "device_id": "<script>wrong</script>", "route": "sensor",
                "duration_ms": 27, "steps": [{"stage": "local_data",
                "status": "ok", "duration_ms": 12}]}]}
        with patch.object(ui, "snapshot", return_value=data):
            html = ui.render_panel("token", "de")
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertIn("local_data", html)


if __name__ == "__main__":
    unittest.main()
