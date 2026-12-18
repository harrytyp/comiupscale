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
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(ROOT, "tests", "data", "hd_versions_fixture.json")
GENERATED_CATALOG_PATH = os.path.join(ROOT, "hd_versions.json")
RELEASES_FIXTURE_PATH = os.path.join(ROOT, "tests", "data", "github_releases_fixture.json")
ASSETS_MANIFEST_FIXTURE_PATH = os.path.join(ROOT, "tests", "data", "assets_manifest_fixture.txt")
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
        if "assets" in version:
            assets = version["assets"]
            test.assertIsInstance(assets, list)
            filenames = []
            for asset in assets:
                test.assertTrue(asset["filename"])
                test.assertNotIn("/", asset["filename"])
                test.assertTrue(asset["url"].startswith(("https://", "http://")))
                test.assertIsInstance(asset["size"], int)
                test.assertGreater(asset["size"], 0)
                test.assertRegex(asset["sha256"], SHA_RE)
                test.assertIsInstance(asset["components"], list)
                test.assertTrue(all(isinstance(c, str) and c for c in asset["components"]))
                test.assertIn(asset["usage"], ("recipe", "optional"))
                test.assertIsInstance(asset["optional"], bool)
                test.assertEqual(asset["optional"], asset["usage"] == "optional")
                filenames.append(asset["filename"])
            test.assertEqual(filenames, sorted(filenames))


def run_generator_command(
    releases_path,
    output_path,
    engine_output=None,
    recipe_path=RECIPE_PATH,
    strict=False,
    assets_manifest_path=None,
    generator_path=GENERATOR_PATH,
    use_default_assets_manifest=False,
):
    command = [
        sys.executable,
        generator_path,
        "--releases",
        releases_path,
        "--recipe",
        recipe_path,
        "--output",
        output_path,
    ]
    if engine_output is not None:
        command.extend(["--engine-output", engine_output])
    if assets_manifest_path is not None:
        command.extend(["--assets-manifest", assets_manifest_path])
    elif not use_default_assets_manifest:
        with tempfile.TemporaryDirectory() as manifest_tmp:
            empty_manifest = os.path.join(manifest_tmp, "empty_assets_manifest.txt")
            with open(empty_manifest, "w", encoding="utf-8") as fh:
                fh.write("# empty manifest for tests without asset entries\n")
            command.extend(["--assets-manifest", empty_manifest])
            if strict:
                command.append("--strict")
            return subprocess.run(command, capture_output=True, text=True)
    if strict:
        command.append("--strict")
    return subprocess.run(command, capture_output=True, text=True)


def run_generator(releases_path, output_path):
    result = run_generator_command(releases_path, output_path)
    result.check_returncode()
    return load_catalog(output_path)


def stage_generator_with_default_manifest(root, manifest_text=None):
    scripts = os.path.join(root, "scripts")
    os.makedirs(scripts, exist_ok=True)
    generator_path = os.path.join(scripts, "generate_release_catalog.py")
    shutil.copyfile(GENERATOR_PATH, generator_path)
    manifest_path = os.path.join(scripts, "assets_manifest.txt")
    if manifest_text is not None:
        with open(manifest_path, "w", encoding="utf-8") as fh:
            fh.write(manifest_text)
    return generator_path, manifest_path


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

    def test_assets_manifest_matching_fixture_row_adds_no_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = os.path.join(tmp, "hd_versions.json")
            engine_output = os.path.join(tmp, "engine_versions.json")
            baseline = run_generator_command(
                RELEASES_FIXTURE_PATH, output, engine_output
            )
            self.assertEqual(baseline.returncode, 0, baseline.stderr)
            baseline_catalog = load_catalog(output)
            baseline_warnings = baseline.stderr

            with_manifest = run_generator_command(
                RELEASES_FIXTURE_PATH,
                output,
                engine_output,
                assets_manifest_path=ASSETS_MANIFEST_FIXTURE_PATH,
            )
            self.assertEqual(with_manifest.returncode, 0, with_manifest.stderr)
            with_manifest_catalog = load_catalog(output)
            normalized = json.loads(json.dumps(with_manifest_catalog))
            for version in normalized["versions"]:
                for asset in version.get("assets", []):
                    asset["components"] = []
            self.assertEqual(normalized, baseline_catalog)
            self.assertEqual(with_manifest.stderr, baseline_warnings)
            self.assertNotIn("assets_manifest", with_manifest.stderr)
            by_version = {v["version"]: v for v in with_manifest_catalog["versions"]}
            self.assertTrue(by_version["1.0.8"]["complete"])
            by_baseline = {v["version"]: v for v in baseline_catalog["versions"]}
            manifest_asset = next(
                a for a in by_version["1.0.8"]["assets"]
                if a["filename"] == "hd_patch_v1.0.8.zip"
            )
            baseline_asset = next(
                a for a in by_baseline["1.0.8"]["assets"]
                if a["filename"] == "hd_patch_v1.0.8.zip"
            )
            self.assertEqual(manifest_asset["components"], ["backgrounds", "objects"])
            self.assertEqual(baseline_asset["components"], [])

    def test_assets_manifest_mismatch_and_missing_release_mark_incomplete(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest_path = os.path.join(tmp, "assets_manifest.txt")
            with open(manifest_path, "w", encoding="utf-8") as fh:
                fh.write("# fixture\n")
                fh.write(
                    "hd_assets_v1.0.10|hd_assets_v1.0.10.zip|"
                    "https://github.com/harrytyp/comiupscale/releases/download/"
                    "hd_assets_v1.0.10/hd_assets_v1.0.10.zip|999|backgrounds,objects\n"
                )
                fh.write(
                    "hd_assets_v1.0.7|hd_assets_part1.zip|"
                    "https://github.com/harrytyp/comiupscale/releases/download/"
                    "hd_assets_v1.0.7/hd_assets_part1.zip|922376621|backgrounds,objects\n"
                )
            output = os.path.join(tmp, "hd_versions.json")
            engine_output = os.path.join(tmp, "engine_versions.json")
            result = run_generator_command(
                RELEASES_FIXTURE_PATH,
                output,
                engine_output,
                assets_manifest_path=manifest_path,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            by_version = {v["version"]: v for v in load_catalog(output)["versions"]}
            self.assertFalse(by_version["1.0.10"]["complete"])
            self.assertFalse(by_version["1.0.7"]["complete"])
            self.assertTrue(by_version["1.0.9"]["complete"])
            self.assertIn("1.0.10", result.stderr)
            self.assertIn("hd_assets_v1.0.10.zip", result.stderr)
            self.assertIn("size mismatch", result.stderr)
            self.assertIn("1.0.7", result.stderr)
            self.assertIn("hd_assets_part1.zip", result.stderr)
            self.assertIn("release hd_assets_v1.0.7 is missing", result.stderr)

            strict_result = run_generator_command(
                RELEASES_FIXTURE_PATH,
                output,
                engine_output,
                assets_manifest_path=manifest_path,
                strict=True,
            )
            self.assertEqual(strict_result.returncode, 1)

    def test_version_assets_lists_names_sizes_sha_usage_and_components(self):
        base_url = "https://github.com/harrytyp/comiupscale/releases/download/hd_assets_v1.0.9/"
        with tempfile.TemporaryDirectory() as tmp:
            manifest_path = os.path.join(tmp, "assets_manifest.txt")
            with open(manifest_path, "w", encoding="utf-8") as fh:
                fh.write("# fixture\n")
                fh.write(
                    "hd_assets_v1.0.9|hd_patch_v1.0.9.zip|"
                    + base_url + "hd_patch_v1.0.9.zip|31416497|backgrounds,objects\n"
                )
                fh.write(
                    "hd_assets_v1.0.9|hd_assets_part2.zip|"
                    + base_url + "hd_assets_part2.zip|1475696390|costumes\n"
                )
            output = os.path.join(tmp, "hd_versions.json")
            engine_output = os.path.join(tmp, "engine_versions.json")
            result = run_generator_command(
                RELEASES_FIXTURE_PATH,
                output,
                engine_output,
                assets_manifest_path=manifest_path,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("assets_manifest", result.stderr)
            by_version = {v["version"]: v for v in load_catalog(output)["versions"]}
            version = by_version["1.0.9"]
            assets = version["assets"]
            self.assertEqual(
                [a["filename"] for a in assets],
                ["comi-original-assets.zip", "hd_assets_part2.zip", "hd_patch_v1.0.9.zip"],
            )
            by_name = {a["filename"]: a for a in assets}
            comi = by_name["comi-original-assets.zip"]
            self.assertEqual(comi["url"], base_url + "comi-original-assets.zip")
            self.assertEqual(comi["size"], 123456)
            self.assertEqual(comi["sha256"], "3" * 64)
            self.assertEqual(comi["components"], [])
            self.assertEqual(comi["usage"], "optional")
            self.assertTrue(comi["optional"])
            part = by_name["hd_assets_part2.zip"]
            self.assertEqual(part["url"], base_url + "hd_assets_part2.zip")
            self.assertEqual(part["size"], 1475696390)
            self.assertEqual(part["sha256"], "2" * 64)
            self.assertEqual(part["components"], ["costumes"])
            self.assertEqual(part["usage"], "optional")
            self.assertTrue(part["optional"])
            patch = by_name["hd_patch_v1.0.9.zip"]
            self.assertEqual(patch["url"], base_url + "hd_patch_v1.0.9.zip")
            self.assertEqual(patch["size"], 31416497)
            self.assertEqual(
                patch["sha256"],
                "2677cabeec353596ced39acb02c4cda7418e1a78ebe602a7d9076a121442ed91",
            )
            self.assertEqual(patch["components"], ["backgrounds", "objects"])
            self.assertEqual(patch["usage"], "recipe")
            self.assertFalse(patch["optional"])
            self.assertEqual(
                [a["filename"] for a in assets if not a["optional"]],
                ["hd_patch_v1.0.9.zip"],
            )
            self.assertTrue(version["complete"])

    def test_version_assets_skip_missing_sha_or_size_with_warning(self):
        base_url = "https://github.com/harrytyp/comiupscale/releases/download/hd_assets_v1.0.9/"
        with open(RELEASES_FIXTURE_PATH, encoding="utf-8") as fh:
            releases = json.load(fh)
        for release in releases:
            if release["tag_name"] == "hd_assets_v1.0.9":
                release["assets"].extend(
                    [
                        {
                            "name": "broken-no-sha.zip",
                            "browser_download_url": base_url + "broken-no-sha.zip",
                            "size": 42,
                        },
                        {
                            "name": "broken-no-size.zip",
                            "browser_download_url": base_url + "broken-no-size.zip",
                            "digest": "sha256:" + "4" * 64,
                        },
                    ]
                )
        with tempfile.TemporaryDirectory() as tmp:
            releases_path = os.path.join(tmp, "releases.json")
            with open(releases_path, "w", encoding="utf-8") as fh:
                json.dump(releases, fh)
            output = os.path.join(tmp, "hd_versions.json")
            engine_output = os.path.join(tmp, "engine_versions.json")
            result = run_generator_command(releases_path, output, engine_output)
            self.assertEqual(result.returncode, 0, result.stderr)
            by_version = {v["version"]: v for v in load_catalog(output)["versions"]}
            version = by_version["1.0.9"]
            names = [a["filename"] for a in version["assets"]]
            self.assertNotIn("broken-no-sha.zip", names)
            self.assertNotIn("broken-no-size.zip", names)
            self.assertEqual(
                names,
                ["comi-original-assets.zip", "hd_assets_part2.zip", "hd_patch_v1.0.9.zip"],
            )
            self.assertTrue(version["complete"])
            self.assertIn(
                "WARN: 1.0.9: release asset broken-no-sha.zip has no sha256 metadata; skipped",
                result.stderr,
            )
            self.assertIn(
                "WARN: 1.0.9: release asset broken-no-size.zip has no positive size; skipped",
                result.stderr,
            )

    def test_default_assets_manifest_is_used_without_flag(self):
        with open(ASSETS_MANIFEST_FIXTURE_PATH, encoding="utf-8") as fh:
            fixture_manifest = fh.read()
        with open(RELEASES_FIXTURE_PATH, encoding="utf-8") as fh:
            releases_text = fh.read()
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "root")
            generator_path, manifest_path = stage_generator_with_default_manifest(
                root, fixture_manifest
            )
            output = os.path.join(tmp, "out", "hd_versions.json")
            engine_output = os.path.join(tmp, "out", "engine_versions.json")
            result = run_generator_command(
                RELEASES_FIXTURE_PATH,
                output,
                engine_output,
                generator_path=generator_path,
                use_default_assets_manifest=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("assets_manifest", result.stderr)
            by_version = {v["version"]: v for v in load_catalog(output)["versions"]}
            asset = next(
                a for a in by_version["1.0.8"]["assets"]
                if a["filename"] == "hd_patch_v1.0.8.zip"
            )
            self.assertEqual(asset["components"], ["backgrounds", "objects"])
            self.assertTrue(by_version["1.0.8"]["complete"])

            with open(manifest_path, "w", encoding="utf-8") as fh:
                fh.write(
                    "hd_assets_v1.0.8|hd_patch_v1.0.8.zip|"
                    "https://github.com/harrytyp/comiupscale/releases/download/"
                    "hd_assets_v1.0.8/hd_patch_v1.0.8.zip|999|backgrounds,objects\n"
                )
            result = run_generator_command(
                RELEASES_FIXTURE_PATH,
                output,
                engine_output,
                generator_path=generator_path,
                use_default_assets_manifest=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("assets_manifest", result.stderr)
            self.assertIn(manifest_path, result.stderr)
            self.assertIn("size mismatch", result.stderr)
            self.assertIn("hd_patch_v1.0.8.zip", result.stderr)
            by_version = {v["version"]: v for v in load_catalog(output)["versions"]}
            self.assertFalse(by_version["1.0.8"]["complete"])
            self.assertTrue(by_version["1.0.9"]["complete"])

            with open(manifest_path, "w", encoding="utf-8") as fh:
                fh.write(fixture_manifest)
            releases = json.loads(releases_text)
            for release in releases:
                if release["tag_name"] == "hd_assets_v1.0.8":
                    release["assets"][0]["digest"] = "sha256:" + "0" * 64
            broken_releases = os.path.join(tmp, "broken_releases.json")
            with open(broken_releases, "w", encoding="utf-8") as fh:
                json.dump(releases, fh)
            result = run_generator_command(
                broken_releases,
                output,
                engine_output,
                generator_path=generator_path,
                use_default_assets_manifest=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("sha256 mismatch", result.stderr)
            by_version = {v["version"]: v for v in load_catalog(output)["versions"]}
            self.assertFalse(by_version["1.0.8"]["complete"])

            explicit_manifest = os.path.join(tmp, "explicit_assets_manifest.txt")
            with open(explicit_manifest, "w", encoding="utf-8") as fh:
                fh.write(fixture_manifest)
            with open(manifest_path, "w", encoding="utf-8") as fh:
                fh.write(
                    "hd_assets_v1.0.8|hd_patch_v1.0.8.zip|"
                    "https://github.com/harrytyp/comiupscale/releases/download/"
                    "hd_assets_v1.0.8/hd_patch_v1.0.8.zip|999|backgrounds,objects\n"
                )
            result = run_generator_command(
                RELEASES_FIXTURE_PATH,
                output,
                engine_output,
                assets_manifest_path=explicit_manifest,
                generator_path=generator_path,
                use_default_assets_manifest=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("assets_manifest", result.stderr)
            by_version = {v["version"]: v for v in load_catalog(output)["versions"]}
            self.assertTrue(by_version["1.0.8"]["complete"])

    def test_missing_default_assets_manifest_does_not_abort(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "root")
            generator_path, manifest_path = stage_generator_with_default_manifest(root)
            self.assertFalse(os.path.exists(manifest_path))
            output = os.path.join(tmp, "out", "hd_versions.json")
            engine_output = os.path.join(tmp, "out", "engine_versions.json")
            result = run_generator_command(
                RELEASES_FIXTURE_PATH,
                output,
                engine_output,
                generator_path=generator_path,
                use_default_assets_manifest=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("assets_manifest", result.stderr)
            generated = load_catalog(output)
            validate_catalog_shape(self, generated)
            self.assertEqual(generated, load_catalog(CATALOG_PATH))
            by_version = {v["version"]: v for v in generated["versions"]}
            self.assertNotIn("1.0.4", by_version)
            self.assertNotIn("1.0.7", by_version)
            self.assertTrue(os.path.exists(engine_output))

    def test_engine_catalog_from_release_fixture_keeps_three_releases(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = os.path.join(tmp, "hd_versions.json")
            engine_output = os.path.join(tmp, "engine_versions.json")
            result = run_generator_command(RELEASES_FIXTURE_PATH, output, engine_output)
            self.assertEqual(result.returncode, 0, result.stderr)
            hd = load_catalog(output)
            self.assertEqual(hd, load_catalog(CATALOG_PATH))
            self.assertEqual(len(hd["versions"]), 4)
            engine = load_catalog(engine_output)
            self.assertEqual(engine["schema"], 1)
            versions = [release["version"] for release in engine["releases"]]
            self.assertEqual(versions, ["v0.0.3", "v0.0.2", "v0.0.1"])
            for release in engine["releases"]:
                self.assertEqual(release["tag"], release["version"])
                self.assertRegex(release["date"], DATE_RE)
                self.assertTrue(release["notes_url"].startswith(("https://", "http://")))
                self.assertEqual(release["assets"], {})

    def test_engine_catalog_maps_engine_assets_to_platforms(self):
        sha_linux = "a" * 64
        sha_macos = "b" * 64
        sha_windows = "c" * 64
        releases = [
            {
                "tag_name": "v0.0.2",
                "published_at": "2026-11-25T10:00:00Z",
                "html_url": "https://github.com/harrytyp/comiupscale/releases/tag/v0.0.2",
                "assets": [
                    {
                        "name": "comi-hd-engine-linux-x64.zip",
                        "browser_download_url": "https://example.invalid/engine/linux-x64.zip",
                        "size": 111,
                        "digest": "sha256:" + sha_linux,
                    },
                    {
                        "name": "comi-hd-engine-macos-arm64.zip",
                        "url": "https://example.invalid/engine/macos-arm64.zip",
                        "size": 222,
                        "sha256": sha_macos,
                    },
                    {
                        "name": "comi-hd-engine-windows-x64.zip",
                        "browser_download_url": "https://example.invalid/engine/windows-x64.zip",
                        "size": 333,
                        "digest": "sha256:" + sha_windows.upper(),
                    },
                ],
            },
            {
                "tag_name": "v0.0.1",
                "published_at": "2026-11-24T10:00:00Z",
                "html_url": "https://github.com/harrytyp/comiupscale/releases/tag/v0.0.1",
                "assets": [],
            },
        ]
        with tempfile.TemporaryDirectory() as tmp:
            empty_recipe = os.path.join(tmp, "empty_recipe.txt")
            with open(empty_recipe, "w", encoding="utf-8") as fh:
                fh.write("")
            releases_path = os.path.join(tmp, "engine_releases.json")
            with open(releases_path, "w", encoding="utf-8") as fh:
                json.dump(releases, fh)
            output = os.path.join(tmp, "hd.json")
            engine_output = os.path.join(tmp, "engine.json")
            result = run_generator_command(
                releases_path, output, engine_output, recipe_path=empty_recipe
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            engine = load_catalog(engine_output)
            self.assertEqual(engine["schema"], 1)
            self.assertEqual([r["version"] for r in engine["releases"]], ["v0.0.2", "v0.0.1"])
            by_version = {r["version"]: r for r in engine["releases"]}
            newer = by_version["v0.0.2"]
            self.assertEqual(newer["tag"], "v0.0.2")
            self.assertEqual(newer["date"], "2026-11-25")
            self.assertEqual(
                newer["notes_url"],
                "https://github.com/harrytyp/comiupscale/releases/tag/v0.0.2",
            )
            self.assertEqual(
                newer["assets"]["linux"],
                {
                    "url": "https://example.invalid/engine/linux-x64.zip",
                    "size": 111,
                    "sha256": sha_linux,
                    "files": [],
                },
            )
            self.assertEqual(
                newer["assets"]["macos"],
                {
                    "url": "https://example.invalid/engine/macos-arm64.zip",
                    "size": 222,
                    "sha256": sha_macos,
                    "files": [],
                },
            )
            self.assertEqual(
                newer["assets"]["windows"],
                {
                    "url": "https://example.invalid/engine/windows-x64.zip",
                    "size": 333,
                    "sha256": sha_windows,
                    "files": [],
                },
            )
            self.assertEqual(by_version["v0.0.1"]["assets"], {})

    def test_engine_catalog_missing_sha_or_size_warns_and_strict_fails(self):
        releases = [
            {
                "tag_name": "v0.0.3",
                "published_at": "2026-11-26T10:00:00Z",
                "html_url": "https://github.com/harrytyp/comiupscale/releases/tag/v0.0.3",
                "assets": [
                    {
                        "name": "comi-hd-engine-linux-x64.zip",
                        "browser_download_url": "https://example.invalid/engine/linux-x64.zip",
                        "size": 10,
                        "digest": "sha256:" + "d" * 64,
                    },
                    {
                        "name": "comi-hd-engine-macos-arm64.zip",
                        "browser_download_url": "https://example.invalid/engine/macos-arm64.zip",
                        "size": 20,
                    },
                    {
                        "name": "comi-hd-engine-windows-x64.zip",
                        "browser_download_url": "https://example.invalid/engine/windows-x64.zip",
                        "digest": "sha256:" + "e" * 64,
                    },
                ],
            }
        ]
        with tempfile.TemporaryDirectory() as tmp:
            empty_recipe = os.path.join(tmp, "empty_recipe.txt")
            with open(empty_recipe, "w", encoding="utf-8") as fh:
                fh.write("")
            releases_path = os.path.join(tmp, "engine_releases.json")
            with open(releases_path, "w", encoding="utf-8") as fh:
                json.dump(releases, fh)
            output = os.path.join(tmp, "hd.json")
            engine_output = os.path.join(tmp, "engine.json")
            result = run_generator_command(
                releases_path, output, engine_output, recipe_path=empty_recipe
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("WARN: v0.0.3: engine asset comi-hd-engine-macos-arm64.zip has no sha256 metadata", result.stderr)
            self.assertIn("WARN: v0.0.3: engine asset comi-hd-engine-windows-x64.zip has no positive size", result.stderr)
            engine = load_catalog(engine_output)
            self.assertEqual(list(engine["releases"][0]["assets"]), ["linux"])

            strict_result = run_generator_command(
                releases_path, output, engine_output, recipe_path=empty_recipe, strict=True
            )
            self.assertEqual(strict_result.returncode, 1)
            self.assertIn("WARN: v0.0.3: engine asset comi-hd-engine-macos-arm64.zip has no sha256 metadata", strict_result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
