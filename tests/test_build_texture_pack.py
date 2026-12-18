#!/usr/bin/env python3
"""Selbsttest fuer scripts/build_texture_pack.py (stdlib unittest, kein pytest noetig).

Aufruf:  ./venv/bin/python3 tests/test_build_texture_pack.py
Arbeitet ausschliesslich mit Temp-Ordnern und schreibt nicht nach release/, hd/ oder
/opt/data/dist.
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import build_texture_pack as mod  # noqa: E402


class BuildTexturePackTest(unittest.TestCase):
    def setUp(self):
        self.tmp_ctx = tempfile.TemporaryDirectory(prefix="texture-pack-")
        self.tmp = self.tmp_ctx.name
        self.hd_dir = os.path.join(self.tmp, "hd")
        os.makedirs(self.hd_dir, exist_ok=True)
        self.out_zip = os.path.join(self.tmp, "out.zip")

    def tearDown(self):
        self.tmp_ctx.cleanup()

    def make_file(self, rel, data=b"dummy"):
        path = os.path.join(self.hd_dir, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def run_main(self, folders=None):
        argv = ["build_texture_pack.py", "--dir", self.hd_dir, "--out", self.out_zip]
        if folders is not None:
            argv.append("--folders")
            argv.extend(folders)
        out = io.StringIO()
        with mock.patch.object(sys, "argv", argv):
            with contextlib.redirect_stdout(out):
                mod.main()
        return out.getvalue()

    def names(self):
        with zipfile.ZipFile(self.out_zip, "r") as z:
            return z.namelist()

    def make_two_pngs(self):
        self.make_file("objects/b.png", b"b")
        self.make_file("objects/a.png", b"a")

    def test_objects_zip_genau_sortierte_eintraege(self):
        self.make_two_pngs()
        self.run_main(["objects"])
        self.assertEqual(self.names(), ["hd/objects/a.png", "hd/objects/b.png"])

    def test_default_folders_nimmt_objects_und_objects_layers(self):
        self.make_file("objects/a.png", b"a")
        self.make_file("objects_layers/a_layers.png", b"l")
        self.run_main()
        self.assertEqual(
            self.names(),
            ["hd/objects/a.png", "hd/objects_layers/a_layers.png"],
        )

    def test_default_folders_meldet_fehlendes_objects_layers(self):
        self.make_two_pngs()
        out = self.run_main()
        self.assertIn("fehlt: objects_layers", out)
        self.assertEqual(self.names(), ["hd/objects/a.png", "hd/objects/b.png"])

    def test_unterordner_datei_wird_nicht_eingepackt(self):
        self.make_file("objects/a.png", b"a")
        self.make_file("objects/sub/x.png", b"x")
        self.run_main(["objects"])
        self.assertEqual(self.names(), ["hd/objects/a.png"])

    def test_unterordner_selbst_erzeugt_keinen_eintrag(self):
        self.make_file("objects/sub/x.png", b"x")
        self.run_main(["objects"])
        self.assertEqual(self.names(), [])

    def test_nicht_png_direkt_im_ordner_wird_mitgenommen(self):
        self.make_file("objects/a.png", b"a")
        self.make_file("objects/readme.txt", b"text")
        self.run_main(["objects"])
        self.assertEqual(
            self.names(),
            ["hd/objects/a.png", "hd/objects/readme.txt"],
        )

    def test_object_map_json_in_wurzel_wird_eingepackt(self):
        self.make_two_pngs()
        self.make_file("object_map.json", b"{}")
        self.run_main(["objects"])
        self.assertEqual(
            self.names(),
            [
                "hd/objects/a.png",
                "hd/objects/b.png",
                "hd/object_map.json",
            ],
        )

    def test_ohne_object_map_json_fehlt_der_eintrag(self):
        self.make_two_pngs()
        self.run_main(["objects"])
        self.assertNotIn("hd/object_map.json", self.names())

    def test_object_map_json_im_unterordner_zaehlt_nicht(self):
        self.make_two_pngs()
        self.make_file("sub/object_map.json", b"{}")
        self.run_main(["objects"])
        self.assertEqual(self.names(), ["hd/objects/a.png", "hd/objects/b.png"])

    def test_eintraege_sind_zlib_deflated(self):
        self.make_two_pngs()
        self.make_file("object_map.json", b"{}")
        self.run_main(["objects"])
        with zipfile.ZipFile(self.out_zip, "r") as z:
            for info in z.infolist():
                self.assertEqual(info.compress_type, zipfile.ZIP_DEFLATED)
                self.assertEqual(info.compress_type, 8)

    def test_abschlusszeile_enthaelt_gesamtanzahl(self):
        self.make_two_pngs()
        out = self.run_main(["objects"])
        last = out.strip().splitlines()[-1]
        self.assertTrue(last.startswith("ZIP:"), last)
        self.assertIn("Dateien", last)
        self.assertIn("2 Dateien", last)

    def test_abschlusszeile_zaehlt_object_map_mit(self):
        self.make_two_pngs()
        self.make_file("object_map.json", b"{}")
        out = self.run_main(["objects"])
        last = out.strip().splitlines()[-1]
        self.assertIn("3 Dateien", last)

    def test_fehlender_ordner_meldet_fehlt_und_leeres_zip(self):
        out = self.run_main(["objects"])
        self.assertIn("fehlt: objects", out)
        self.assertEqual(self.names(), [])

    def test_zeile_je_ordner_zeigt_anzahl(self):
        self.make_two_pngs()
        out = self.run_main(["objects"])
        self.assertRegex(out, r"objects\s+2 Dateien")


if __name__ == "__main__":
    unittest.main(verbosity=2)
