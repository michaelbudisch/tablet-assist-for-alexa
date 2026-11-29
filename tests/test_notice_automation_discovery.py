"""TAFA notice detection depends on actual HA action references, not names."""
import ast
import re
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/"custom_components"/"tablet_assist_for_alexa"
SRC=BASE/"notice_discovery.py"
tree=ast.parse(SRC.read_text())
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="_event_actions"]
scope={"EVENT_KEY":re.compile(r"^[a-z][a-z0-9_]{0,47}$")}
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(SRC),"exec"),scope)
events=scope["_event_actions"]


class NoticeDiscovery(unittest.TestCase):
    def test_custom_notice_scripts_are_discovered_from_actions(self):
        actions=[{"choose":[
            {"conditions":[{"condition":"trigger","id":"finish"}],"sequence":[
                {"action":"script.turn_on",
                 "target":{"entity_id":"script.tafa_automatischer_hinweis"},
                 "data":{"variables":{"ereignis":"coffee_ready","nachricht":"ok"}}}]},
            {"conditions":[{"condition":"trigger","id":"rain"}],"sequence":[
                {"action":"tablet_assist_for_alexa.announce",
                 "data":{"event":"rain_alarm","text":"...","rooms":[]}}]},
        ]}]
        self.assertEqual(sorted(events(actions)),["coffee_ready","rain_alarm"])

    def test_arbitrary_scripts_and_dynamic_templates_not_registered(self):
        actions=[{"action":"script.turn_on",
                  "target":{"entity_id":"script.somebody_elses_script"},
                  "data":{"variables":{"ereignis":"nope"}}},
                 {"action":"tablet_assist_for_alexa.announce",
                  "data":{"event":"{{ trigger.event.data.event }}"}}]
        self.assertEqual(list(events(actions)),[])

    def test_public_bundle_mirrors(self):
        for name in ("notice_discovery.py","automatic_notice_targets.py",
                     "tafa_modules.py","tafa_notice_ws.py","local_data.py","services.yaml"):
            self.assertEqual((BASE/name).read_bytes(),
                (ROOT/"tafa_app"/"bundle"/"tablet_assist_for_alexa"/name).read_bytes())


if __name__=="__main__":
    unittest.main()
