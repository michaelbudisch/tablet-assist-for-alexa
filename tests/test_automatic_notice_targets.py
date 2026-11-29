"""Alexa targets are discovered by HA registry metadata, never by name."""
import ast
import json
import re
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

ROOT=Path(__file__).resolve().parents[1]
INTEGRATION=ROOT/"custom_components"/"tablet_assist_for_alexa"
SOURCE=INTEGRATION/"automatic_notice_targets.py"
tree=ast.parse(SOURCE.read_text(encoding="utf-8"))
parts=[node for node in tree.body
       if isinstance(node, ast.Assign)
       and any(isinstance(t,ast.Name) and t.id in ("ENTITY", "EVENTS", "EVENT_KEY", "TIME") for t in node.targets)
       or isinstance(node,ast.FunctionDef) and node.name in
          ("discover_targets", "active_targets", "saved_selections", "legacy_selections")]
ns={"re":re,"json":json}
exec(compile(ast.Module(body=parts,type_ignores=[]),str(SOURCE),"exec"),ns)


class NoticeDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.entities=[
            NS(platform="alexa_devices",device_id="dev1",disabled_by=None,
               domain="notify",translation_key="announce",entity_id="notify.office"),
            NS(platform="alexa_devices",device_id="dev1",disabled_by=None,
               domain="switch",translation_key="do_not_disturb",entity_id="switch.office_dnd"),
            NS(platform="mobile_app",device_id="phone",disabled_by=None,
               domain="notify",translation_key="announce",entity_id="notify.phone"),
            NS(platform="alexa_devices",device_id="dev1",disabled_by=None,
               domain="notify",translation_key="speak",entity_id="notify.office_speak")
        ]
        self.devices={"dev1":NS(name="Office Echo",name_by_user=None,area_id="office",disabled_by=None)}
        self.areas={"office":NS(name="Office")}
        self.states={
            "notify.office":NS(state="unknown"),
            "notify.office_speak":NS(state="unknown"),
            "switch.office_dnd":NS(state="off"),
            "schedule.tafa_ruhe_office":NS(state="off"),
        }
        ns["er"]=NS(async_get=lambda hass:NS(entities={i:entity for i,entity in enumerate(self.entities)}))
        ns["dr"]=NS(async_get=lambda hass:NS(async_get=lambda ident:self.devices.get(ident)))
        ns["ar"]=NS(async_get=lambda hass:NS(async_get_area=lambda ident:self.areas.get(ident)))
        self.hass=NS(states=NS(get=lambda k:self.states.get(k)))

    def test_registry_based_discovery(self):
        targets=ns["discover_targets"](self.hass)
        self.assertEqual([a["entity_id"] for a in targets],["notify.office_speak"])
        self.assertEqual(targets[0]["name"],"Office Echo")
        self.assertEqual(targets[0]["area_name"],"Office")
        self.assertEqual(targets[0]["dnd_entity"],"switch.office_dnd")

    def test_new_alexa_is_automatically_discovered_but_not_selected(self):
        self.entities.append(NS(platform="alexa_devices",device_id="dev2",disabled_by=None,
            domain="notify",translation_key="announce",entity_id="notify.new_speaker"))
        self.devices["dev2"]=NS(name="New Alexa",name_by_user=None,area_id=None,disabled_by=None)
        self.states["notify.new_speaker"]=NS(state="unknown")
        names=[x["entity_id"] for x in ns["discover_targets"](self.hass)]
        self.assertEqual(names,["notify.new_speaker","notify.office_speak"])
        entry=NS(options={"automatic_notice_targets":{"abfall":["notify.office_speak"]}})
        self.assertEqual(ns["saved_selections"](entry)["abfall"],["notify.office_speak"])

    def test_announce_only_alexa_still_supported(self):
        self.entities=[row for row in self.entities if row.translation_key!="speak"]
        self.assertEqual([x["entity_id"] for x in ns["discover_targets"](self.hass)],["notify.office"])

    def test_dnd_and_quiet_block_selected_targets(self):
        self.assertEqual(ns["active_targets"](self.hass,["notify.office_speak","notify.office_speak"]),["notify.office_speak"])
        self.states["switch.office_dnd"]=NS(state="on")
        self.assertEqual(ns["active_targets"](self.hass,["notify.office_speak"]),[])
        self.states["switch.office_dnd"]=NS(state="off")
        self.states["schedule.tafa_ruhe_office"]=NS(state="on")
        self.assertEqual(ns["active_targets"](self.hass,["notify.office_speak"]),[])
        self.states["schedule.tafa_ruhe_office"]=NS(state="off")
        self.assertEqual(ns["active_targets"](self.hass,["notify.phone"]),[])

    def test_existing_room_selection_migrates_without_names(self):
        entry=NS(data={},options={"rooms":{"Office":{"notify":"notify.office_speak"}}})
        self.states["input_text.tafa_hinweis_abfall"]=NS(state=json.dumps(
            {"enabled":False,"rooms":["Office"],"start":"08:00","end":"21:00"}))
        selected=ns["legacy_selections"](self.hass,entry,ns["discover_targets"](self.hass),"abfall")
        self.assertEqual(selected,["notify.office_speak"])

    def test_contract_and_bundle_consistency(self):
        self.assertEqual(SOURCE.read_bytes(),
                         (ROOT/"tafa_app"/"bundle"/"tablet_assist_for_alexa"/"automatic_notice_targets.py").read_bytes())
        public=(INTEGRATION/"__init__.py").read_text()
        bundled=(ROOT/"tafa_app"/"bundle"/"tablet_assist_for_alexa"/"__init__.py").read_text()
        self.assertEqual(public,bundled)
        self.assertIn('vol.Optional("event"',public)
        self.assertIn("automatic_notice_targets_command",public)
        self.assertIn("active_targets(hass, selections[event])",public)


if __name__=="__main__":
    unittest.main()
