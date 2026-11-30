"""Availability, freshness and statistics-verification guardrails."""
import importlib.util
import unittest
from pathlib import Path
from types import SimpleNamespace
from datetime import datetime, timezone, timedelta

PATH=Path(__file__).resolve().parents[1]/"custom_components"/"tablet_assist_for_alexa"/"sensor_quality.py"
spec=importlib.util.spec_from_file_location("tafa_quality",PATH)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class SensorQualityTests(unittest.TestCase):
    def test_unavailable_and_stale_are_distinct(self):
        now=datetime.now(timezone.utc)
        self.assertEqual(module.source_quality(None),"missing")
        self.assertEqual(module.source_quality(SimpleNamespace(state="unknown")),"unavailable")
        self.assertEqual(module.source_quality(SimpleNamespace(state="unavailable")),"unavailable")
        fresh=SimpleNamespace(state="21",last_updated=now-timedelta(seconds=30))
        stale=SimpleNamespace(state="21",last_updated=now-timedelta(minutes=15))
        self.assertEqual(module.source_quality(fresh,5,now),"available")
        self.assertEqual(module.source_quality(stale,5,now),"stale")

    def test_multiple_period_sources_and_no_statistics_claim(self):
        now=datetime.now(timezone.utc)
        valid=SimpleNamespace(state="4.0",last_updated=now)
        offline=SimpleNamespace(state="unavailable",last_updated=now)
        states={"sensor.day":valid,"sensor.month":offline}
        row={"entity_id":"","stale_after_minutes":10,"periods":{
            "heute":{"entity_id":"sensor.day"},
            "monat":{"entity_id":"sensor.month"}}}
        result=module.intent_quality(row,states.get)
        self.assertEqual(result["status"],"unavailable")
        self.assertEqual(result["sources"]["heute"],"available")
        self.assertEqual(result["sources"]["monat"],"unavailable")
        self.assertFalse(result["statistics_checked"])

    def test_no_source_and_textual_helpers(self):
        self.assertEqual(module.intent_quality({},lambda _:None)["status"],"missing")
        row={"entity_id":"input_select.mode","periods":{}}
        state=SimpleNamespace(state="Boost")
        self.assertEqual(module.intent_quality(row,lambda _:state)["status"],"available")

if __name__=="__main__":
    unittest.main()
