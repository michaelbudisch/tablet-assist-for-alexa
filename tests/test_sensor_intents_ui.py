"""Pure Control Center form tests; no real HA/Supervisor connection needed."""
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("sensor_intents_ui", ROOT/"tafa_app"/"sensor_intents_ui.py")
ui = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ui)


class SensorIntentFormTests(unittest.TestCase):
    def test_save_form_converts_phrases_and_checkboxes(self):
        fields = {
            "csrf":["test"],"lang":["de"],"tab":["intents"],"action":["intent_save"],
            "intent_id":[""],"name":["Heizraum"],"entity_id":["sensor.test_thermometer"],
            "phrases":["Wie warm ist der Heizraum?\nZeige die Heizraumtemperatur"],
            "response":["Heizraum: {wert} {einheit}."],
            "enabled":["1"],"infobox":["1"],
        }
        action, identifier, payload = ui.parse_form(fields)
        self.assertEqual((action,identifier),("upsert",""))
        self.assertEqual(len(payload["phrases"]),2)
        self.assertTrue(payload["infobox"])
        self.assertTrue(payload["enabled"])

    def test_period_pairs_and_dynamic_phrase_editor(self):
        fields={
            "csrf":["t"],"lang":["de"],"tab":["intents"],
            "action":["intent_save"],"intent_id":[""],
            "name":["Wärmepumpe"],"entity_id":[""],"secondary_entity_id":[""],
            "phrases":["Wie viel Strom hat die Wärmepumpe {zeitraum} verbraucht?"],
            "response":["{zeitraum}: {wert} {einheit} und {wert2} {einheit2}"],
            "enabled":["1"],"infobox":["1"],
            "period_monat_entity_id":["sensor.heat_month"],
            "period_monat_secondary_entity_id":["sensor.heat_cost_month"],
            "period_heute_entity_id":["sensor.heat_day"],
            "period_heute_secondary_entity_id":["sensor.heat_cost_day"],
        }
        operation,_,row=ui.parse_form(fields)
        self.assertEqual(operation,"upsert")
        self.assertEqual(row["entity_id"],"")
        self.assertEqual(row["periods"]["monat"]["secondary_entity_id"],
                         "sensor.heat_cost_month")
        with patch.object(ui,"command",return_value={"items":[]}):
            page=ui.render_panel("token","de","csrf",
                  [{"id":"sensor.heat_month","name":"Wärmepumpe","unit":"kWh","online":True}])
        self.assertIn('name="period_monat_entity_id"',page)
        self.assertIn('name="period_monat_secondary_entity_id"',page)
        self.assertIn("{zeitraum}",page)

    def test_helper_rules_editor_and_status_inputs(self):
        fields = {
            "csrf":["test"],"lang":["de"],"tab":["intents"],
            "action":["intent_save"],"intent_id":[""],
            "name":["Wärmepumpenstörung"],"entity_id":["binary_sensor.pump_fault"],
            "secondary_entity_id":[""], "phrases":["Hat die Wärmepumpe eine Störung"],
            "response":["Status: {status}"],"enabled":["1"],"infobox":["1"],
            "rule_0_state":["on"],"rule_0_response":["Störung erkannt."],
            "rule_1_state":["off"],"rule_1_response":["Keine Störung vorhanden."],
            "unavailable_response":["Keine aktuellen Störungsdaten."],
            "stale_after_minutes":["30"],"stale_response":["Sensorwert veraltet."],
        }
        operation,_,row=ui.parse_form(fields)
        self.assertEqual(operation,"upsert")
        self.assertEqual(row["state_rules"][1]["state"],"off")
        self.assertEqual(row["stale_after_minutes"],30)
        self.assertEqual(row["unavailable_response"],"Keine aktuellen Störungsdaten.")
        with patch.object(ui,"command",return_value={"items":[]}):
            text=ui.render_panel("token","de","csrf",[
                {"id":"binary_sensor.pump_fault","name":"Pump fault","unit":"","online":True},
                {"id":"input_number.pump_goal","name":"Goal","unit":"°C","online":True},
            ])
        self.assertIn("binary_sensor.pump_fault",text)
        self.assertIn("input_number.pump_goal",text)
        self.assertIn("rule_0_state",text)
        self.assertIn("stale_after_minutes",text)
        self.assertIn("/config/helpers",text)
        with self.assertRaises(ValueError):
            ui.parse_form({**fields,"stale_after_minutes":["nan"]})

    def test_compact_intent_overview_keeps_existing_items_and_safe_editor(self):
        records = {"items": [
            {"id": "1" * 32, "name": "Temperatur <Keller>",
             "entity_id": "sensor.test_thermometer",
             "phrases": ["Wie warm ist der Keller?"],
             "response": "Temperatur: {wert} {einheit}.",
             "enabled": True, "infobox": True,
             "periods": {}, "state_rules": []},
            {"id": "2" * 32, "name": "Wärmepumpe",
             "entity_id": "sensor.pump_status",
             "phrases": ["Läuft die Wärmepumpe?"],
             "response": "{status}.",
             "enabled": False, "infobox": False,
             "periods": {}, "state_rules": [
                {"state": "Standby", "response": "Bereit."}]}
        ]}
        with patch.object(ui, "command", return_value=records):
            page = ui.render_panel("token", "de", "csrf",
                                   [{"id": "sensor.pump_status", "name": "WP", "unit": ""}])
        self.assertLess(page.index('id="intent-create"'),
                        page.index('id="intent-entry-grid"'))
        self.assertIn('id="intent-search"', page)
        self.assertIn('class="intent-entry-grid"', page)
        self.assertIn("Temperatur &lt;Keller&gt;", page)
        self.assertNotIn("<Keller>", page)
        self.assertIn('class="intent-step intent-step-voice"', page)
        self.assertIn('class="intent-step intent-step-sources"', page)
        self.assertIn('class="intent-step intent-step-answer"', page)
        self.assertIn('class="intent-advanced intent-logic-editor"', page)
        self.assertNotIn('class="intent-create" id="intent-create" open', page)
        self.assertIn("Wärmepumpe", page)
        self.assertIn("Standby", page)
        self.assertIn("intent_toggle", page)
        self.assertIn("intent_delete", page)
        self.assertEqual(page.count('name="intent_id"'), 7)

    def test_reject_extra_or_duplicate_form_fields(self):
        with self.assertRaises(ValueError):
            ui.parse_form({"csrf":["x"],"action":["intent_delete"],
                           "intent_id":["f"*32],"malicious":["extra"]})
        with self.assertRaises(ValueError):
            ui.parse_form({"csrf":["x"],"action":["intent_save","intent_delete"]})

    def test_render_escapes_sensor_and_intent_text(self):
        sample={"items":[{"id":"a"*32, "name":"Heizraum <unsafe>", "entity_id":"sensor.test",
                         "phrases":["Zeige mir den Wert <script>"],"response":"{wert}",
                         "enabled":True,"infobox":True}]}
        entities=[{"id":"sensor.test","name":"Sensor <script>","unit":"°C","state":"21","online":True}]
        with patch.object(ui,"command",return_value=sample):
            body=ui.render_panel("test-token","de","csrfvalue",entities)
        self.assertIn("Heizraum &lt;unsafe&gt;",body)
        self.assertNotIn("<unsafe>",body)
        self.assertIn("Sensor &lt;script&gt;",body)
        self.assertIn('name="phrases"',body)
        self.assertIn("intent_delete",body)

if __name__=="__main__":
    unittest.main()
