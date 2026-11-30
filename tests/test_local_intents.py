"""Isolated tests: no Home Assistant install, household config or cloud accounts."""
import asyncio
import importlib
import sys
import types
import unittest
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/"custom_components/tablet_assist_for_alexa"
def module(name, **values):
    obj=types.ModuleType(name)
    obj.__dict__.update(values)
    sys.modules[name]=obj
    return obj

NOW=datetime(2026,11,21,18,0,tzinfo=timezone.utc)
def parse_datetime(s):
    try:return datetime.fromisoformat(s)
    except (ValueError,TypeError):return None

class Store:
    def __init__(self,*args):self.data=None
    async def async_load(self):return self.data
    async def async_save(self,data):self.data=dict(data)

module("homeassistant",__path__=[])
dt=module("homeassistant.util.dt",now=lambda:NOW,utcnow=lambda:NOW,as_local=lambda d:d,parse_datetime=parse_datetime)
module("homeassistant.util",__path__=[],dt=dt)
module("homeassistant.helpers",__path__=[])
module("homeassistant.helpers.storage",Store=Store)
module("homeassistant.helpers.event",async_track_point_in_time=lambda *a:lambda:None)
module("homeassistant.auth",__path__=[])
module("homeassistant.auth.permissions",__path__=[])
module("homeassistant.auth.permissions.const",POLICY_READ="read",POLICY_CONTROL="control")
module("tablet_test",__path__=[str(PACKAGE)])
intent=importlib.import_module("tablet_test.local_intents")
shop=importlib.import_module("tablet_test.shopping")
rem=importlib.import_module("tablet_test.reminders")
local=importlib.import_module("tablet_test.local_data")
weather=importlib.import_module("tablet_test.weather_data")
follow=importlib.import_module("tablet_test.followups")
learn=importlib.import_module("tablet_test.learning")
custom_intents=importlib.import_module("tablet_test.sensor_intents")
CTX=NS(user_id=None)

class Classifier(unittest.TestCase):
    def test_paraphrases(self):
        for q,expected in [
            ("Nenne mir die aktuelle Vorlauf Temperatur der Heizung.","vorlauf"),
            ("Was sagt der Heizungsrücklauf gerade?","ruecklauf"),
            ("Wie hoch ist die Spreizung?","spreizung"),
            ("Wie hoch ist mein Heizölbestand?","heizoel"),
            ("Wie viel Heizöl ist noch im Tank?","heizoel"),
            ("Wie viel Heizöl haben wir noch?","heizoel"),
            ("Wie teuer ist der Strom gerade?","preis"),
            ("Wann ist Strom morgen am günstigsten?","guenstig"),
            ("Wie viel Solarstrom haben wir heute produziert?","solarheute"),
            ("Was erzeugen wir gerade an PV-Leistung?","solar"),
            ("Wann wird der nächste Restmüller abgeholt?","restmuell"),
            ("Dann wird das nächste Mal Restmüll abgeholt.","restmuell"),
            ("Was haben wir aktuell auf der Bring-Einkaufsliste?","bring_list"),
            ("Welche Produkte stehen in unserer Einkaufsliste?","bring_list"),
            ("Wie wird das Wetter morgen früh?","morgenfrueh"),
            ("Brauche ich morgen einen Regenschirm?","regenmorgen"),
            ("Gibt es morgen Frost?","frost"),
            ("Wetter und Vorlauftemperatur","ambiguous"),
        ]:
            with self.subTest(q=q):self.assertEqual(intent.classify(q),expected)
    def test_grid_active_power_aliases(self):
        """Current active power belongs to configured 'netz', not the LLM."""
        for utterance in (
            "Zeige mir die aktuelle Wirkleistung",
            "Zeige mit die aktuelle Wirkleistung",  # common STT slip
            "Wie hoch ist die aktuelle Wirkleistung?",
            "Zeig mir die Wirkleistung aktuell",
            "Aktuelle Wirkleistung",
            "Wie hoch ist unsere Netzleistung?",
            "Zeige die momentane Netzleistung",
            "Wie viel Watt beziehen wir gerade?",
            "Wie viel Leistung beziehen wir?",
            "Wie viel Watt beziehen wir aktuell aus dem Netz?",
        ):
            with self.subTest(utterance=utterance):
                self.assertEqual(intent.classify(utterance), "netz")

    def test_grid_power_aliases_keep_device_specific_intents(self):
        for utterance,expected in (
            ("Wie hoch ist die Wirkleistung der Wärmepumpe?", "waermepumpe"),
            ("Wie hoch ist die Wirkleistung der Waschmaschine?", "waschmaschine"),
            ("Wie hoch ist die Wirkleistung des Kühlschranks?", "kuehlschrank"),
            ("Wie hoch ist die Wirkleistung unserer Solaranlage?", "solar"),
        ):
            with self.subTest(utterance=utterance):
                self.assertEqual(intent.classify(utterance), expected)
        for utterance in (
            "Wie hoch ist die Wirkleistung des Motors?",
            "Wie hoch ist die Wirkleistung der Spülmaschine?",
            "Was bedeutet Wirkleistung?",
            "Erkläre mir die Wirkleistung",
            "Zeige die Wirkleistung morgen",
            "Wie hoch war die Netzleistung gestern?",
        ):
            with self.subTest(utterance=utterance):
                self.assertIsNone(intent.classify(utterance))

    def test_do_not_guess(self):
        for q in ["Stelle die Vorlauftemperatur höher","Warum funktioniert meine Heizung nicht?","Was ist eine Wärmepumpe?","Wetter in London","Wie war das Wetter gestern?","Füge Milch zur Einkaufsliste hinzu","Wer war Albert Einstein?"]:
            with self.subTest(q=q):self.assertIsNone(intent.classify(q))

    def test_explicit_shopping_grammar(self):
        self.assertEqual(shop.parse_shopping("Setze Milch auf die Einkaufsliste."),("add","Milch"))
        self.assertEqual(shop.parse_shopping("Füge Brot zu Bring hinzu."),("add","Brot"))
        self.assertEqual(shop.parse_shopping("Streiche Butter von der Bring-Einkaufsliste."),("remove","Butter"))
        self.assertEqual(shop.parse_shopping("Steht Milch schon auf der Einkaufsliste?"),("check","Milch"))
        self.assertEqual(shop.parse_shopping("Lösche alles von der Einkaufsliste."),("invalid",""))
        self.assertEqual(shop.parse_shopping("Setze Milch und Brot auf Bring."),("invalid",""))
        self.assertIsNone(shop.parse_shopping("Setze Milch nicht auf die Einkaufsliste."))
        self.assertEqual(shop.exact_matches([{"summary":"Hafermilch"},{"summary":"Milch"}],"milch"),[{"summary":"Milch"}])

    def test_dates(self):
        st=NS(state="2",attributes={"2026-11-23":"Rest","2026-11-20":"old","not_a_date":1})
        self.assertEqual(local.collection_dates(st,NOW.date()),[date(2026,11,23)])
        self.assertEqual(local.collection_dates(NS(state="2026-12-03",attributes={}),NOW.date()),[date(2026,12,3)])

    def test_time(self):
        self.assertEqual(rem.parse_time("morgen um 18 Uhr",NOW),NOW+timedelta(days=1))
        self.assertEqual(rem.parse_time("in zwei Stunden",NOW),NOW+timedelta(hours=2))
        self.assertIsNone(rem.parse_time("heute um 12 Uhr",NOW))

class Operations(unittest.IsolatedAsyncioTestCase):
    async def test_shopping_mutations(self):
        rows=[];calls=[]
        async def service(domain,action,data,**kwargs):
            calls.append(action)
            self.assertEqual(data["entity_id"],"todo.example")
            if action=="get_items":return {"todo.example":{"items":[dict(i) for i in rows]}}
            if action=="add_item":rows.append({"summary":data["item"],"uid":"test-1"})
            elif action=="remove_item":rows[:]=[x for x in rows if x["uid"]!=data["item"]]
        hass=NS(services=NS(async_call=service))
        await shop.shopping(hass,"todo.example","add","Milch",CTX)
        await shop.shopping(hass,"todo.example","add","milch",CTX)
        self.assertEqual(calls.count("add_item"),1)
        self.assertIn("Milch",await shop.shopping(hass,"todo.example","list","",CTX))
        await shop.shopping(hass,"todo.example","remove","Hafermilch",CTX)
        self.assertEqual(calls.count("remove_item"),0)
        await shop.shopping(hass,"todo.example","remove","Milch",CTX)
        self.assertFalse(rows)

    async def test_grid_power_uses_configured_sensor_without_llm(self):
        entity = "sensor.any_valid_meter"
        hass = NS(states={entity:NS(state="867.0",attributes={"unit_of_measurement":"W"})},
                  services=NS(async_call=AsyncMock()))
        reader = local.LocalData(hass,{"sources":{"netz":entity}},None)
        for sentence in (
            "Zeige mir die aktuelle Wirkleistung",
            "Wie hoch ist die Netzleistung?",
            "Wie viel Watt beziehen wir gerade?",
        ):
            answer, keep = await reader.handle(sentence,sentence,CTX)
            with self.subTest(sentence=sentence):
                self.assertIn("867",answer)
                self.assertIn("Watt",answer)
                self.assertFalse(keep)
        hass.services.async_call.assert_not_awaited()

    async def test_unconfigured_and_permission(self):
        hass=NS(auth=NS(async_get_user=AsyncMock(return_value=NS(permissions=NS(check_entity=lambda *a:False)))),states={},services=NS(async_call=AsyncMock()))
        reader=local.LocalData(hass,{},None)
        result=await reader.handle("key","Wie hoch ist die Vorlauftemperatur?",CTX)
        self.assertIn("Keine Datenquelle",result[0])
        reader=local.LocalData(hass,{"sources":{"shopping":"todo.example"}},None)
        result=await reader.handle("key","Setze Milch auf die Einkaufsliste.",NS(user_id="example-user"))
        self.assertIn("nicht erlaubt",result[0])
        hass.services.async_call.assert_not_awaited()

    async def test_reminder_confirmation(self):
        hass=NS(services=NS(async_call=AsyncMock()))
        r=rem.Reminders(hass,NS(entry_id="example"),{"reminders_enabled":True})
        self.assertTrue(r.offer("a",NOW+timedelta(hours=1),"Test")[1])
        self.assertIsNone(r.item)
        self.assertIsNone(await r.handle("different","Ja","ja"))
        self.assertIsNone(r.item)
        answer=await r.handle("a","Ja","ja")
        self.assertIn("gespeichert",answer[0]);self.assertEqual(r.store.data["message"],"Test")
        self.assertFalse(r.offer("b",NOW+timedelta(hours=2),"Other")[1])
        self.assertEqual(r.item["message"],"Test")
        await r.deliver(NOW)
        self.assertIsNone(r.item)
        self.assertEqual(hass.services.async_call.call_args.args[:2],("persistent_notification","create"))

    async def test_waste_and_weather(self):
        cfg={"sources":{"restmuell":"sensor.example_date","weather":"weather.example"},"reminders_enabled":True}
        states={"sensor.example_date":NS(state="2026-11-23",attributes={}),"weather.example":NS(state="rainy",attributes={"temperature":4,"temperature_unit":"°C","precipitation_unit":"mm"})}
        hass=NS(states=states,services=NS(async_call=AsyncMock(return_value={"weather.example":{"forecast":[{"datetime":"2026-11-22T12:00:00+00:00","condition":"cloudy","temperature":5,"templow":-1}]}})))
        r=rem.Reminders(hass,NS(entry_id="x"),cfg)
        d=local.LocalData(hass,cfg,r)
        msg,keep=await d.handle("a","Wann wird Restmüll abgeholt?",CTX)
        self.assertTrue(keep);self.assertIn("23.11.2026",msg);self.assertIsNone(r.item)
        msg,keep=await d.handle("b","Wie wird das Wetter morgen?",CTX)
        self.assertIn("bewölkt",msg)

class CustomSensorIntents(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.entity = "sensor.test_custom_read"
        self.hass = NS(
            states={self.entity:NS(state="21.54", attributes={"unit_of_measurement":"°C"})},
            auth=NS(async_get_user=AsyncMock(
                return_value=NS(permissions=NS(check_entity=lambda entity, permission:False)))),
        )
        self.manager = custom_intents.SensorIntents(self.hass, NS(entry_id="custom-test"))

    async def test_create_update_toggle_delete_without_restart(self):
        await self.manager.load()
        row = dict(name="Heizraum", entity_id=self.entity,
                   phrases=["Zeig mir die Heizraumtemperatur", "Wie warm ist es im Heizraum?"],
                   response="Im {name} sind es {wert} {einheit}.",
                   enabled=True, infobox=True)
        saved = await self.manager.edit("upsert", data=row)
        self.assertEqual(len(saved["items"]), 1)
        matched = self.manager.match("Hey Jarvis, zeig mir die Heizraumtemperatur!")
        self.assertIsNotNone(matched)
        self.assertEqual((await self.manager.answer(matched, CTX)),
                         "Im Heizraum sind es 21,54 °C.")
        self.assertIsNone(self.manager.match("Zeige die Wohnzimmertemperatur"))
        reader = local.LocalData(self.hass, {}, None, sensor_intents=self.manager)
        self.assertEqual((await reader.handle("test", "Wie warm ist es im Heizraum?", CTX))[0],
                         "Im Heizraum sind es 21,54 °C.")
        user_context=NS(user_id="not-authorized")
        self.assertIn("nicht erlaubt", await self.manager.answer(matched, user_context))
        identifier = saved["items"][0]["id"]
        await self.manager.edit("toggle", identifier)
        self.assertIsNone(self.manager.match("Zeig mir die Heizraumtemperatur"))
        await self.manager.edit("toggle", identifier)
        self.assertIsNotNone(self.manager.match("Zeig mir die Heizraumtemperatur"))
        await self.manager.edit("delete", identifier)
        self.assertIsNone(self.manager.match("Zeig mir die Heizraumtemperatur"))

    async def test_intent_preview_expands_detects_conflicts_without_mutation(self):
        await self.manager.load()
        base = dict(name="Heizraum", entity_id=self.entity,
                    phrases=["Wie warm ist der Heizraum?"],
                    response="{wert} {einheit}", enabled=True, infobox=True)
        saved = await self.manager.edit("upsert", data=base)
        before = self.manager.snapshot()
        preview = self.manager.preview(
            pattern="(wie warm ist|zeige) [bitte] der Heizraum?",
            phrase="Wie warm ist der Heizraum?")
        self.assertGreaterEqual(preview["variant_count"], 4)
        self.assertGreater(preview["conflict_count"], 0)
        self.assertEqual(preview["match"]["name"], "Heizraum")
        self.assertEqual(self.manager.snapshot(), before)
        ignored = self.manager.preview(
            pattern="Wie warm ist der Heizraum?", ignore_id=saved["items"][0]["id"])
        self.assertEqual(ignored["conflict_count"], 0)
        self.assertEqual(self.manager.preview(phrase="Schlafzimmer aus")["match"], None)
        with self.assertRaises(ValueError):
            self.manager.preview(pattern="(schalte|zeige) das Licht")
        with self.assertRaises(ValueError):
            self.manager.preview(phrase="x" * 141)

    async def test_conflicts_and_unsafe_commands_are_rejected(self):
        base = dict(name="Heizraum", entity_id=self.entity,
                    phrases=["Wie warm ist der Heizraum?"], response="{wert} {einheit}",
                    enabled=True, infobox=True)
        await self.manager.edit("upsert", data=base)
        with self.assertRaises(ValueError):
            await self.manager.edit("upsert", data={**base, "name":"Anders"})
        for phrase in ("Schalte das Licht aus", "Lösche alle Geräte",
                       "Wie warm war es gestern?", "Erkläre mir die Heizung"):
            with self.subTest(phrase=phrase), self.assertRaises(ValueError):
                await self.manager.edit("upsert", data={**base, "phrases":[phrase]})
        with self.assertRaises(ValueError):
            await self.manager.edit("upsert", data={**base,"phrases":["Was ist jetzt die Temperatur?"],
                                                       "response":"{wert.__class__}"})
        self.assertEqual(len(self.manager.rows),1)


    async def test_sentence_alternatives_and_optional_words(self):
        await self.manager.load()
        pattern="(zeige|nenne) [mir] [bitte] (PV Leistung|Solarleistung) [gerade|aktuell]"
        row=dict(name="Solarleistung",entity_id=self.entity,
                 phrases=[pattern],response="Solar: {wert} {einheit}.",
                 enabled=True,infobox=True)
        saved=await self.manager.edit("upsert",data=row)
        self.assertEqual(saved["items"][0]["phrases"],[pattern])
        variants=custom_intents.expand_sentence_pattern(pattern)
        self.assertGreaterEqual(len(variants),30)
        for phrase in (
            "zeige PV Leistung",
            "zeige mir die Solarleistung gerade",  # 'die' is not part of this pattern
            "nenne mir bitte Solarleistung aktuell",
            "nenne Solarleistung",
            "zeige mir PV Leistung aktuell",
        ):
            if phrase=="zeige mir die Solarleistung gerade":
                self.assertIsNone(self.manager.match(phrase))
            else:
                self.assertIsNotNone(self.manager.match(phrase),phrase)
        self.assertIsNone(self.manager.match("Schalte die Solaranlagen ein"))
        with self.assertRaises(ValueError):
            await self.manager.edit("upsert",data={
                **row,"name":"Kollision","phrases":["Nenne Solarleistung"]})
        for invalid in (
            "(zeige|schalte) mir Solarleistung",
            "((zeige|nenne)) Solarleistung",
            "[zeige Solarleistung",
            "(zeige|nenne Solarleistung",
            "zeige|nenne Solarleistung",
            "zeige [mir|] Solarleistung",
            "zeige " + " ".join(["[mir|bitte]"]*8) + " Solarleistung",
        ):
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                custom_intents.expand_sentence_pattern(invalid)

    async def test_period_slot_inside_alternative_pattern(self):
        await self.manager.load()
        self.hass.states["sensor.pump_day"]=NS(
            state="2.1",attributes={"unit_of_measurement":"kWh"})
        self.hass.states["sensor.pump_month"]=NS(
            state="17.2",attributes={"unit_of_measurement":"kWh"})
        pattern="(wie viel|wie wenig) Strom hat die Wärmepumpe {zeitraum} [bisher] verbraucht"
        row=dict(name="Wärmepumpe",entity_id="",
                 periods={
                    "heute":{"entity_id":"sensor.pump_day","secondary_entity_id":""},
                    "monat":{"entity_id":"sensor.pump_month","secondary_entity_id":""}},
                 phrases=[pattern],response="{zeitraum}: {wert} {einheit}",
                 enabled=True,infobox=False)
        await self.manager.edit("upsert",data=row)
        for phrase,expect in (
            ("wie viel Strom hat die Wärmepumpe heute verbraucht","heute: 2,1 kWh"),
            ("wie wenig Strom hat die Wärmepumpe diesen Monat bisher verbraucht","diesen Monat: 17,2 kWh"),
        ):
            match=self.manager.match(phrase)
            self.assertIsNotNone(match,phrase)
            self.assertEqual(await self.manager.answer(match,CTX,phrase),expect)


    async def test_helper_state_rules_and_other_readable_domains(self):
        self.hass.states["sensor.pump_status"] = NS(
            state="Boost", attributes={}, name="Pump Status")
        self.hass.states["sensor.pump_power"] = NS(
            state="620", attributes={"unit_of_measurement":"W"}, name="Pump Power")
        self.hass.states["binary_sensor.pump_problem"] = NS(
            state="off", attributes={}, name="Pump Fault")
        self.hass.states["input_number.pump_goal"] = NS(
            state="50", attributes={"unit_of_measurement":"°C"}, name="Pump Target")
        await self.manager.load()
        row = dict(
            name="Wärmepumpe", entity_id="sensor.pump_status",
            secondary_entity_id="sensor.pump_power",
            phrases=["Wie ist der Status der Wärmepumpe"],
            response="Status {status}. Leistung: {wert2} {einheit2}.",
            state_rules=[
                {"state":"Boost", "response":"Boost aktiv, {wert2} {einheit2}."},
                {"state":"Standby", "response":"Wärmepumpe Standby, {wert2} {einheit2}."}],
            enabled=True, infobox=True,
        )
        await self.manager.edit("upsert", data=row)
        self.assertEqual(await self.manager.answer(self.manager.match(
            "Wie ist der Status der Wärmepumpe"), CTX), "Boost aktiv, 620 W.")
        self.hass.states["sensor.pump_status"].state="Standby"
        self.assertIn("Standby", await self.manager.answer(
            self.manager.match("Wie ist der Status der Wärmepumpe"), CTX))
        fault=dict(name="Störungsstatus",entity_id="binary_sensor.pump_problem",
                   phrases=["Hat die Wärmepumpe eine Störung"],
                   response="Status: {status}",state_rules=[
                     {"state":"on","response":"Störung erkannt"},
                     {"state":"off","response":"Keine Störung erkannt"}],
                   unavailable_response="Störungszustand nicht verfügbar",
                   enabled=True,infobox=True)
        await self.manager.edit("upsert",data=fault)
        self.assertEqual(await self.manager.answer(self.manager.match(
            "Hat die Wärmepumpe eine Störung"), CTX),"Keine Störung erkannt")
        self.hass.states["binary_sensor.pump_problem"].state="unavailable"
        self.assertEqual(await self.manager.answer(self.manager.match(
            "Hat die Wärmepumpe eine Störung"), CTX),"Störungszustand nicht verfügbar")
        target=dict(name="Zieltemperatur",entity_id="input_number.pump_goal",
                    phrases=["Welches Warmwasserziel gilt"],
                    response="Sollwert {wert} {einheit}.",
                    enabled=True,infobox=True)
        await self.manager.edit("upsert",data=target)
        self.assertEqual(await self.manager.answer(self.manager.match(
            "Welches Warmwasserziel gilt"), CTX),"Sollwert 50 °C.")

    async def test_washer_threshold_helper_response_and_safe_fallback(self):
        """A generic threshold helper can preserve legacy washer semantics."""
        self.hass.states["binary_sensor.washer_threshold"] = NS(
            state="off", attributes={}, name="Washer Threshold")
        self.hass.states["sensor.washer_power"] = NS(
            state="0.0", attributes={"unit_of_measurement":"W"}, name="Washer Power")
        await self.manager.load()
        row = dict(
            name="Waschmaschine", entity_id="binary_sensor.washer_threshold",
            secondary_entity_id="sensor.washer_power",
            phrases=["(läuft|wäscht) die Waschmaschine [gerade|noch]",
                     "wie hoch ist die Leistung der Waschmaschine"],
            response="Die Messwerte der Waschmaschine: {wert2} Watt.",
            state_rules=[
                {"state":"on", "response":"Die Waschmaschine zieht aktuell {wert2} Watt. Ob gerade ein Waschprogramm läuft, lässt sich daraus allein nicht sicher erkennen."},
                {"state":"off", "response":"Die Waschmaschine zieht aktuell {wert2} Watt. Sie scheint gerade inaktiv zu sein."},
            ],
            unavailable_response="Die Leistung der Waschmaschine ist momentan nicht verfügbar.",
            enabled=True, infobox=True,
        )
        saved = await self.manager.edit("upsert", data=row)
        self.assertTrue(saved["items"][0]["infobox"])
        match = self.manager.match("Läuft die Waschmaschine gerade?")
        self.assertIsNotNone(match)
        self.assertIn("0 Watt. Sie scheint gerade inaktiv", await self.manager.answer(match, CTX))
        self.hass.states["binary_sensor.washer_threshold"].state = "on"
        self.hass.states["sensor.washer_power"].state = "4.2"
        self.assertIn("4,2 Watt. Ob gerade ein Waschprogramm läuft", await self.manager.answer(match, CTX))
        self.hass.states["sensor.washer_power"].state = "unavailable"
        self.assertIn("momentan nicht verfügbar", await self.manager.answer(match, CTX))
        self.hass.states["sensor.washer_power"].state = "4.2"
        self.hass.states["binary_sensor.washer_threshold"].state = "unavailable"
        self.assertIn("momentan nicht verfügbar", await self.manager.answer(match, CTX))
        self.assertIsNone(self.manager.match("Schalte die Waschmaschine aus"))
        await self.manager.edit("toggle", saved["items"][0]["id"])
        self.assertIsNone(self.manager.match("Läuft die Waschmaschine gerade?"))

    async def test_freshness_warning_and_rule_validation(self):
        self.hass.states[self.entity].last_updated=(
            datetime.now(timezone.utc)-timedelta(minutes=61))
        await self.manager.load()
        row=dict(name="Außentemperatur",entity_id=self.entity,
                 phrases=["Wie warm ist es draußen"],
                 response="Außen: {wert} {einheit}",
                 stale_after_minutes=30,
                 stale_response="Außensensor länger als 30 Minuten nicht aktualisiert.",
                 enabled=True,infobox=True)
        await self.manager.edit("upsert",data=row)
        result=await self.manager.answer(self.manager.match("Wie warm ist es draußen"),CTX)
        self.assertIn("nicht aktualisiert",result)
        for bad in (
            {"state_rules":[{"state":"on","response":"hi"},{"state":"ON","response":"no"}]},
            {"state_rules":[{"state":"on","response":"{{ dangerous }}"}]},
            {"stale_after_minutes":-1},
            {"stale_after_minutes":2000},
            {"entity_id":"script.unsafe"},
            {"entity_id":"switch.unsafe"},
        ):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                await self.manager.edit("upsert",data={**row, **bad})

    async def test_period_synonyms_two_sensor_values_and_missing_period(self):
        month = "sensor.pump_month_kwh"
        cost = "sensor.pump_month_eur"
        day = "sensor.pump_day_kwh"
        day_cost = "sensor.pump_day_eur"
        for ident, amount, unit, title in (
            (month, "16.247", "kWh", "Monatsverbrauch"),
            (cost, "7.511794", "EUR", "Monatskosten"),
            (day, "0.699", "kWh", "Tagesverbrauch"),
            (day_cost, "0.271528", "EUR", "Tageskosten"),
        ):
            self.hass.states[ident] = NS(
                state=amount,
                attributes={"unit_of_measurement": unit},
                name=title,
            )
        phrase = "Wie viel Strom hat die Wärmepumpe {zeitraum} verbraucht?"
        row = dict(
            name="Wärmepumpe",
            entity_id="",
            periods={
                "heute":{"entity_id":day, "secondary_entity_id":day_cost},
                "monat":{"entity_id":month, "secondary_entity_id":cost},
            },
            phrases=[phrase],
            response="Die Wärmepumpe hat {zeitraum} {wert} {einheit} verbraucht. Kosten: {wert2} {einheit2}.",
            enabled=True, infobox=True,
        )
        await self.manager.load()
        new = await self.manager.edit("upsert", data=row)
        self.assertEqual(new["items"][0]["periods"]["monat"]["entity_id"],month)
        reader = local.LocalData(self.hass, {}, None, sensor_intents=self.manager)
        for phrase,part,amount in (
            ("Wie viel Strom hat die Wärmepumpe diesen Monat verbraucht?", "diesen Monat", "16,25"),
            ("Wie viel Strom hat die Wärmepumpe im laufenden Monat verbraucht?", "diesen Monat", "16,25"),
            ("Wie viel Strom hat die Wärmepumpe heute verbraucht?", "heute", "0,7"),
            ("Wie viel Strom hat die Wärmepumpe in diesem Monat verbraucht?", "diesen Monat", "16,25"),
        ):
            with self.subTest(phrase=phrase):
                matched = self.manager.match(phrase)
                self.assertIsNotNone(matched)
                answer,_ = await reader.handle("test",phrase,CTX)
                self.assertIn(part,answer)
                self.assertIn(amount,answer)
                self.assertIn("EUR",answer)
        pending = "Wie viel Strom hat die Wärmepumpe diese Woche verbraucht?"
        self.assertIsNotNone(self.manager.match(pending))
        answer,_=await reader.handle("test",pending,CTX)
        self.assertIn("keine Datenquelle",answer)
        resolved = self.manager.source_info(self.manager.match(pending),pending)
        self.assertEqual(resolved["sources"],{})
        ref = self.manager.source_info(self.manager.match("Wie viel Strom hat die Wärmepumpe diesen Monat verbraucht?"),
                                      "Wie viel Strom hat die Wärmepumpe diesen Monat verbraucht?")
        self.assertEqual(ref["sources"],{"sensor_custom":month, "sensor_secondary":cost})
        with self.assertRaises(ValueError):
            await self.manager.edit("upsert",data={
                **row,"name":"Kollision",
            })

    async def test_period_aware_legacy_store_compatibility_and_safety(self):
        old = dict(name="Heizraum",entity_id=self.entity,
                   phrases=["Zeig mir die Heizraumtemperatur"],response="{wert} {einheit}",
                   enabled=True,infobox=True)
        self.manager.store.data={"items":[{"id":"a"*32,**old}]}
        await self.manager.load()
        self.assertEqual(len(self.manager.rows),1)
        self.assertIn("°C",await self.manager.answer(
            self.manager.match("Zeig mir die Heizraumtemperatur"),CTX,
            "Zeig mir die Heizraumtemperatur"))
        base = dict(name="Wärmepumpe",entity_id="",
                    periods={"monat":{"entity_id":self.entity,"secondary_entity_id":""}},
                    phrases=["Wärmepumpe {zeitraum} Stromverbrauch"],
                    response="{wert} {einheit}",enabled=True,infobox=True)
        for replace in (
            {"phrases":["Wärmepumpe {zeitraum} einschalten"]},
            {"response":"{wert2} {einheit2}"},
            {"periods":{"monat":{"entity_id":"","secondary_entity_id":self.entity}}},
            {"phrases":["{unknown} Stromverbrauch"]},
        ):
            with self.subTest(replace=replace),self.assertRaises(ValueError):
                await self.manager.edit("upsert",data={**base,**replace})
        self.assertEqual(len(self.manager.rows),1)


class ContextAndLearning(unittest.IsolatedAsyncioTestCase):
    def test_followups(self):
        self.assertEqual(follow.resolve("vorlauf","Und der Rücklauf?"),"ruecklauf")
        self.assertEqual(follow.resolve("aktuell","Und morgen?"),"morgen")
        self.assertEqual(follow.resolve("regenheute","Und morgen früh?"),"regenmorgenfrueh")
        self.assertEqual(follow.resolve("solarheute","Und morgen?"),"prognose")
        self.assertIsNone(follow.resolve("preis","Und morgen?"))
        self.assertIsNone(follow.resolve("vorlauf","Erhöhe die Temperatur"))
        c=follow.Followups();c.remember("a","vorlauf")
        self.assertIsNone(c.get("b","Und der Rücklauf?"))
        self.assertEqual(c.get("a","Und der Rücklauf?"),"ruecklauf")
        c.context["a"]=(0,"vorlauf")
        self.assertIsNone(c.get("a","Und der Rücklauf?"))

    async def test_approval(self):
        text="wir haben welche artikel auf der einkaufsliste"
        self.assertIsNone(intent.classify(text))
        self.assertEqual(learn.safe_phrase(text),text)
        r=learn.Learning(None,NS(entry_id="test"),{})
        r.observe(text);self.assertFalse(r.snapshot()["candidates"])
        with self.assertRaises(ValueError):await r.edit("approve",text,"bring_list")
        r.enabled=True;r.observe(text);r.observe(text)
        self.assertEqual(r.snapshot()["candidates"][text],2)
        self.assertIsNone(r.lookup(text))
        for phrase in ["mein passwort ist solarstrom","schalte die heizung aus","einkaufsliste Beispielname","strompreis 1234","mail@example.org wetter"]:
            self.assertIsNone(learn.safe_phrase(phrase));r.observe(phrase)
        self.assertEqual(len(r.snapshot()["candidates"]),1)
        with self.assertRaises(ValueError):await r.edit("approve",text,"todo.add_item")
        await r.edit("approve",text,"bring_list")
        self.assertEqual(r.lookup(text),"bring_list")
        self.assertFalse(r.snapshot()["candidates"])
        r.aliases={};await r.load();self.assertEqual(r.lookup(text),"bring_list")
        r.enabled=False;self.assertIsNone(r.lookup(text))
        await r.edit("clear");self.assertFalse(r.snapshot()["aliases"])
        self.assertEqual(r.store.data,{})

    async def test_followup_reads(self):
        hass=NS(states={"sensor.example_flow":NS(state="40",attributes={"unit_of_measurement":"°C"}),"sensor.example_return":NS(state="36",attributes={"unit_of_measurement":"°C"})})
        reader=local.LocalData(hass,{"sources":{"vorlauf":"sensor.example_flow","ruecklauf":"sensor.example_return"}},None)
        self.assertIn("40", (await reader.handle("a","Wie hoch ist die Vorlauftemperatur?",CTX))[0])
        self.assertIn("36", (await reader.handle("a","Und der Rücklauf?",CTX))[0])

if __name__=="__main__":unittest.main()
