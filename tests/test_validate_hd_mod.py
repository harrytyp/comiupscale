#!/usr/bin/env python3
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image

SCRIPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import validate_hd_mod


def write_png(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.new("RGBA", (2, 2)).save(path, format="PNG")


def run_main(args):
    out = io.StringIO()
    with mock.patch.object(sys, "argv", ["validate_hd_mod.py"] + args):
        with contextlib.redirect_stdout(out):
            rc = validate_hd_mod.main()
    return rc, out.getvalue()


class ValidateHdModTest(unittest.TestCase):
    def test_missing_dir_returns_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            fehlt = os.path.join(tmp, "fehlt")
            rc, out = run_main(["--dir", fehlt])
        self.assertEqual(rc, 2)
        self.assertIn("Ordner fehlt: %s" % fehlt, out)
        self.assertNotIn("Ergebnis:", out)

    def test_empty_valid_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, out = run_main(["--dir", tmp])
        self.assertEqual(rc, 0)
        self.assertIn("Dateien: 0", out)
        self.assertIn("Ergebnis: 0 Fehler, 0 Hinweise", out)

    def test_backgrounds_valid_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_png(os.path.join(tmp, "backgrounds", "0001_logo.png"))
            rc, out = run_main(["--dir", tmp])
        self.assertEqual(rc, 0)
        self.assertIn("Dateien: 1", out)
        self.assertIn("  %-16s 1" % "backgrounds", out)
        self.assertIn("Ergebnis: 0 Fehler, 0 Hinweise", out)

    def test_backgrounds_bad_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_png(os.path.join(tmp, "backgrounds", "logo.png"))
            rc, out = run_main(["--dir", tmp])
        self.assertEqual(rc, 1)
        self.assertIn("Name passt nicht: backgrounds/logo.png", out)
        self.assertIn("Ergebnis: 1 Fehler, 0 Hinweise", out)

    def test_objects_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_png(os.path.join(tmp, "objects", "0001_foo_0002.png"))
            rc, out = run_main(["--dir", tmp])
            self.assertEqual(rc, 0)
            self.assertIn("Ergebnis: 0 Fehler, 0 Hinweise", out)

            write_png(os.path.join(tmp, "objects", "0001_foo.png"))
            rc, out = run_main(["--dir", tmp])
        self.assertEqual(rc, 1)
        self.assertIn("Name passt nicht: objects/0001_foo.png", out)
        self.assertIn("Ergebnis: 1 Fehler, 0 Hinweise", out)

    def test_costumes_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_png(os.path.join(tmp, "costumes", "LFLF_0001_AKOS_0002_aframe_3.png"))
            rc, out = run_main(["--dir", tmp])
            self.assertEqual(rc, 0)
            self.assertIn("Ergebnis: 0 Fehler, 0 Hinweise", out)

            write_png(os.path.join(tmp, "costumes", "x.png"))
            rc, out = run_main(["--dir", tmp])
        self.assertEqual(rc, 1)
        self.assertIn("Name passt nicht: costumes/x.png", out)
        self.assertIn("Ergebnis: 1 Fehler, 0 Hinweise", out)

    def test_jpg_reports_kein_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "fonts", "bild.jpg")
            os.makedirs(os.path.dirname(path))
            with open(path, "wb") as f:
                f.write(b"kein jpeg")
            rc, out = run_main(["--dir", tmp])
        self.assertEqual(rc, 1)
        self.assertIn("kein PNG: fonts/bild.jpg", out)

    def test_text_file_reports_keine_bilddatei(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "fonts", "notiz.txt")
            os.makedirs(os.path.dirname(path))
            with open(path, "w", encoding="utf-8") as f:
                f.write("text")
            rc, out = run_main(["--dir", tmp])
        self.assertEqual(rc, 1)
        self.assertIn("keine Bilddatei: fonts/notiz.txt", out)

    def test_backgrounds_non_png_reports_name_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "backgrounds", "bild.jpg")
            os.makedirs(os.path.dirname(path))
            with open(path, "wb") as f:
                f.write(b"kein jpeg")
            rc, out = run_main(["--dir", tmp])
        self.assertEqual(rc, 1)
        self.assertIn("Name passt nicht: backgrounds/bild.jpg", out)
        self.assertNotIn("kein PNG:", out)

    def test_backgrounds_text_file_reports_name_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "backgrounds", "notiz.txt")
            os.makedirs(os.path.dirname(path))
            with open(path, "w", encoding="utf-8") as f:
                f.write("text")
            rc, out = run_main(["--dir", tmp])
        self.assertEqual(rc, 1)
        self.assertIn("Name passt nicht: backgrounds/notiz.txt", out)
        self.assertNotIn("keine Bilddatei:", out)

    def test_zero_byte_png_not_readable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "backgrounds", "0001_leer.png")
            os.makedirs(os.path.dirname(path))
            open(path, "wb").close()
            rc, out = run_main(["--dir", tmp])
        self.assertEqual(rc, 1)
        self.assertIn("Bild nicht lesbar: backgrounds/0001_leer.png", out)

    def test_unknown_folder_is_hint_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_png(os.path.join(tmp, "extra", "x.png"))
            rc, out = run_main(["--dir", tmp])
        self.assertEqual(rc, 0)
        self.assertIn("Hinweis: unbekannter Ordner: extra", out)
        self.assertIn("Dateien: 0", out)
        self.assertIn("Ergebnis: 0 Fehler, 1 Hinweise", out)

    def test_fonts_names_and_extensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_png(os.path.join(tmp, "fonts", "font1.png"))
            rc, out = run_main(["--dir", tmp])
            self.assertEqual(rc, 0)
            self.assertIn("Ergebnis: 0 Fehler, 0 Hinweise", out)

            path = os.path.join(tmp, "fonts", "a.tga")
            with open(path, "wb") as f:
                f.write(b"tga")
            rc, out = run_main(["--dir", tmp])
        self.assertEqual(rc, 1)
        self.assertIn("keine Bilddatei: fonts/a.tga", out)
        self.assertIn("Ergebnis: 1 Fehler, 0 Hinweise", out)

    def test_root_file_counted_but_not_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "notiz.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("text")
            rc, out = run_main(["--dir", tmp])
        self.assertEqual(rc, 0)
        self.assertIn("Dateien: 1", out)
        self.assertIn("  %-16s 1" % "(Wurzel)", out)
        self.assertIn("Ergebnis: 0 Fehler, 0 Hinweise", out)

    def test_referenz_reports_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            mod = os.path.join(tmp, "mod")
            ref = os.path.join(tmp, "ref")
            os.makedirs(mod)
            write_png(os.path.join(ref, "backgrounds", "0001_ref.png"))
            rc, out = run_main(["--dir", mod, "--referenz", ref])
        self.assertEqual(rc, 0)
        self.assertIn("gegen Referenz: 1 fehlen, 0 zusaetzlich", out)
        self.assertIn("  fehlt: backgrounds/0001_ref.png", out)
        self.assertIn("Ergebnis: 0 Fehler, 0 Hinweise", out)

    def test_max_meldungen_limits_error_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_png(os.path.join(tmp, "backgrounds", "a.png"))
            write_png(os.path.join(tmp, "backgrounds", "b.png"))
            rc, out = run_main(["--dir", tmp, "--max-meldungen", "1"])
        self.assertEqual(rc, 1)
        fehler_zeilen = [line for line in out.splitlines() if line.startswith("  Fehler: ")]
        self.assertEqual(len(fehler_zeilen), 1)
        self.assertIn("Ergebnis: 2 Fehler, 0 Hinweise", out)

    def test_return_1_when_error_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_png(os.path.join(tmp, "backgrounds", "logo.png"))
            rc, out = run_main(["--dir", tmp])
        self.assertEqual(rc, 1)
        self.assertIn("Ergebnis: 1 Fehler, 0 Hinweise", out)


if __name__ == "__main__":
    unittest.main()
