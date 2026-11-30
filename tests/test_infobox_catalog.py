"""Presentation template metadata must never merge Ambient and Dashboard renderers."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "infoboxes"
ALLOWED_FIELDS = {"title", "duration_seconds", "show_secondary"}


class InfoboxCatalogTests(unittest.TestCase):
    def test_catalog_lists_existing_separate_renderers(self):
        catalog = json.loads((ROOT / "template_catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(catalog["schema_version"], 1)
        self.assertEqual({row["id"] for row in catalog["templates"]},
                         {"standard", "switch", "heating", "camera", "waste"})
        for row in catalog["templates"]:
            with self.subTest(template=row["id"]):
                self.assertRegex(row["id"], r"^[a-z][a-z0-9_]+$")
                self.assertTrue(set(row["editable_fields"]) <= ALLOWED_FIELDS)
                for mode in ("dashboard", "ambient"):
                    path = row[mode]
                    self.assertTrue(path.startswith(mode + "/"))
                    self.assertTrue(re.fullmatch(r"[a-z-]+/[a-z-]+\.js", path))
                    self.assertTrue((ROOT / path).is_file())


if __name__ == "__main__":
    unittest.main()
