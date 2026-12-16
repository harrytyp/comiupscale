#!/usr/bin/env python3
"""Form- und Konsistenztest fuer Katalog und Rezept (stdlib unittest, offline).

Geprueft werden die Fixture-Katalogdatei `tests/data/hd_versions_fixture.json`,
der erzeugte Katalog `hd_versions.json`, die Ausgabe von
`scripts/generate_release_catalog.py` gegen einen GitHub-Release-Fixture und die
Rezepttabelle `scripts/patches_manifest.txt`. Das Format ist zusaetzlich in
`launcher/src/services/catalog.rs` festgelegt.

Aufruf: python3 tests/test_release_catalog.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(ROOT, "tests", "data", "hd_versions_fixture.json")
GENERATED_CATALOG_PATH = os.path.join(ROOT, "hd_versions.json")
RELEASES_FIXTURE_PATH = os.path.join(ROOT, "tests", "data", "github_releases_fixture.json")
GENERATOR_PATH = os.path.join(ROOT, "scripts", "generate_release_catalog.py")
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


def validate_catalog_shape(test, catalog):
    test.assertEqual(catalog.get("schema"), 1)
    versions = catalog.get("versions")
    test.assertIsInstance(versions, list)
    test.assertTrue(versions)
    seen = set()
    for version in versions:
        v = version["version"]
        test.assertRegex(v, VERSION_RE)
        test.assertNotIn(v, seen, f"duplicate catalog version {v}")
        seen.add(v)
        test.assertEqual(version["tag"], f"hd_assets_v{v}")
        test.assertRegex(version["date"], DATE_RE)
        test.assertTrue(version["notes_url"].startswith(("https://", "http://")))
        test.assertIsInstance(version["components"], list)
        test.assertTrue(version["components"])
        test.assertTrue(all(isinstance(c, str) and c for c in version["components"]))
        test.assertIsInstance(version["size"], int)
        test.assertGreater(version["size"], 0)
        test.assertIsInstance(version["complete"], bool)
        test.assertIsInstance(version["recipe"], list)
        if version["complete"]:
            test.assertTrue(version["recipe"])
            test.assertEqual(version["recipe"][0]["kind"], "base")
            test.assertEqual(
                sum(1 for p in version["recipe"] if p["kind"] == "base"), 1
            )
        for package in version["recipe"]:
            test.assertIn(package["kind"], ("base", "patch"))
            if package["kind"] == "patch":
                test.assertTrue(package.get("patch_from"))
            test.assertTrue(package["id"])
            test.assertTrue(package["filename"])
            test.assertNotIn("/", package["filename"])
            test.assertTrue(package["url"].startswith(("https://", "http://")))
            test.assertIsInstance(package["size"], int)
            test.assertGreater(package["size"], 0)
            test.assertRegex(package["sha256"], SHA_RE)


def run_generator(releases_path, output_path):
    subprocess.run(
        [
            sys.executable,
            GENERATOR_PATH,
            "--releases",
            releases_path,
            "--recipe",
            RECIPE_PATH,
            "--output",
            output_path,
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return load_catalog(output_path)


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
        validate_catalog_shape(self, catalog)
        validate_catalog_shape(self, load_catalog(GENERATED_CATALOG_PATH))
        generated_versions = {v["version"]: v for v in load_catalog(GENERATED_CATALOG_PATH)["versions"]}
        for version in catalog["versions"]:
            self.assertIn(version["version"], generated_versions)
            self.assertEqual(version["complete"], generated_versions[version["version"]]["complete"])
            self.assertEqual(
                [p["id"] for p in version["recipe"]],
                [p["id"] for p in generated_versions[version["version"]]["recipe"][: len(version["recipe"])]],
            )

        with tempfile.TemporaryDirectory() as tmp:
            generated = run_generator(RELEASES_FIXTURE_PATH, os.path.join(tmp, "hd_versions.json"))
            validate_catalog_shape(self, generated)
            self.assertEqual(generated, catalog)

            broken_path = os.path.join(tmp, "releases_broken.json")
            with open(RELEASES_FIXTURE_PATH, encoding="utf-8") as fh:
                releases = json.load(fh)
            for release in releases:
                if release["tag_name"] == "hd_assets_v1.0.10":
                    release["assets"][0]["digest"] = "sha256:" + "0" * 64
            with open(broken_path, "w", encoding="utf-8") as fh:
                json.dump(releases, fh)
            broken = run_generator(broken_path, os.path.join(tmp, "broken.json"))
            validate_catalog_shape(self, broken)
            by_version = {v["version"]: v for v in broken["versions"]}
            self.assertFalse(by_version["1.0.10"]["complete"])
            self.assertTrue(by_version["1.0.9"]["complete"])
            self.assertFalse(by_version["1.0.6"]["complete"])

    def test_catalog_matches_recipe_manifest(self):
        manifest = {entry["version"]: entry for entry in parse_recipe(RECIPE_PATH)}
        for path in (CATALOG_PATH, GENERATED_CATALOG_PATH):
            catalog = load_catalog(path)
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
                f"recipe manifest contains packages not referenced by {os.path.basename(path)}",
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
