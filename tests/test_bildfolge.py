#!/usr/bin/env python3
import hashlib
import os
import sys
import tempfile
import unittest

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARNESS = os.path.join(ROOT, "harness")
if HARNESS not in sys.path:
    sys.path.insert(0, HARNESS)

import bildfolge  # noqa: E402


class BildfolgeTest(unittest.TestCase):
    def test_finde_ordner_leer_wirft_systemexit(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit) as cm:
                bildfolge.finde_ordner(d)
            self.assertIn("keine h*.ppm", str(cm.exception))

    def test_finde_ordner_direkt(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "h00001.ppm"), "wb").close()
            self.assertEqual(bildfolge.finde_ordner(d), os.path.abspath(d))

    def test_finde_ordner_seq_unterordner(self):
        with tempfile.TemporaryDirectory() as d:
            seq = os.path.join(d, "seq")
            os.mkdir(seq)
            open(os.path.join(seq, "h00001.ppm"), "wb").close()
            self.assertEqual(
                bildfolge.finde_ordner(d),
                os.path.abspath(seq),
            )

    def test_dateien_filtert_und_nummeriert(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("h00012.ppm", "h3.ppm", "r00012.ppm", "h12.png"):
                open(os.path.join(d, name), "wb").close()
            gefunden = bildfolge.dateien(d, "h")
            self.assertEqual(sorted(gefunden), [3, 12])
            self.assertEqual(
                os.path.basename(gefunden[12]), "h00012.ppm"
            )
            self.assertEqual(os.path.basename(gefunden[3]), "h3.ppm")

    def test_md5_entspricht_hashlib(self):
        inhalt = b"COMI Bildfolge Testinhalt\n" * 100
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "daten.bin")
            with open(p, "wb") as f:
                f.write(inhalt)
            self.assertEqual(bildfolge.md5(p), hashlib.md5(inhalt).hexdigest())

    def test_hd_zu_ref_skaliert_und_schneidet_links(self):
        hd = np.arange(8 * 32 * 3, dtype=np.uint8).reshape(8, 32, 3)
        out = bildfolge.hd_zu_ref(hd, 8, 4)
        erwartet = hd[::2, ::2][:4, :8]
        self.assertEqual(out.shape[:2], (4, 8))
        self.assertEqual(out.shape, erwartet.shape)
        np.testing.assert_array_equal(out, erwartet)

    def test_hd_zu_ref_hoehe_kein_vielfaches_wirft_valueerror(self):
        hd = np.zeros((15, 32, 3), dtype=np.uint8)
        with self.assertRaises(ValueError):
            bildfolge.hd_zu_ref(hd, 8, 4)

    def test_hd_zu_ref_breite_12_wirft_valueerror(self):
        hd = np.zeros((8, 12, 3), dtype=np.uint8)
        with self.assertRaises(ValueError):
            bildfolge.hd_zu_ref(hd, 8, 4)

    def test_hd_zu_ref_breite_nicht_teilbar_wirft_valueerror(self):
        hd = np.zeros((8, 13, 3), dtype=np.uint8)
        with self.assertRaises(ValueError):
            bildfolge.hd_zu_ref(hd, 8, 4)

    def test_streifen_grenzen_480(self):
        grenzen = bildfolge.streifen_grenzen(480)
        self.assertEqual(len(grenzen), 16)
        self.assertEqual(grenzen[0], (0, 30))
        self.assertEqual(grenzen[-1], (450, 480))
        self.assertEqual(grenzen, [(s * 30, (s + 1) * 30) for s in range(16)])

    def test_streifen_grenzen_12(self):
        self.assertEqual(
            bildfolge.streifen_grenzen(12),
            [(0, 4), (4, 8), (8, 12)],
        )

    def test_streifen_grenzen_3(self):
        self.assertEqual(bildfolge.streifen_grenzen(3), [(0, 3)])

    def test_bester_streifen_versatz_dx_positiv(self):
        h, w = 8, 32
        y, x = np.mgrid[0:h, 0:w]
        werte = (x + 10 * y).astype(np.uint8)
        ref = np.repeat(werte[..., None], 3, axis=2)
        hd = np.roll(ref, -2, axis=1)
        self.assertEqual(bildfolge.bester_streifen_versatz(ref, hd, 4), (2, 0))

    def test_bester_streifen_versatz_dx_negativ(self):
        h, w = 8, 32
        y, x = np.mgrid[0:h, 0:w]
        werte = (x + 10 * y).astype(np.uint8)
        ref = np.repeat(werte[..., None], 3, axis=2)
        hd = np.roll(ref, 2, axis=1)
        self.assertEqual(bildfolge.bester_streifen_versatz(ref, hd, 4), (-2, 0))

    def test_lade_frame_nummern_liest_und_ignoriert(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "frames.txt"), "w") as f:
                f.write("1 frame=30\n")
                f.write("2 ohne_feld\n")
                f.write("3 frame=45 extra\n")
                f.write("4 frame=abc\n")
                f.write("x frame=9\n")
            self.assertEqual(
                bildfolge.lade_frame_nummern(d),
                {1: 30, 3: 45},
            )

    def test_lade_frame_nummern_ohne_datei_leer(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(bildfolge.lade_frame_nummern(d), {})

    def test_mittel_median(self):
        self.assertEqual(bildfolge.mittel_median([1, 2, 100]), 2)

    def test_mittel_median_leer(self):
        self.assertEqual(bildfolge.mittel_median([]), 0)


if __name__ == "__main__":
    unittest.main()
