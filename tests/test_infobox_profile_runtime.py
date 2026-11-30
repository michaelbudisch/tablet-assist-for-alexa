"""Profile title, seconds and secondary source choices cross all HA UI mirrors."""
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FRONT=ROOT/"custom_components/tablet_assist_for_alexa/frontend"
BUNDLE=ROOT/"tafa_app/bundle/tablet_assist_for_alexa/frontend"
PORT=ROOT/"infoboxes"

class InfoboxRuntimeContract(unittest.TestCase):
    def test_ha_visual_clients_respect_profile_seconds(self):
        for name in ("response_overlay.js","ambient_night.js"):
            source=(FRONT/name).read_text()
            self.assertEqual(source,(BUNDLE/name).read_text())
            self.assertIn("Number(data.seconds)" if name=="ambient_night.js" else "Number(this._last?.seconds)",source)
            self.assertIn("incoming>=5&&incoming<=180",source)
        self.assertIn("data.show_secondary===false", (FRONT/"response_overlay.js").read_text())
    def test_modes_are_independent_and_secondary_display_can_be_disabled(self):
        for mode in ("ambient","dashboard"):
            self.assertIn("show_secondary===false",(PORT/mode/"standard.js").read_text())
            self.assertIn("profile_title",(PORT/mode/"switch-status.js").read_text())
            self.assertIn("profile_title",(PORT/mode/"heating-oil.js").read_text())
            self.assertIn("profile_title",(PORT/mode/"waste.js").read_text())

if __name__=="__main__":
    unittest.main()
