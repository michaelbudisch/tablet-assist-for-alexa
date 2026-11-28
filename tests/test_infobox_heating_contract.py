"""Protect the dedicated oil/heating visual contract and its access filter."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/"custom_components"/"tablet_assist_for_alexa"


class HeatingInfoboxContractTests(unittest.TestCase):
    def test_service_and_subscriber_contract(self):
        service = (BASE/"tafa_modules.py").read_text()
        notice = (BASE/"tafa_notice_ws.py").read_text()
        for key in ("oil_volume", "oil_days", "oil_daily", "oil_reserve",
                    "flow", "return", "outside", "spread"):
            self.assertIn(key, service)
            self.assertIn(key, notice)
        self.assertIn('"heating"', service)
        self.assertIn('"heating"', notice)
        self.assertIn('user.permissions.check_entity(entity_id, POLICY_READ)', notice)
        self.assertIn('HEATING_SENSOR.fullmatch(entity_id)', notice)

    def test_bundled_and_public_identical(self):
        for name in ("tafa_modules.py", "tafa_notice_ws.py", "manifest.json"):
            self.assertEqual((BASE/name).read_bytes(),
                (ROOT/"tafa_app"/"bundle"/"tablet_assist_for_alexa"/name).read_bytes())


if __name__ == "__main__":
    unittest.main()
