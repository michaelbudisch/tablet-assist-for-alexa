"""Prevent shipping cached old dashboard/ambient JavaScript after HA upgrades."""
import json
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/"custom_components"/"tablet_assist_for_alexa"/"frontend"
BUNDLE=ROOT/"tafa_app"/"bundle"/"tablet_assist_for_alexa"/"frontend"
VERSION=json.loads((ROOT/"custom_components"/"tablet_assist_for_alexa"/"manifest.json").read_text())["version"]

class FrontendCacheVersionTests(unittest.TestCase):
    def test_public_js_imports_bust_cache_on_each_integration_release(self):
        panel=(SRC/"panel.js").read_text()
        dashboard=(SRC/"dashboard.js").read_text()
        self.assertIn('dashboard.js?v='+VERSION,panel)
        self.assertIn('ambient_night.js?v='+VERSION,dashboard)
        self.assertIn('response_overlay.js?v='+VERSION,dashboard)
        for filename in ("panel.js","dashboard.js","ambient_night.js"):
            self.assertEqual((SRC/filename).read_bytes(),(BUNDLE/filename).read_bytes())

if __name__=="__main__":
    unittest.main()
