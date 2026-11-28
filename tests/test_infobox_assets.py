"""Keep private-dashboard-agnostic infobox modules available at the project root."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
BOX = ROOT/"infoboxes"

class InfoboxAssets(unittest.TestCase):
    def test_modules_and_registry(self):
        self.assertFalse((ROOT/"infoboxen").exists(), "Legacy German-named assets must be removed")
        required=("index.js","switch-status.js","heating-oil.js","standard.js","camera.js")
        for name in required:
            self.assertTrue((BOX/name).is_file(),name)
        registry=(BOX/"index.js").read_text()
        for name in required[1:]:
            self.assertIn("./"+name,registry)
        # Sources are injected by the private HA configuration, not shipped
        # with somebody's local network or household sensor identities.
        renderer=(BOX/"heating-oil.js").read_text()
        self.assertNotIn("sensor.heizol_shelly_",renderer)
        self.assertIn('data.sources',renderer)

if __name__=="__main__":
    unittest.main()
