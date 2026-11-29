"""Prevent invisible Ambient animation loops and listener leaks."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "custom_components/tablet_assist_for_alexa/frontend/ambient_night.js"
BUNDLE = ROOT / "tafa_app/bundle/tablet_assist_for_alexa/frontend/ambient_night.js"


class AmbientVisibilityTests(unittest.TestCase):
    def test_hidden_document_cannot_schedule_draw(self):
        source = SOURCE.read_text(encoding="utf-8")
        self.assertIn('||document.hidden)return;', source)
        self.assertIn('if(document.hidden){', source)
        self.assertIn('s.raf=null;', source)
        self.assertIn('s.onVisibilityChange();', source)
        self.assertIn('document.addEventListener("visibilitychange",s.onVisibilityChange)', source)
        self.assertIn('document.removeEventListener("visibilitychange",s.onVisibilityChange)', source)
        self.assertIn('host.dataset.ambientFps=', source)
        self.assertIn('host.dataset.ambientDrawMs=', source)
        self.assertEqual(source, BUNDLE.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
