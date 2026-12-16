#!/usr/bin/env python3
"""Form- und Konsistenztest fuer Katalog und Rezept (stdlib unittest, offline).

Geprueft werden die Fixture-Katalogdatei `tests/data/hd_versions_fixture.json`
und die Rezepttabelle `scripts/patches_manifest.txt`. Der Produktionskatalog
`hd_versions.json` wird erst mit Task 5.4 / `scripts/generate_release_catalog.py`
erzeugt; bis dahin bleibt das Format hier und in
`launcher/src/services/catalog.rs` festgelegt.

Aufruf: python3 tests/test_release_catalog.py
"""
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(ROOT, "tests", "data", "hd_versions_fixture.json")
RECIPE_PATH = os.path.join(ROOT, "scripts", "patches_manifest.txt")

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VERSION_RE = re.compile(r"^\d+(?:\.\d+)+$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")


def parse_recipe(path):
    entries = []
    with open(path, encoding="utf-8") as fh:
        for number, raw in enumerate(fh, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = [part.strip() for part in line.split("|")]
            if len(parts) != 5:
                raise ValueError(f"line {number}: expected 5 fields")
            version, filename, url, size_text, sha = parts
            entries.append(
                {
                    "line": number,
                    "version": version,
                    "filename": filename,
                    "url": url,
                    "size": int(size_text),
                    "sha256": sha,
                }
            )
    return entries


def load_catalog(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


class ReleaseCatalogTest(unittest.TestCase):
    def test_recipe_manifest_shape_and_consistency(self):
        entries = parse_recipe(RECIPE_PATH)
        self.assertTrue(entries, "recipe manifest is empty")
        seen = set()
        for entry in entries:
            tag = entry["version"]
            self.assertTrue(tag.startswith("hd_assets_v"), tag)
            self.assertRegex(tag, r"^hd_assets_v\d+(?:\.\d+)+$")
            self.assertNotIn(tag, seen, f"duplicate recipe tag {tag}")
            seen.add(tag)
            filename = entry["filename"]
            self.assertTrue(filename)
            self.assertNotIn("/", filename)
            self.assertNotIn("\\", filename)
            self.assertNotIn(filename, (".", ".."))
            self.assertTrue(entry["url"].startswith(("https://", "http://")))
            self.assertIn(f"/releases/download/{tag}/{filename}", entry["url"])
            self.assertGreater(entry["size"], 0)
            self.assertRegex(entry["sha256"], SHA_RE)

    def test_fixture_catalog_shape(self):
        catalog = load_catalog(CATALOG_PATH)
        self.assertEqual(catalog.get("schema"), 1)
        versions = catalog.get("versions")
        self.assertIsInstance(versions, list)
        self.assertTrue(versions)
        seen = set()
        for version in versions:
            v = version["version"]
            self.assertRegex(v, VERSION_RE)
            self.assertNotIn(v, seen, f"duplicate catalog version {v}")
            seen.add(v)
            self.assertEqual(version["tag"], f"hd_assets_v{v}")
            self.assertRegex(version["date"], DATE_RE)
            self.assertTrue(version["notes_url"].startswith(("https://", "http://")))
            self.assertIsInstance(version["components"], list)
            self.assertTrue(version["components"])
            self.assertTrue(all(isinstance(c, str) and c for c in version["components"]))
            self.assertIsInstance(version["size"], int)
            self.assertGreater(version["size"], 0)
            self.assertIsInstance(version["complete"], bool)
            self.assertIsInstance(version["recipe"], list)
            if version["complete"]:
                self.assertTrue(version["recipe"])
                self.assertEqual(version["recipe"][0]["kind"], "base")
                self.assertEqual(
                    sum(1 for p in version["recipe"] if p["kind"] == "base"), 1
                )
            for package in version["recipe"]:
                self.assertIn(package["kind"], ("base", "patch"))
                if package["kind"] == "patch":
                    self.assertTrue(package.get("patch_from"))
                self.assertTrue(package["id"])
                self.assertTrue(package["filename"])
                self.assertNotIn("/", package["filename"])
                self.assertTrue(package["url"].startswith(("https://", "http://")))
                self.assertIsInstance(package["size"], int)
                self.assertGreater(package["size"], 0)
                self.assertRegex(package["sha256"], SHA_RE)

    def test_catalog_matches_recipe_manifest(self):
        catalog = load_catalog(CATALOG_PATH)
        manifest = {entry["version"]: entry for entry in parse_recipe(RECIPE_PATH)}
        referenced = set()
        for version in catalog["versions"]:
            for package in version["recipe"]:
                tag = package["id"]
                if tag not in manifest:
                    continue
                referenced.add(tag)
                entry = manifest[tag]
                self.assertEqual(package["filename"], entry["filename"])
                self.assertEqual(package["url"], entry["url"])
                self.assertEqual(package["size"], entry["size"])
                self.assertEqual(package["sha256"], entry["sha256"])
        self.assertEqual(
            referenced,
            set(manifest),
            "recipe manifest contains packages not referenced by the catalog",
        )

    def test_incomplete_version_is_visible_but_not_selectable(self):
        catalog = load_catalog(CATALOG_PATH)
        incomplete = [v for v in catalog["versions"] if not v["complete"]]
        self.assertTrue(incomplete, "fixture needs an incomplete version")
        for version in incomplete:
            self.assertFalse(version["complete"])
            self.assertFalse(
                version["complete"]
                and version["recipe"]
                and any(p["kind"] == "base" for p in version["recipe"])
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
