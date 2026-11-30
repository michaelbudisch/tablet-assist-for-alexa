"""Regression contracts: no extra sidebar and HA-verified user opt-in."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "custom_components" / "tablet_assist_for_alexa"
BUNDLE = ROOT / "tafa_app" / "bundle" / "tablet_assist_for_alexa"


class TabletSettingsTests(unittest.TestCase):
    def test_control_center_uses_verified_user_access(self):
        manifest = (ROOT / "tafa_app" / "config.yaml").read_text()
        init = (PACKAGE / "__init__.py").read_text()
        self.assertIn("panel_admin: false", manifest)
        self.assertIn("allow_user_tablet_settings: false", manifest)
        self.assertIn("allow_user_tablet_settings: bool", manifest)
        self.assertNotIn("async_register_panel(", init)
        self.assertIn("tablet_settings_access", init)

    def test_permission_and_device_owner_are_enforced_by_ha(self):
        backend = (PACKAGE / "tablet_settings_access.py").read_text()
        self.assertIn('len(entries) == 1 and entries[0].options.get("allow_user_tablet_settings") is True', backend)
        self.assertIn('if not allowed:', backend)
        self.assertIn('controller.handle(user, "configure", identifier, {"settings": settings})', backend)
        self.assertNotIn('"room",', backend)
        self.assertNotIn("SUPERVISOR_TOKEN", backend)
        js = (PACKAGE / "frontend" / "tablet_settings.js").read_text()
        self.assertIn('const ACCESS="tablet_assist_for_alexa/tablet_settings_access"', js)
        self.assertIn('action:"get"', js)
        self.assertIn('action:"configure"', js)
        self.assertNotIn("SUPERVISOR_TOKEN", js)
        self.assertNotIn("innerHTML", js)

    def test_app_checkbox_sync_is_validated(self):
        ui = (ROOT / "tafa_app" / "settings_ui.py").read_text()
        speech = (ROOT / "tafa_app" / "speech_source.py").read_text()
        app = (PACKAGE / "app_settings.py").read_text()
        self.assertIn('check("allow_user_tablet_settings"', ui)
        self.assertIn('"allow_user_tablet_settings": values.get("allow_user_tablet_settings", False)', speech)
        self.assertIn('"allow_user_tablet_settings")', app)

    def test_all_remote_tablet_settings_have_ha_controls(self):
        fields=(PACKAGE / "frontend" / "tablet_settings.js").read_text()
        backend=(PACKAGE / "tablet_settings_access.py").read_text()
        for name in ("followup_wait_ms", "keepalive_enabled", "camera_refresh_seconds",
                     "camera_motion", "camera_approach", "approach_threshold",
                     "approach_hold", "camera_lens", "ui_language",
                     "voice_diagnostics_enabled"):
            self.assertIn('["'+name+'"', fields)
            self.assertIn('"'+name+'"',backend)
        self.assertNotIn('["camera_on_connect"',fields)

    def test_bundle_mirror_is_in_sync(self):
        for file in ("__init__.py", "tablet_settings_access.py",
                     "app_settings.py", "frontend/tablet_settings.js", "frontend/dashboard.js"):
            self.assertEqual((PACKAGE / file).read_bytes(), (BUNDLE / file).read_bytes())


if __name__ == "__main__":
    unittest.main()
