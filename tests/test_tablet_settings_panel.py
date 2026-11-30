"""Security and packaging contracts for non-admin TAFA Tablet settings."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "custom_components" / "tablet_assist_for_alexa"
BUNDLE = ROOT / "tafa_app" / "bundle" / "tablet_assist_for_alexa"


class TabletSettingsTests(unittest.TestCase):
    def test_sidebar_is_separate_from_admin_supervisor_ingress(self):
        manifest = (ROOT / "tafa_app" / "config.yaml").read_text()
        init = (PACKAGE / "__init__.py").read_text()
        self.assertIn("panel_admin: true", manifest)
        self.assertIn('frontend_url_path="tafa-tablet"', init)
        self.assertIn('require_admin=False', init)
        self.assertIn('webcomponent_name="tafa-tablet-settings-card"', init)
        self.assertIn('frontend.async_remove_panel(hass, "tafa-tablet"', init)

    def test_non_admin_settings_use_user_scoped_api_only(self):
        js = (PACKAGE / "frontend" / "tablet_settings.js").read_text()
        self.assertIn('tablet_assist_for_alexa/wake_devices', js)
        self.assertIn('this._hass.callApi("POST",API', js)
        self.assertIn('this.request("configure",{device_id:deviceId,settings:patch})', js)
        self.assertIn("tafa-ambient-profiles-editor", js)
        self.assertNotIn("SUPERVISOR_TOKEN", js)
        self.assertNotIn("device_admin", js)
        self.assertNotIn("sync_app_configuration", js)
        self.assertNotIn("innerHTML", js)
        relay = (PACKAGE / "relay" / "relay_wake_devices.py").read_text()
        self.assertIn('return user.is_admin or device["user_id"] == user.id', relay)
        self.assertIn('if not self.allowed(user, device):', relay)
        self.assertIn('if action == "configure":', relay)
        self.assertIn('if not user.is_admin:', relay)

    def test_bundle_mirror_is_in_sync(self):
        for file in ("__init__.py", "frontend/tablet_settings.js"):
            self.assertEqual((PACKAGE / file).read_bytes(), (BUNDLE / file).read_bytes())


if __name__ == "__main__":
    unittest.main()
