#!/usr/bin/env python3
"""Selbsttest fuer scripts/asset_manifest.py (stdlib unittest, kein pytest noetig).

Aufruf:  python3 tests/test_asset_manifest.py
Laeuft mit System-python3 wie mit venv/bin/python3, braucht nur die stdlib.
Die echten Assets und docs/asset-manifest.txt werden nie beruehrt.
"""
import contextlib
import hashlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import asset_manifest  # noqa: E402


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


class AssetManifestTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def _write(self, base, rel, data):
        full = os.path.join(base, *rel.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(data)
        return full

    def _run_main(self, hd, manifest, argv):
        out = io.StringIO()
        with mock.patch.object(asset_manifest, "HD", hd), \
                mock.patch.object(asset_manifest, "MANIFEST", manifest), \
                mock.patch.object(sys, "argv", argv), \
                contextlib.redirect_stdout(out):
            rc = asset_manifest.main()
        return rc, out.getvalue()

    def test_sha256_known_vector(self):
        path = self._write(self.tmp, "abc.bin", b"abc")
        self.assertEqual(
            asset_manifest.sha256(path),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )

    def test_walk_only_files_nested_and_sorted(self):
        hd = os.path.join(self.tmp, "hd")
        self._write(hd, "z.bin", b"z")
        self._write(hd, "a.bin", b"a")
        self._write(hd, "sub/b.bin", b"b")
        self._write(hd, "sub/a.bin", b"a")
        self._write(hd, "sub/deep/c.bin", b"c")
        os.makedirs(os.path.join(hd, "empty_dir"))

        with mock.patch.object(asset_manifest, "HD", hd):
            entries = list(asset_manifest.walk())

        rels = [rel for rel, _full in entries]
        self.assertEqual(
            sorted(rels),
            ["a.bin", "sub/a.bin", "sub/b.bin", "sub/deep/c.bin", "z.bin"],
        )
        self.assertNotIn("empty_dir", rels)
        self.assertNotIn("sub", rels)
        for rel, full in entries:
            self.assertNotIn("\\", rel)
            self.assertTrue(os.path.isfile(full))
            self.assertEqual(os.path.join(hd, *rel.split("/")), full)
        self.assertEqual(
            [rel for rel, _full in entries if rel.startswith("sub/") and rel.count("/") == 1],
            ["sub/a.bin", "sub/b.bin"],
        )

    def test_main_writes_sorted_manifest_with_header(self):
        hd = os.path.join(self.tmp, "hd")
        manifest = os.path.join(self.tmp, "asset-manifest.txt")
        self._write(hd, "z.bin", b"z-data")
        self._write(hd, "a.bin", b"abc")
        self._write(hd, "sub/b.bin", b"bb")

        rc, out = self._run_main(hd, manifest, ["asset_manifest.py"])

        self.assertEqual(rc, 0)
        self.assertIn("3 Dateien", out)
        with open(manifest, encoding="utf-8") as f:
            lines = f.read().splitlines()
        self.assertEqual(lines[0], "# Pfad\tGroesse\tSHA-256  (release/linux/hd)")
        self.assertEqual(
            lines[1:],
            [
                "a.bin\t3\t" + sha256_bytes(b"abc"),
                "sub/b.bin\t2\t" + sha256_bytes(b"bb"),
                "z.bin\t6\t" + sha256_bytes(b"z-data"),
            ],
        )

    def test_check_matching_manifest_returns_0(self):
        hd = os.path.join(self.tmp, "hd")
        manifest = os.path.join(self.tmp, "asset-manifest.txt")
        self._write(hd, "a.bin", b"abc")
        self._write(hd, "sub/b.bin", b"bb")
        self._run_main(hd, manifest, ["asset_manifest.py"])

        rc, out = self._run_main(hd, manifest, ["asset_manifest.py", "--check"])

        self.assertEqual(rc, 0)
        self.assertIn("Dateien: 2 erwartet, 2 vorhanden", out)
        self.assertIn("fehlt: 0, neu: 0, abweichend: 0", out)

    def test_check_additional_file_returns_1_and_reports_new(self):
        hd = os.path.join(self.tmp, "hd")
        manifest = os.path.join(self.tmp, "asset-manifest.txt")
        self._write(hd, "a.bin", b"abc")
        self._run_main(hd, manifest, ["asset_manifest.py"])
        self._write(hd, "extra.bin", b"x")

        rc, out = self._run_main(hd, manifest, ["asset_manifest.py", "--check"])

        self.assertEqual(rc, 1)
        self.assertIn("Dateien: 1 erwartet, 2 vorhanden", out)
        self.assertIn("fehlt: 0, neu: 1, abweichend: 0", out)
        self.assertIn("neu: extra.bin", out)

    def test_check_missing_file_returns_1_and_reports_missing(self):
        hd = os.path.join(self.tmp, "hd")
        manifest = os.path.join(self.tmp, "asset-manifest.txt")
        self._write(hd, "a.bin", b"abc")
        self._write(hd, "b.bin", b"bb")
        self._run_main(hd, manifest, ["asset_manifest.py"])
        os.remove(os.path.join(hd, "b.bin"))

        rc, out = self._run_main(hd, manifest, ["asset_manifest.py", "--check"])

        self.assertEqual(rc, 1)
        self.assertIn("Dateien: 2 erwartet, 1 vorhanden", out)
        self.assertIn("fehlt: 1, neu: 0, abweichend: 0", out)
        self.assertIn("fehlt: b.bin", out)

    def test_check_changed_content_same_size_returns_1_and_reports_changed(self):
        hd = os.path.join(self.tmp, "hd")
        manifest = os.path.join(self.tmp, "asset-manifest.txt")
        self._write(hd, "a.bin", b"abc")
        self._run_main(hd, manifest, ["asset_manifest.py"])
        self._write(hd, "a.bin", b"abd")

        rc, out = self._run_main(hd, manifest, ["asset_manifest.py", "--check"])

        self.assertEqual(rc, 1)
        self.assertIn("Dateien: 1 erwartet, 1 vorhanden", out)
        self.assertIn("fehlt: 0, neu: 0, abweichend: 1", out)
        self.assertIn("abweichend: a.bin", out)


if __name__ == "__main__":
    unittest.main()
