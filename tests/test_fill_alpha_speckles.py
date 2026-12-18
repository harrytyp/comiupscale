#!/usr/bin/env python3
import os
import sys
import unittest

import numpy as np

SCRIPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from fill_alpha_speckles import (
    kleine_innenloecher,
    naechster_bekannter,
    repariere,
)


def deckend(h=9, w=9):
    return np.full((h, w), 255, dtype=np.uint8)


class KleineInnenloecherTest(unittest.TestCase):
    def test_einzelner_mittelpunkt_ist_treffer(self):
        alpha = deckend()
        alpha[4, 4] = 0
        labels, treffer = kleine_innenloecher(alpha, 64)
        self.assertEqual(labels.shape, alpha.shape)
        self.assertEqual(len(treffer), 1)
        self.assertEqual(int((labels == treffer[0]).sum()), 1)

    def test_einzelner_mittelpunkt_bei_schwelle_eins_kein_treffer(self):
        alpha = deckend()
        alpha[4, 4] = 0
        _, treffer = kleine_innenloecher(alpha, 1)
        self.assertEqual(treffer, [])

    def test_randpixel_spalte_null_wird_nicht_gefunden(self):
        alpha = deckend()
        alpha[4, 0] = 0
        _, treffer = kleine_innenloecher(alpha, 64)
        self.assertEqual(treffer, [])

    def test_block_vier_mit_schwelle_fuenf_ist_treffer(self):
        alpha = deckend()
        alpha[4:6, 4:6] = 0
        labels, treffer = kleine_innenloecher(alpha, 5)
        self.assertEqual(len(treffer), 1)
        self.assertEqual(int((labels == treffer[0]).sum()), 4)

    def test_block_vier_mit_schwelle_vier_kein_treffer(self):
        alpha = deckend()
        alpha[4:6, 4:6] = 0
        _, treffer = kleine_innenloecher(alpha, 4)
        self.assertEqual(treffer, [])

    def test_maske_ganz_255_liefert_leere_trefferliste(self):
        _, treffer = kleine_innenloecher(deckend(), 64)
        self.assertEqual(treffer, [])

    def test_maske_ganz_0_liefert_leere_trefferliste(self):
        alpha = np.zeros((9, 9), dtype=np.uint8)
        _, treffer = kleine_innenloecher(alpha, 64)
        self.assertEqual(treffer, [])


class NaechsterBekannterTest(unittest.TestCase):
    def test_nur_mitte_liefert_ueberall_mittelpunkt(self):
        known = np.zeros((5, 5), dtype=bool)
        known[2, 2] = True
        ny, nx = naechster_bekannter(known)
        self.assertEqual(ny.shape, known.shape)
        self.assertTrue(np.all(ny == 2))
        self.assertTrue(np.all(nx == 2))

    def test_zwei_quellen_waehlt_die_naehere(self):
        known = np.zeros((5, 5), dtype=bool)
        known[0, 0] = True
        known[0, 4] = True
        ny, nx = naechster_bekannter(known)
        self.assertEqual((int(ny[0, 1]), int(nx[0, 1])), (0, 0))
        self.assertEqual((int(ny[0, 3]), int(nx[0, 3])), (0, 4))

    def test_bekannter_pixel_zeigt_auf_sich_selbst(self):
        known = np.zeros((5, 5), dtype=bool)
        known[1, 1] = True
        known[3, 3] = True
        ny, nx = naechster_bekannter(known)
        self.assertEqual((int(ny[1, 1]), int(nx[1, 1])), (1, 1))
        self.assertEqual((int(ny[3, 3]), int(nx[3, 3])), (3, 3))


class RepariereTest(unittest.TestCase):
    def _bild_mit_2x2_loch(self):
        img = np.zeros((9, 9, 4), dtype=np.uint8)
        img[:, :] = (11, 22, 33, 255)
        img[4:6, 4:6] = (99, 98, 97, 0)
        return img

    def test_2x2_loch_wird_mit_umgebungsfarbe_gefuellt(self):
        img = self._bild_mit_2x2_loch()
        out, anzahl, pixel = repariere(img, 64)
        self.assertEqual(anzahl, 1)
        self.assertEqual(pixel, 4)
        self.assertTrue(np.all(out[4:6, 4:6] == np.array([11, 22, 33, 255], dtype=np.uint8)))
        self.assertTrue(np.all(out[0, 0] == np.array([11, 22, 33, 255], dtype=np.uint8)))

    def test_schwelle_eins_laesst_unveraendert(self):
        img = self._bild_mit_2x2_loch()
        vorher = img.copy()
        out, anzahl, pixel = repariere(img, 1)
        self.assertEqual((anzahl, pixel), (0, 0))
        self.assertTrue(np.array_equal(out, vorher))

    def test_none_liefert_none(self):
        out, anzahl, pixel = repariere(None, 64)
        self.assertIsNone(out)
        self.assertEqual((anzahl, pixel), (0, 0))

    def test_2d_array_bleibt_unveraendert(self):
        arr = np.zeros((9, 9), dtype=np.uint8)
        vorher = arr.copy()
        out, anzahl, pixel = repariere(arr, 64)
        self.assertIs(out, arr)
        self.assertTrue(np.array_equal(out, vorher))
        self.assertEqual((anzahl, pixel), (0, 0))

    def test_alpha_null_rahmen_wird_nicht_gefuellt(self):
        img = np.zeros((9, 9, 4), dtype=np.uint8)
        img[:, :] = (11, 22, 33, 255)
        img[0, :] = (0, 0, 0, 0)
        img[-1, :] = (0, 0, 0, 0)
        img[:, 0] = (0, 0, 0, 0)
        img[:, -1] = (0, 0, 0, 0)
        vorher = img.copy()
        out, anzahl, pixel = repariere(img, 64)
        self.assertEqual((anzahl, pixel), (0, 0))
        self.assertTrue(np.array_equal(out, vorher))

    def test_eingabe_bleibt_bytegleich(self):
        img = self._bild_mit_2x2_loch()
        vorher = img.copy()
        out, _, _ = repariere(img, 64)
        self.assertIsInstance(out, np.ndarray)
        self.assertTrue(np.array_equal(img, vorher))
        self.assertEqual(img.tobytes(), vorher.tobytes())


if __name__ == "__main__":
    unittest.main()
