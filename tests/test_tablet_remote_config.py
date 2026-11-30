"""TAFA tablet control schema and transport regression tests (no HA runtime required)."""
import ast
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/"custom_components"/"tablet_assist_for_alexa"
ANDROID=ROOT/"android"/"app"/"src"/"main"/"java"/"de"/"tafa"/"devicebridge"


def clean_settings():
    tree=ast.parse((BASE/"relay"/"relay_wake_devices.py").read_text(encoding="utf-8"))
    definitions={}
    for node in tree.body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            if node.targets[0].id in ("VALID","CHOICES","DEFAULTS"):
                definitions[node.targets[0].id]=ast.literal_eval(node.value)
    cls=next(node for node in tree.body if isinstance(node,ast.ClassDef) and node.name=="WakeDevices")
    method=next(node for node in cls.body if isinstance(node,ast.FunctionDef) and node.name=="clean_settings")
    bare=ast.ClassDef(name="Stub",bases=[],keywords=[],body=[method],decorator_list=[],type_params=[])
    ns=dict(definitions)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[bare],type_ignores=[])),str(BASE), "exec"),ns)
    return ns["Stub"].clean_settings,definitions["DEFAULTS"]


class RemoteTabletConfigTests(unittest.TestCase):
    def test_device_settings_are_typed_and_bounded(self):
        clean,defaults=clean_settings()
        self.assertEqual(defaults["followup_limit"],3)
        self.assertEqual(defaults["followup_wait_ms"],6000)
        sample={"followup_wait_ms":5000,"keepalive_enabled":True,
                "camera_motion":True,"camera_approach":False,
                "approach_threshold":45,"approach_hold":6,
                "camera_refresh_seconds":5,"camera_lens":"back",
                "ui_language":"de","voice_diagnostics_enabled":False}
        self.assertEqual(clean(sample),sample)
        for invalid in ({"followup_wait_ms":3001},{"followup_wait_ms":1000},
                        {"camera_refresh_seconds":4},{"camera_lens":"unknown"},
                        {"camera_approach":"true"},{"approach_threshold":65},
                        {"secret":"x"},{"camera_on_connect":True}):
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                clean(invalid)

    def test_native_ha_entities_exist_for_controlled_settings(self):
        number=(BASE/"number.py").read_text()
        switches=(BASE/"switch.py").read_text()
        selects=(BASE/"select.py").read_text()
        names=(BASE/"text.py").read_text()
        entry=(BASE/"__init__.py").read_text()
        for name in ("followup_wait_ms","approach_threshold","approach_hold"):
            self.assertIn('"'+name+'":',number)
        for name in ("keepalive_enabled","camera_motion","camera_approach","voice_diagnostics_enabled"):
            self.assertIn('"'+name+'":',switches)
        for name in ("audio_output_mode","camera_refresh_seconds","camera_lens","ui_language"):
            self.assertIn('"'+name+'":',selects)
        self.assertIn('Platform.TEXT',entry)
        self.assertIn('controller.set_value(self.device_id, "room", value)',names)

    def test_full_socket_and_rest_sync_and_privacy_boundaries(self):
        settings=(ANDROID/"WakePilotSettings.java").read_text()
        wake=(ANDROID/"WakeWordService.java").read_text()
        audio=(ANDROID/"AudioService.java").read_text()
        camera=(ANDROID/"CameraRelayService.java").read_text()
        socket=(BASE/"device_settings_ws.py").read_text()
        self.assertIn('applyDeviceSettings(WakeWordService.this,update)',wake)
        self.assertIn('applyDeviceSettings(AudioService.this,device)',audio)
        self.assertIn('applyExtraSettings(ctx,dev)',settings)
        self.assertIn('WakePilotSettings.readFull(this)',audio)
        self.assertIn('camera_lens',camera)
        self.assertIn('"followup_wait_ms":',socket)
        self.assertIn('"tablet_name":',socket)
        self.assertNotIn('"camera_on_connect":',socket)
        self.assertNotIn('"secret":',socket)

if __name__=="__main__":unittest.main()
