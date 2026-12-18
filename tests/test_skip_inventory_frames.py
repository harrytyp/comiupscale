#!/usr/bin/env python3
import contextlib
import io
import os
import sys
import tempfile
import unittest

from PIL import Image

SCRIPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import skip_inventory_frames as s

SCRATCH = "/opt/data/cache/scratch"
BRAUN = (140, 90, 40)
WEISS = (255, 255, 255)


def bild_pfad(tmp, name, farbe=WEISS, groesse=(10, 10)):
    pfad = os.path.join(tmp, name)
    Image.new("RGB", groesse, farbe).save(pfad)
    return pfad


def oben_unten_pfad(tmp, name, oben_farbe, unten_farbe):
    pfad = os.path.join(tmp, name)
    im = Image.new("RGB", (10, 100), unten_farbe)
    for y in range(14):
        for x in range(10):
            im.putpixel((x, y), oben_farbe)
    im.save(pfad)
    return pfad


def datei_bytes(pfad):
    with open(pfad, "rb") as f:
        return f.read()


def main_aufruf(argv):
    alt = sys.argv
    ausgabe = io.StringIO()
    try:
        sys.argv = argv
        with contextlib.redirect_stdout(ausgabe):
            rc = s.main()
    finally:
        sys.argv = alt
    return rc, ausgabe.getvalue()


class BraunObenTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(dir=SCRATCH)
        self.tmp = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def test_braun_ergibt_100(self):
        self.assertEqual(s.braun_oben(bild_pfad(self.tmp, "braun.png", BRAUN)), 100)

    def test_weiss_ergibt_0(self):
        self.assertEqual(s.braun_oben(bild_pfad(self.tmp, "weiss.png", WEISS)), 0)

    def test_schwarz_ergibt_0(self):
        self.assertEqual(s.braun_oben(bild_pfad(self.tmp, "schwarz.png", (0, 0, 0))), 0)

    def test_rgb_120_60_60_ergibt_100(self):
        self.assertEqual(s.braun_oben(bild_pfad(self.tmp, "a.png", (120, 60, 60))), 100)

    def test_rgb_120_40_50_ergibt_0(self):
        self.assertEqual(s.braun_oben(bild_pfad(self.tmp, "b.png", (120, 40, 50))), 0)

    def test_rgb_60_30_20_ergibt_0(self):
        self.assertEqual(s.braun_oben(bild_pfad(self.tmp, "c.png", (60, 30, 20))), 0)

    def test_rgb_215_100_100_ergibt_0(self):
        self.assertEqual(s.braun_oben(bild_pfad(self.tmp, "d.png", (215, 100, 100))), 0)

    def test_rueckgabe_ist_int(self):
        wert = s.braun_oben(bild_pfad(self.tmp, "int.png", BRAUN))
        self.assertIs(type(wert), int)

    def test_nur_obere_14_prozent_weiss_oben(self):
        pfad = oben_unten_pfad(self.tmp, "weiss_oben.png", WEISS, BRAUN)
        self.assertEqual(s.braun_oben(pfad), 0)

    def test_nur_obere_14_prozent_braun_oben(self):
        pfad = oben_unten_pfad(self.tmp, "braun_oben.png", BRAUN, WEISS)
        self.assertEqual(s.braun_oben(pfad), 100)

    def test_ppm_wird_gelesen(self):
        self.assertEqual(s.braun_oben(bild_pfad(self.tmp, "braun.ppm", BRAUN)), 100)


class MainTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(dir=SCRATCH)
        self.tmp = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def test_main_verschiebt_ppms_ueber_grenze_nicht_png(self):
        bild_pfad(self.tmp, "treffer1.ppm", BRAUN)
        bild_pfad(self.tmp, "treffer2.ppm", BRAUN)
        weiss = bild_pfad(self.tmp, "weiss.ppm", WEISS)
        png = bild_pfad(self.tmp, "inventar.png", BRAUN)
        weiss_bytes = datei_bytes(weiss)
        png_bytes = datei_bytes(png)

        rc, _ = main_aufruf(["skip_inventory_frames.py", self.tmp, "50"])

        self.assertEqual(rc, 0)
        ziel = os.path.join(self.tmp, "verworfen")
        self.assertTrue(os.path.isfile(os.path.join(ziel, "treffer1.ppm")))
        self.assertTrue(os.path.isfile(os.path.join(ziel, "treffer2.ppm")))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "treffer1.ppm")))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "treffer2.ppm")))
        self.assertTrue(os.path.isfile(weiss))
        self.assertTrue(os.path.isfile(png))
        self.assertEqual(datei_bytes(weiss), weiss_bytes)
        self.assertEqual(datei_bytes(png), png_bytes)

    def test_main_ohne_argument_gibt_1_und_aendert_nichts(self):
        braun = bild_pfad(self.tmp, "braun.ppm", BRAUN)
        rc, _ = main_aufruf(["skip_inventory_frames.py"])
        self.assertEqual(rc, 1)
        self.assertTrue(os.path.isfile(braun))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "verworfen")))

    def test_main_grenze_gleich_zaehlt_als_treffer(self):
        pfad = os.path.join(self.tmp, "halb.ppm")
        im = Image.new("RGB", (10, 10), WEISS)
        for y in range(10):
            for x in range(5):
                im.putpixel((x, y), BRAUN)
        im.save(pfad)

        rc, _ = main_aufruf(["skip_inventory_frames.py", self.tmp, "50"])

        self.assertEqual(rc, 0)
        self.assertFalse(os.path.exists(pfad))
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "verworfen", "halb.ppm")))

    def test_main_unter_grenze_bleibt_liegen(self):
        pfad = bild_pfad(self.tmp, "bleibt.ppm", WEISS)
        rc, _ = main_aufruf(["skip_inventory_frames.py", self.tmp, "50"])
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.isfile(pfad))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "verworfen")))


if __name__ == "__main__":
    unittest.main()
