#!/usr/bin/env python3
"""Selbsttest fuer harness/shift_probe.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_shift_probe.py
Baut kleine PPM-Bilder in tempfile.TemporaryDirectory(); echte Aufnahmen werden nicht gelesen.
"""
import contextlib
import io
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARNESS_DIR = os.path.join(ROOT, "harness")
if HARNESS_DIR not in sys.path:
    sys.path.insert(0, HARNESS_DIR)

import shift_probe  # noqa: E402

AUSGABE = re.compile(
    r"^roh (\d+\.\d), bester Versatz dx=(-?\d+) dy=(-?\d+) mit (\d+\.\d)$"
)


def ppm_bytes(width, height, pixel):
    daten = bytearray()
    for y in range(height):
        for x in range(width):
            rgb = pixel(x, y) if callable(pixel) else pixel
            daten.extend(rgb)
    return b"P6\n%d %d\n255\n" % (width, height) + bytes(daten)


def write_ppm(path, width, height, pixel):
    with open(path, "wb") as f:
        f.write(ppm_bytes(width, height, pixel))


def verschobenes_paar():
    def ref_pixel(x, y):
        if x >= 4:
            return (40 + (x - 4) * 30, 20 + 10 * y, 120)
        return (0, 0, 0)

    def hd_pixel(x, y):
        if 2 <= x <= 5:
            return (40 + (x - 2) * 30, 20 + 10 * y, 120)
        return (0, 0, 0)

    return ref_pixel, hd_pixel


def run_main(ref_path, hd_path, maxv=None):
    argv = ["shift_probe.py", ref_path, hd_path]
    if maxv is not None:
        argv.append(str(maxv))
    puffer = io.StringIO()
    with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(puffer):
        ergebnis = shift_probe.main()
    return ergebnis, puffer.getvalue()


def parse_ausgabe(test, text):
    zeilen = text.strip().splitlines()
    test.assertEqual(len(zeilen), 1, text)
    treffer = AUSGABE.match(zeilen[0])
    test.assertIsNotNone(treffer, text)
    return (
        float(treffer.group(1)),
        int(treffer.group(2)),
        int(treffer.group(3)),
        float(treffer.group(4)),
    )


class ShiftProbeTest(unittest.TestCase):
    def test_lum_drei_kanaele_int16_mittel(self):
        arr = np.array([[[10, 20, 30], [0, 0, 255]]], dtype=np.uint8)
        erg = shift_probe.lum(arr)
        self.assertEqual(erg[0, 0], 20)
        self.assertEqual(erg[0, 1], 85)

    def test_lum_alpha_wird_ignoriert(self):
        dreikanal = np.array([[[10, 20, 30]]], dtype=np.uint8)
        vierkanal = np.array([[[10, 20, 30, 99]]], dtype=np.uint8)
        self.assertEqual(shift_probe.lum(vierkanal)[0, 0], shift_probe.lum(dreikanal)[0, 0])
        self.assertEqual(shift_probe.lum(vierkanal)[0, 0], 20)

    def test_lum_rueckgabe_ist_zweidimensional(self):
        arr = np.zeros((3, 5, 3), dtype=np.uint8)
        erg = shift_probe.lum(arr)
        self.assertEqual(erg.ndim, 2)
        self.assertEqual(erg.shape, (3, 5))

    def test_main_gleiches_bild(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref = os.path.join(tmp, "ref.ppm")
            hd = os.path.join(tmp, "hd.ppm")
            farbe = (100, 150, 200)
            write_ppm(ref, 8, 8, farbe)
            write_ppm(hd, 8, 8, farbe)
            ergebnis, ausgabe = run_main(ref, hd, maxv=0)
        self.assertIsNone(ergebnis)
        self.assertRegex(ausgabe, r"^roh 0\.0, bester Versatz dx=0 dy=0 mit 0\.0\n$")

    def test_main_schwarz_gegen_weiss(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref = os.path.join(tmp, "ref.ppm")
            hd = os.path.join(tmp, "hd.ppm")
            write_ppm(ref, 8, 8, (0, 0, 0))
            write_ppm(hd, 8, 8, (255, 255, 255))
            _, ausgabe = run_main(ref, hd, maxv=0)
        self.assertRegex(
            ausgabe, r"^roh 255\.0, bester Versatz dx=0 dy=0 mit 255\.0\n$"
        )

    def test_main_verschiebung_um_zwei_pixel(self):
        ref_pixel, hd_pixel = verschobenes_paar()
        with tempfile.TemporaryDirectory() as tmp:
            ref = os.path.join(tmp, "ref.ppm")
            hd = os.path.join(tmp, "hd.ppm")
            write_ppm(ref, 8, 8, ref_pixel)
            write_ppm(hd, 8, 8, hd_pixel)
            _, ausgabe = run_main(ref, hd)
        roh, dx, dy, mit = parse_ausgabe(self, ausgabe)
        self.assertEqual((dx, dy, mit), (2, 0, 0.0))
        self.assertGreater(roh, 20.0)

    def test_main_nur_gerade_versaetze(self):
        def ref_pixel(x, y):
            if x >= 4:
                return (40 + (x - 4) * 30, 20 + 10 * y, 120)
            return (0, 0, 0)

        def hd_pixel(x, y):
            if 3 <= x <= 6:
                return (40 + (x - 3) * 30, 20 + 10 * y, 120)
            return (0, 0, 0)

        with tempfile.TemporaryDirectory() as tmp:
            ref = os.path.join(tmp, "ref.ppm")
            hd = os.path.join(tmp, "hd.ppm")
            write_ppm(ref, 8, 8, ref_pixel)
            write_ppm(hd, 8, 8, hd_pixel)
            _, ausgabe = run_main(ref, hd, maxv=2)
        _, dx, dy, mit = parse_ausgabe(self, ausgabe)
        self.assertIn(dx, (-2, 0, 2))
        self.assertIn(dy, (-2, 0, 2))
        self.assertGreater(mit, 0.0)

    def test_main_maxv_null_prueft_nur_null(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref = os.path.join(tmp, "ref.ppm")
            hd = os.path.join(tmp, "hd.ppm")
            write_ppm(ref, 8, 8, (0, 0, 0))
            write_ppm(hd, 8, 8, (255, 255, 255))
            _, ausgabe = run_main(ref, hd, maxv=0)
        roh, dx, dy, mit = parse_ausgabe(self, ausgabe)
        self.assertEqual((dx, dy), (0, 0))
        self.assertEqual(roh, 255.0)
        self.assertEqual(mit, 255.0)

    def test_main_maxv_zwei_prueft_nur_gerade_paare(self):
        ref_pixel, hd_pixel = verschobenes_paar()
        with tempfile.TemporaryDirectory() as tmp:
            ref = os.path.join(tmp, "ref.ppm")
            hd = os.path.join(tmp, "hd.ppm")
            write_ppm(ref, 8, 8, ref_pixel)
            write_ppm(hd, 8, 8, hd_pixel)
            _, ausgabe = run_main(ref, hd, maxv=2)
        self.assertEqual(len(ausgabe.strip().splitlines()), 1)
        _, dx, dy, mit = parse_ausgabe(self, ausgabe)
        self.assertIn(dx, (-2, 0, 2))
        self.assertIn(dy, (-2, 0, 2))
        self.assertEqual((dx, dy, mit), (2, 0, 0.0))

    def test_main_ausschnittsgrenze_bei_maxv_acht(self):
        ref_pixel, hd_pixel = verschobenes_paar()
        with tempfile.TemporaryDirectory() as tmp:
            ref = os.path.join(tmp, "ref.ppm")
            hd = os.path.join(tmp, "hd.ppm")
            write_ppm(ref, 8, 8, ref_pixel)
            write_ppm(hd, 8, 8, hd_pixel)
            _, ausgabe = run_main(ref, hd, maxv=8)
        self.assertNotIn("1000000000.0", ausgabe)
        _, dx, dy, mit = parse_ausgabe(self, ausgabe)
        self.assertEqual((dx, dy, mit), (2, 0, 0.0))

    def test_main_scale_to_verkleinert_hd(self):
        def basis(x, y):
            return (10 + 20 * x, 20 + 15 * y, 5 + 5 * x)

        def hd_pixel(x, y):
            return basis(x // 2, y // 2)

        with tempfile.TemporaryDirectory() as tmp:
            ref = os.path.join(tmp, "ref.ppm")
            hd = os.path.join(tmp, "hd.ppm")
            write_ppm(ref, 8, 8, basis)
            write_ppm(hd, 16, 16, hd_pixel)
            _, ausgabe = run_main(ref, hd)
        roh, dx, dy, mit = parse_ausgabe(self, ausgabe)
        self.assertEqual(roh, 0.0)
        self.assertEqual((dx, dy, mit), (0, 0, 0.0))

    def test_main_fehlendes_argument_wirft_indexerror(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref = os.path.join(tmp, "ref.ppm")
            write_ppm(ref, 8, 8, (0, 0, 0))
            with mock.patch.object(sys, "argv", ["shift_probe.py", ref]):
                with self.assertRaises(IndexError):
                    shift_probe.main()

    def test_main_gibt_none_zurueck(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref = os.path.join(tmp, "ref.ppm")
            hd = os.path.join(tmp, "hd.ppm")
            write_ppm(ref, 8, 8, (7, 8, 9))
            write_ppm(hd, 8, 8, (7, 8, 9))
            ergebnis, _ = run_main(ref, hd)
        self.assertIsNone(ergebnis)


if __name__ == "__main__":
    unittest.main()
