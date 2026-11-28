"""Keep the ambient and regular dashboard renderers independently modular."""
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
BOX = ROOT/"infoboxes"
TYPES = ("switch-status.js", "heating-oil.js", "standard.js", "camera.js")


class InfoboxAssets(unittest.TestCase):
    def test_separate_modes_and_registries(self):
        for mode in ("ambient", "dashboard"):
            folder = BOX/mode
            self.assertTrue((folder/"index.js").is_file())
            registry = (folder/"index.js").read_text()
            for name in TYPES:
                self.assertTrue((folder/name).is_file(), f"{mode}/{name}")
                if mode == "ambient" and name == "camera.js":
                    # Ambient camera preview is a standalone subcomponent
                    # loaded by ambient/standard.js, not a top-level card.
                    standard = (folder/"standard.js").read_text()
                    self.assertIn("./camera.js", standard)
                else:
                    self.assertIn("./"+name, registry)
        self.assertFalse((BOX/"index.js").exists())
        self.assertFalse((BOX/"switch-status.js").exists())
        self.assertFalse((ROOT/"infoboxen").exists())
        self.assertNotEqual((BOX/"ambient"/"switch-status.js").read_bytes(),
                            (BOX/"dashboard"/"switch-status.js").read_bytes())
        self.assertNotEqual((BOX/"ambient"/"heating-oil.js").read_bytes(),
                            (BOX/"dashboard"/"heating-oil.js").read_bytes())
        # The dashboard camera module must not import the old shared visual.
        dashboard_camera=(BOX/"dashboard"/"camera.js").read_text()
        self.assertNotIn("ring-camera-preview.js",dashboard_camera)
        self.assertIn("mountDashboardCamera",dashboard_camera)
        for mode in ("ambient", "dashboard"):
            self.assertNotIn("sensor.heizol_shelly_",
                             (BOX/mode/"heating-oil.js").read_text())

    @unittest.skipUnless(shutil.which("node"), "Node.js not installed")
    def test_js_module_syntax(self):
        for mode in ("ambient", "dashboard"):
            for name in ("index.js", *TYPES):
                source = (BOX/mode/name).read_text()
                with self.subTest(mode=mode,name=name):
                    run = subprocess.run(
                        ["node", "--input-type=module", "--check"],
                        input=source, text=True, capture_output=True)
                    self.assertEqual(run.returncode, 0, run.stderr)


if __name__=="__main__":
    unittest.main()
