"""TAFA infobox profile UI: strict input and non-executing preview."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from infobox_profiles_ui import parse_form,render_panel

class InfoboxProfilesUiTests(unittest.TestCase):
    def test_safe_preview_and_two_mode_mockup(self):
        data={"templates":[{"id":"standard","name_de":"Standard","name_en":"Standard",
                            "editable_fields":["title","duration_seconds","show_secondary"]}],
              "profiles":{"standard":{"title":"Hello","duration_seconds":35}}}
        with patch("infobox_profiles_ui.command",return_value=data):
            html=render_panel("token",lang="de",csrf="safe",
                              preview={"id":"standard","settings":{"title":"<Probe>","duration_seconds":20}})
        self.assertIn("Vorschau",html)
        self.assertIn("tafa-ib-dashboard",html)
        self.assertIn("tafa-ib-ambient",html)
        self.assertIn("&lt;Probe&gt;",html)
        self.assertNotIn("<Probe>",html)
        self.assertIn('name="action" value="infobox_save"',html)

    def test_input_validation_and_unchecked_checkbox(self):
        fields={"csrf":["x"],"lang":["de"],"tab":["features"],"action":["infobox_save"],
                "template_id":["standard"],"title":["A"],"duration_seconds":["12"],
                "show_secondary":["0"]}
        ident,payload=parse_form(fields)
        self.assertEqual(ident,"standard")
        self.assertFalse(payload["show_secondary"])
        self.assertEqual(payload["duration_seconds"],12)
        with self.assertRaises(ValueError):
            parse_form({**fields,"unsafe":["inject"]})
        with self.assertRaises(ValueError):
            parse_form({**fields,"duration_seconds":["999"]})
        with self.assertRaises(ValueError):
            parse_form({**fields,"show_secondary":["1","0"]})

if __name__=="__main__":
    unittest.main()
