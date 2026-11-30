"""Read-only migration audit tests."""
import importlib.util
import unittest
from pathlib import Path
from types import SimpleNamespace

PATH=Path(__file__).resolve().parents[1]/"custom_components"/"tablet_assist_for_alexa"/"legacy_intent_audit.py"
spec=importlib.util.spec_from_file_location("tafa_legacy_audit_test",PATH)
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class LegacyAuditTests(unittest.TestCase):
    def test_audit_does_not_migrate_or_scan_unrelated_automations(self):
        data=[
            {"alias":"Unrelated", "triggers":[{"trigger":"conversation","id":"preis","command":["Strompreis"]}]},
            {"alias":"TAFA Legacy","id":"legacy-1","triggers":[
                {"trigger":"conversation","id":"preis","command":["Strompreis","Was kostet Strom"]},
                {"trigger":"conversation","id":"solar","command":["Solarleistung jetzt"]},
            ]},
        ]
        manager=SimpleNamespace(index={"strompreis":(object(),None)})
        result=mod.analyse_legacy(data,manager,lambda s:(s.casefold(),),
                                  lambda s:"preis" if "strom" in s else "solar")
        self.assertEqual(result["total"],2)
        self.assertEqual(result["automations"],1)
        self.assertEqual(result["groups"][0]["custom_patterns"],1)
        self.assertEqual(result["groups"][0]["builtin_candidates"],2)
        self.assertEqual(result["groups"][0]["status"],"partial")
        self.assertEqual(result["scope"],"read_only")
        self.assertEqual(result["deletions"],0)

    def test_trigger_branch_sensor_source_hints_are_scoped(self):
        actions=[{"choose":[
            {"conditions":[{"condition":"trigger","id":"solar"}],
             "sequence":[{"variables":{"reply":"{{ states('sensor.solar_power') }}"}}]},
            {"conditions":[{"condition":"trigger","id":"preis"}],
             "sequence":[{"variables":{"reply":"{{ states('sensor.current_tariff') }} / {{ states.sensor.next_tariff.state }}"}}]}
        ]}]
        self.assertEqual(mod.source_candidates({"actions":actions},"solar"),
                         ["sensor.solar_power"])
        self.assertEqual(mod.source_candidates({"actions":actions},"preis"),
                         ["sensor.current_tariff","sensor.next_tariff"])
        self.assertEqual(mod.source_candidates({"actions":actions},"unknown"),[])

    def test_behavior_hints_only_from_matching_trigger_and_no_action_text(self):
        automation = {"actions":[{"choose":[
            {"conditions":[{"condition":"trigger","id":"solar"}],
             "sequence":[{"variables":{"reply":"{% if p>99 %}secret{% endif %}"}}]},
            {"conditions":[{"condition":"trigger","id":"waschmaschine"}],
             "sequence":[
                 {"variables":{"reply":"{% set p=states('sensor.washer_power')|float(none) %}{% if p is none %}N/A{% elif p>2 %}Working{% else %}Idle{% endif %}"}},
                 {"set_conversation_response":"{{ reply }}"},
                 {"action":"script.turn_on","target":{"entity_id":"script.tafa_visual_antwort_anzeigen"}}]},
        ]}]}
        result = mod.branch_behavior_hints(automation, "waschmaschine")
        self.assertEqual(result, {"conditional_reply":True, "numeric_comparison":True,
                                  "visual_script":True})
        self.assertEqual(mod.branch_behavior_hints(automation, "solar")["visual_script"],False)
        self.assertEqual(mod.branch_behavior_hints(automation, "unknown"),
                         {"conditional_reply":False, "numeric_comparison":False,
                          "visual_script":False})
        self.assertNotIn("secret", str(result))
        group = mod.analyse_legacy(
            [{"alias":"TAFA Hausdaten","triggers":[{"trigger":"conversation",
              "id":"waschmaschine","command":["wie hoch ist die Leistung der Waschmaschine"]}],
              **automation}],
            SimpleNamespace(index={}), lambda s:(s.casefold(),), lambda _:None)
        self.assertTrue(group["groups"][0]["behavior_hints"]["numeric_comparison"])


    def test_unsupported_patterns_are_recorded(self):
        data=[{"alias":"TAFA Legacy","triggers":[
            {"trigger":"conversation","id":"x","command":["(unclosed","okay"]}]}]
        def expand(s):
            if "(" in s:raise ValueError("invalid")
            return (s,)
        result=mod.analyse_legacy(data,SimpleNamespace(index={}),expand,lambda s:None)
        self.assertEqual(result["groups"][0]["unsupported"],1)
        self.assertEqual(result["groups"][0]["status"],"pending")

if __name__=="__main__":
    unittest.main()
