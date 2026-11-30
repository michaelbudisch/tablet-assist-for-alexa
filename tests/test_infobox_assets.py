"""Keep the ambient and regular dashboard renderers independently modular."""
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
BOX = ROOT/"infoboxes"
TYPES = ("switch-status.js", "heating-oil.js", "standard.js", "camera.js", "waste.js")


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
        theme = (BOX/"dashboard"/"theme.js").read_text()
        self.assertIn("applyDashboardInfoboxTheme", theme)
        self.assertIn("--tafa-ib-surface", theme)
        for filename in ("switch-status.js", "heating-oil.js", "camera.js", "waste.js"):
            module = (BOX/"dashboard"/filename).read_text()
            self.assertIn("var(--tafa-ib-", module)
            self.assertNotIn("var(--card-background-color", module)
            self.assertNotIn("var(--primary-color", module)
        # The dashboard camera module must not import the old shared visual.
        dashboard_camera=(BOX/"dashboard"/"camera.js").read_text()
        self.assertNotIn("ring-camera-preview.js",dashboard_camera)
        self.assertIn("mountDashboardCamera",dashboard_camera)
        for mode in ("ambient", "dashboard"):
            self.assertNotIn("sensor.heizol_shelly_",
                             (BOX/mode/"heating-oil.js").read_text())

    def test_requested_sensor_is_primary_and_secondary_metrics_never_wrap(self):
        # Both standalone renderers keep the queried metric out of the rail.
        for mode in ("ambient", "dashboard"):
            source = (BOX/mode/"standard.js").read_text()
            with self.subTest(mode=mode):
                self.assertIn("const primary=sources.find(", source)
                self.assertIn("key!==topicKey", source)
                self.assertIn("tafa-primary-value", source)
                self.assertIn("tafa-sensor-rail", source)
                self.assertIn("flex-wrap:nowrap", source)
                self.assertIn("overflow-x:auto", source)

        # The integrated voice reply renderer must share the same hierarchy.
        source = (ROOT/"custom_components"/"tablet_assist_for_alexa"/"frontend"/"response_overlay.js").read_text()
        self.assertIn("const primaryKey=metrics.includes(data.topic)?data.topic:null", source)
        # Supplemental readings are present by default, but an explicitly
        # configured profile may hide them without hiding the primary sensor.
        self.assertIn("const extras=data.show_secondary===false?[]:metrics.filter(key=>key!==primaryKey)", source)
        self.assertIn("flex-wrap:nowrap;overflow-x:auto", source)
        self.assertIn("primary-value", source)

    def test_period_intent_primary_and_secondary_sensor_labels(self):
        for mode in ("ambient", "dashboard"):
            source = (BOX/mode/"standard.js").read_text()
            with self.subTest(mode=mode):
                self.assertIn("data.primary_label", source)
                self.assertIn('key==="sensor_secondary"?data.secondary_label', source)
        source=(ROOT/"custom_components"/"tablet_assist_for_alexa"/"frontend"/"response_overlay.js").read_text()
        self.assertIn('topic==="sensor_custom"?["sensor_custom","sensor_secondary"]', source)
        self.assertIn("data.secondary_label", source)
        self.assertIn('topic!=="sensor_custom"&&this.metrics(data.topic).length', source)

    def test_waste_bins_use_live_calendar_dates_and_one_row_per_mode(self):
        # The two presentations share only the date parser and the bin artwork.
        shared = (BOX/"waste-shared.js").read_text()
        for name in ("restmuell", "bioabfall", "papier", "wertstoff"):
            self.assertIn('key:"'+name+'"', shared)
        self.assertIn("binIllustration", shared)
        self.assertIn("Object.keys(state.attributes", shared)
        self.assertIn("nextWaste(items)", shared)
        # No private collection schedule IDs belong in distributed UI sources.
        self.assertNotIn("sensor.waste_collection_schedule_", shared)
        for mode in ("ambient", "dashboard"):
            with self.subTest(mode=mode):
                source = (BOX/mode/"waste.js").read_text()
                self.assertIn("../waste-shared.js", source)
                self.assertIn("binIllustration()", source)
                self.assertIn("nextWaste(items)", source)
                self.assertIn("c.tile.dataset.next", source)
                self.assertIn("flex-wrap:nowrap", source)
                self.assertIn("overflow-x:auto", source)
                self.assertIn("60000", source)

    @unittest.skipUnless(shutil.which("node"), "Node.js not installed")
    def test_js_module_syntax(self):
        for mode in ("ambient", "dashboard"):
            for name in ("index.js", *TYPES, *(("theme.js",) if mode == "dashboard" else ())):
                source = (BOX/mode/name).read_text()
                with self.subTest(mode=mode,name=name):
                    run = subprocess.run(
                        ["node", "--input-type=module", "--check"],
                        input=source, text=True, capture_output=True)
                    self.assertEqual(run.returncode, 0, run.stderr)
        shared = (BOX/"waste-shared.js").read_text()
        run = subprocess.run(["node", "--input-type=module", "--check"],
                             input=shared, text=True, capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)


if __name__=="__main__":
    unittest.main()
