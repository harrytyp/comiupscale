#!/usr/bin/env python3
"""Selbsttest fuer scripts/make_patch.py (stdlib unittest, kein pytest noetig).

Aufruf:  ./venv/bin/python3 tests/test_make_patch.py
Arbeitet ausschliesslich mit Temp-Ordnern und beruehrt release/linux/hd nicht.
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import make_patch as mod  # noqa: E402

ABC_DIGEST = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
LEER_DIGEST = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


class MakePatchTest(unittest.TestCase):
    def setUp(self):
        self.tmp_ctx = tempfile.TemporaryDirectory(prefix="make-patch-")
        self.tmp = self.tmp_ctx.name
        self.alt_hd = mod.HD
        self.alt_argv = list(sys.argv)
        mod.HD = os.path.join(self.tmp, "hd")
        os.makedirs(mod.HD, exist_ok=True)

    def tearDown(self):
        mod.HD = self.alt_hd
        sys.argv = self.alt_argv
        self.tmp_ctx.cleanup()

    def make_hd_file(self, rel, data=b"abc"):
        path = os.path.join(mod.HD, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def run_main(self, args):
        self.alt_argv = list(sys.argv)
        sys.argv = ["make_patch.py"] + list(args)
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                rc = mod.main()
        finally:
            sys.argv = self.alt_argv
        return rc, out.getvalue()

    def test_sha256_bekannter_vektor_abc(self):
        path = self.make_hd_file("abc.bin", b"abc")
        self.assertEqual(mod.sha256(path), ABC_DIGEST)

    def test_sha256_leere_datei(self):
        path = self.make_hd_file("leer.bin", b"")
        self.assertEqual(mod.sha256(path), LEER_DIGEST)

    def test_sha256_gleiche_bytes_gleicher_digest(self):
        a = self.make_hd_file("a.bin", b"identisch")
        b = self.make_hd_file("b.bin", b"identisch")
        self.assertEqual(mod.sha256(a), mod.sha256(b))

    def test_sha256_geaenderte_bytes_anderer_digest(self):
        a = self.make_hd_file("a.bin", b"eins")
        b = self.make_hd_file("b.bin", b"zwei")
        self.assertNotEqual(mod.sha256(a), mod.sha256(b))

    def test_main_einzelne_datei_zip_eintraege_und_sums(self):
        self.make_hd_file("objects/a.png", b"abc")
        aus = os.path.join(self.tmp, "ein.zip")
        rc, _ = self.run_main([aus, "objects/a.png"])
        self.assertEqual(rc, 0)
        with zipfile.ZipFile(aus) as z:
            namen = z.namelist()
            self.assertIn("hd/objects/a.png", namen)
            self.assertIn("SHA256SUMS", namen)
            self.assertEqual(z.read("hd/objects/a.png"), b"abc")
            sums = z.read("SHA256SUMS").decode("utf-8")
        self.assertEqual(sums, ABC_DIGEST + "  hd/objects/a.png\n")

    def test_main_ausgabe_sha256_und_dateien(self):
        self.make_hd_file("objects/a.png", b"abc")
        aus = os.path.join(self.tmp, "ein.zip")
        rc, out = self.run_main([aus, "objects/a.png"])
        self.assertEqual(rc, 0)
        self.assertIn("Dateien", out)
        treffer = [
            zeile.split("sha256:", 1)[1].strip()
            for zeile in out.splitlines()
            if zeile.startswith("sha256:")
        ]
        self.assertEqual(len(treffer), 1)
        self.assertRegex(treffer[0], r"^[0-9a-f]{64}$")

    def test_main_zwei_dateien_reihenfolge_und_keine_duplikate(self):
        self.make_hd_file("objects/a.png", b"abc")
        self.make_hd_file("objects/b.png", b"def")
        aus = os.path.join(self.tmp, "zwei.zip")
        rc, _ = self.run_main([aus, "objects/b.png", "objects/a.png"])
        self.assertEqual(rc, 0)
        with zipfile.ZipFile(aus) as z:
            namen = z.namelist()
            sums = z.read("SHA256SUMS").decode("utf-8")
        self.assertEqual(len(namen), len(set(namen)))
        zeilen = sums.splitlines(keepends=True)
        self.assertEqual(len(zeilen), 2)
        self.assertTrue(all(zeit.endswith("\n") for zeit in zeilen))
        self.assertEqual(zeilen[0], mod.sha256(os.path.join(mod.HD, "objects/b.png"))
                         + "  hd/objects/b.png\n")
        self.assertEqual(zeilen[1], mod.sha256(os.path.join(mod.HD, "objects/a.png"))
                         + "  hd/objects/a.png\n")

    def test_main_zip_enthaelt_nur_erwartete_dateien(self):
        self.make_hd_file("objects/a.png", b"abc")
        self.make_hd_file("objects/b.png", b"def")
        aus = os.path.join(self.tmp, "nur.zip")
        rc, _ = self.run_main([aus, "objects/a.png", "objects/b.png"])
        self.assertEqual(rc, 0)
        with zipfile.ZipFile(aus) as z:
            self.assertEqual(
                sorted(z.namelist()),
                ["SHA256SUMS", "hd/objects/a.png", "hd/objects/b.png"],
            )

    def test_main_fehlende_datei_rueckgabe_eins_und_fehlt(self):
        self.make_hd_file("objects/a.png", b"abc")
        aus = os.path.join(self.tmp, "fehlt.zip")
        rc, out = self.run_main([aus, "objects/a.png", "objects/weg.png"])
        self.assertEqual(rc, 1)
        self.assertTrue(out.startswith("fehlt:"))
        self.assertIn("objects/weg.png", out)

    def test_main_ohne_argumente_rueckgabe_zwei(self):
        aus = os.path.join(self.tmp, "leer.zip")
        rc, out = self.run_main([aus])
        self.assertEqual(rc, 2)
        self.assertIn("Aufruf:", out)

    def test_main_leere_datei_wird_gepackt_mit_leer_digest(self):
        self.make_hd_file("objects/leer.bin", b"")
        aus = os.path.join(self.tmp, "leerdatei.zip")
        rc, _ = self.run_main([aus, "objects/leer.bin"])
        self.assertEqual(rc, 0)
        with zipfile.ZipFile(aus) as z:
            self.assertIn("hd/objects/leer.bin", z.namelist())
            self.assertEqual(z.read("hd/objects/leer.bin"), b"")
            sums = z.read("SHA256SUMS").decode("utf-8")
        self.assertEqual(sums, LEER_DIGEST + "  hd/objects/leer.bin\n")

    def test_main_zip_kompression_deflated(self):
        self.make_hd_file("objects/a.png", b"abc" * 100)
        aus = os.path.join(self.tmp, "deflate.zip")
        rc, _ = self.run_main([aus, "objects/a.png"])
        self.assertEqual(rc, 0)
        with zipfile.ZipFile(aus) as z:
            self.assertEqual(z.getinfo("hd/objects/a.png").compress_type,
                             zipfile.ZIP_DEFLATED)
            self.assertEqual(z.getinfo("SHA256SUMS").compress_type,
                             zipfile.ZIP_DEFLATED)


if __name__ == "__main__":
    unittest.main()
