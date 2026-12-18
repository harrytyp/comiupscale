#!/usr/bin/env python3
"""Tests fuer `scripts/make_zip.py` (stdlib unittest, offline).

Haelt Arcnames, Rueckgabecodes und den Dateibestand von `main()` mit
Temp-Ordnern fest. Es wird nur in `tempfile.TemporaryDirectory()` geschrieben.

Aufruf: python3 tests/test_make_zip.py
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import make_zip


def run_main(quelle, ziel):
    out = io.StringIO()
    with mock.patch.object(sys, "argv", ["make_zip.py", str(quelle), str(ziel)]):
        with contextlib.redirect_stdout(out):
            rc = make_zip.main()
    return rc, out.getvalue()


def make_source(tmp, name="quelle"):
    quelle = Path(tmp) / name
    (quelle / "sub").mkdir(parents=True)
    (quelle / "a.txt").write_text("a\n", encoding="utf-8")
    (quelle / "sub" / "b.txt").write_text("b\n", encoding="utf-8")
    return quelle


def zip_names(ziel):
    with zipfile.ZipFile(ziel) as z:
        return z.namelist()


class MakeZipTest(unittest.TestCase):
    def test_arcnames_enthalten_ordnernamen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            quelle = make_source(tmp)
            ziel = Path(tmp) / "ziel.zip"
            rc, _ = run_main(quelle, ziel)
            self.assertEqual(rc, 0)
            self.assertEqual(
                sorted(zip_names(ziel)),
                ["quelle/a.txt", "quelle/sub/b.txt"],
            )

    def test_ziel_in_anderem_temp_ordner_wird_angelegt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            quelle = make_source(tmp)
            ausgabe = Path(tmp) / "anderer_ordner"
            ausgabe.mkdir()
            ziel = ausgabe / "ziel.zip"
            rc, out = run_main(quelle, ziel)
            self.assertEqual(rc, 0)
            self.assertTrue(ziel.is_file())
            self.assertIn("Dateien", out)

    def test_ausgabe_nennt_ziel_und_dateianzahl(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            quelle = make_source(tmp)
            ziel = Path(tmp) / "ziel.zip"
            rc, out = run_main(quelle, ziel)
            self.assertEqual(rc, 0)
            self.assertIn(str(ziel), out)
            self.assertIn("2 Dateien", out)

    def test_leerer_quellordner_erzeugt_leeres_zip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            quelle = Path(tmp) / "leer"
            quelle.mkdir()
            ziel = Path(tmp) / "ziel.zip"
            rc, out = run_main(quelle, ziel)
            self.assertEqual(rc, 0)
            self.assertEqual(zip_names(ziel), [])
            self.assertIn("0 Dateien", out)

    def test_nicht_existierender_quellordner_ergibt_zwei(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            quelle = Path(tmp) / "fehlt"
            ziel = Path(tmp) / "ziel.zip"
            rc, out = run_main(quelle, ziel)
            self.assertEqual(rc, 2)
            self.assertTrue(out.startswith("Ordner fehlt:"))
            self.assertFalse(ziel.exists())

    def test_datei_im_wurzel_und_zwei_ebenen_tief(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            quelle = Path(tmp) / "quelle"
            (quelle / "a" / "b").mkdir(parents=True)
            (quelle / "wurzel.txt").write_text("w\n", encoding="utf-8")
            (quelle / "a" / "b" / "tief.txt").write_text("t\n", encoding="utf-8")
            ziel = Path(tmp) / "ziel.zip"
            rc, _ = run_main(quelle, ziel)
            self.assertEqual(rc, 0)
            self.assertEqual(
                sorted(zip_names(ziel)),
                ["quelle/a/b/tief.txt", "quelle/wurzel.txt"],
            )

    def test_eintraege_sind_deflated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            quelle = make_source(tmp)
            ziel = Path(tmp) / "ziel.zip"
            rc, _ = run_main(quelle, ziel)
            self.assertEqual(rc, 0)
            with zipfile.ZipFile(ziel) as z:
                self.assertTrue(z.infolist())
                for info in z.infolist():
                    self.assertEqual(info.compress_type, zipfile.ZIP_DEFLATED)
                    self.assertEqual(info.compress_type, 8)

    def test_vorhandenes_ziel_wird_ueberschrieben(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            quelle = make_source(tmp)
            ziel = Path(tmp) / "ziel.zip"
            with zipfile.ZipFile(ziel, "w") as z:
                z.writestr("alt.txt", "alt")
            self.assertEqual(zip_names(ziel), ["alt.txt"])
            rc, _ = run_main(quelle, ziel)
            self.assertEqual(rc, 0)
            namen = zip_names(ziel)
            self.assertNotIn("alt.txt", namen)
            self.assertEqual(sorted(namen), ["quelle/a.txt", "quelle/sub/b.txt"])

    def test_dateien_werden_sortiert_eingetragen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            quelle = Path(tmp) / "quelle"
            quelle.mkdir()
            for name in ("c.txt", "a.txt", "b.txt"):
                (quelle / name).write_text(name, encoding="utf-8")
            ziel = Path(tmp) / "ziel.zip"
            rc, _ = run_main(quelle, ziel)
            self.assertEqual(rc, 0)
            self.assertEqual(
                zip_names(ziel),
                ["quelle/a.txt", "quelle/b.txt", "quelle/c.txt"],
            )

    def test_schlussschraegstrich_aendert_arcnames(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            quelle = make_source(tmp)
            ziel_ohne = Path(tmp) / "ohne.zip"
            ziel_mit = Path(tmp) / "mit.zip"
            rc_ohne, _ = run_main(quelle, ziel_ohne)
            rc_mit, _ = run_main(str(quelle) + "/", ziel_mit)
            self.assertEqual(rc_ohne, 0)
            self.assertEqual(rc_mit, 0)
            self.assertEqual(
                sorted(zip_names(ziel_ohne)),
                ["quelle/a.txt", "quelle/sub/b.txt"],
            )
            self.assertEqual(
                sorted(zip_names(ziel_mit)),
                ["a.txt", "sub/b.txt"],
            )

    def test_fehlendes_zweites_argument_ergibt_indexerror(self) -> None:
        with mock.patch.object(sys, "argv", ["make_zip.py"]):
            with self.assertRaises(IndexError):
                make_zip.main()


if __name__ == "__main__":
    unittest.main(verbosity=2)
