"""Safe, persistent presentation metadata and shared payload contract."""
import importlib.util
import json
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/"custom_components"/"tablet_assist_for_alexa"/"infobox_profiles.py"
# Load the pure validator without Home Assistant or integration side effects.
pk=types.ModuleType("tafa_template_test_pkg")
pk.__path__=[str(PATH.parent)]
sys.modules[pk.__name__]=pk
cn=types.ModuleType(pk.__name__+".const")
cn.DOMAIN="tablet_assist_for_alexa"
sys.modules[cn.__name__]=cn
spec=importlib.util.spec_from_file_location(pk.__name__+".infobox_profiles",PATH)
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class ProfileValidationTests(unittest.TestCase):
    def test_catalog_is_identical_in_both_installed_artifacts(self):
        catalog=(ROOT/"infoboxes"/"template_catalog.json").read_bytes()
        self.assertEqual(catalog,(PATH.parent/"infobox_catalog.json").read_bytes())
        self.assertEqual(catalog,(ROOT/"tafa_app/bundle/tablet_assist_for_alexa/infobox_catalog.json").read_bytes())

    def test_validation_rejects_code_and_out_of_range_durations(self):
        with self.assertRaises(ValueError):
            mod.validate_profile("switch",{"title":"<script>"})
        with self.assertRaises(ValueError):
            mod.validate_profile("switch",{"duration_seconds":999})
        with self.assertRaises(ValueError):
            mod.validate_profile("switch",{"show_secondary":False})
        with self.assertRaises(ValueError):
            mod.validate_profile("standard",{"duration_seconds":True})
        with self.assertRaises(ValueError):
            mod.validate_profile("standard",{"color":"red"})

    def test_settings_are_only_presentation_and_do_not_mutate_event(self):
        original={"title":"Haustür","seconds":30,"template":"switch",
                  "entity_id":"light.study","requested_state":"on"}
        output=mod.apply_profile(original,"switch",
            {"switch":{"title":"Arbeitszimmer","duration_seconds":42}})
        self.assertEqual(output["seconds"],42)
        self.assertEqual(output["title"],"Arbeitszimmer")
        self.assertEqual(output["profile_title"],"Arbeitszimmer")
        self.assertEqual(output["entity_id"],"light.study")
        self.assertEqual(original["title"],"Haustür")
        self.assertNotIn("show_secondary",output)

    def test_profiles_live_edit_without_reload(self):
        class FakeStore:
            def __init__(self):
                self.data=None
            async def async_load(self):return {"items":{}}
            async def async_save(self,value):self.data=value
        async def case():
            instance=mod.InfoboxProfiles.__new__(mod.InfoboxProfiles)
            import asyncio
            instance.lock=asyncio.Lock()
            instance.store=FakeStore()
            instance.profiles={}
            await instance.load()
            await instance.edit("save","standard",{"title":"Test","show_secondary":False})
            self.assertEqual(instance.profiles["standard"]["show_secondary"],False)
            self.assertFalse(instance.decorate({"title":"Default"},"standard")["show_secondary"])
            await instance.edit("reset","standard")
            self.assertEqual(instance.profiles,{})
        import asyncio
        asyncio.run(case())


if __name__=="__main__":
    unittest.main()
