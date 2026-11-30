"""TAFA multiroom greeting integration wiring and deployment contract."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT/"custom_components"/"tablet_assist_for_alexa"
APP = ROOT/"tafa_app"


class GreetingWiringTests(unittest.TestCase):
    def test_reuses_camera_scan_and_room_audio_with_per_tablet_store(self):
        text = (PACKAGE/"room_greetings.py").read_text()
        self.assertIn('"room_audio"',text)
        self.assertIn("DETECTION_EVENT",text)
        self.assertIn("device_id",text)
        self.assertIn("camera_entity_id",text)
        self.assertIn("self.route(device_id)",text)
        self.assertIn("async_save(self.records)",text)
        self.assertIn("settings[\"max_per_day\"]",text)
        self.assertNotIn("image_b64",text)
        self.assertNotIn("face_embedding",text)

    def test_control_center_is_an_existing_devices_subsection(self):
        center = (APP/"device_center.py").read_text()
        server = (APP/"server.py").read_text()
        ui = (APP/"control_center_view.py").read_text()
        self.assertIn("KI-Morgenbegrüßung pro Tablet",center)
        self.assertIn('greeting_update',server)
        self.assertIn('greeting_test',server)
        self.assertIn('return notice + assignment_panel + greeting_panel + advanced',center)
        self.assertEqual(ui.count('("devices",t("Geräte & Multiroom"'), 1)
        self.assertNotIn('("greetings",t(',ui)

    def test_backend_checks_registered_device_and_explicit_camera(self):
        admin=(PACKAGE/"device_admin_ws.py").read_text()
        camera=(PACKAGE/"relay"/"relay_room_camera.py").read_text()
        vision=(PACKAGE/"relay"/"relay_proactive.py").read_text()
        self.assertIn("greeting_configure",admin)
        self.assertIn("greeting_test",admin)
        self.assertIn("greetings.on_frame(room)",camera)
        self.assertIn("greeting_scan=True", (PACKAGE/"room_greetings.py").read_text())
        self.assertIn("greeting_scan=False",vision)
        self.assertIn('"greeting_test": bool(greeting_test)',vision)
        self.assertIn('greetings.close()', (PACKAGE/"__init__.py").read_text())


if __name__ == "__main__":
    unittest.main()
