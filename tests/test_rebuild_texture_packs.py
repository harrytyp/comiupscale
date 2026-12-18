#!/usr/bin/env python3
import builtins
import inspect
import os
import sys
import unittest
from unittest import mock

SCRIPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import rebuild_texture_packs as r

PACKS_NACH_GRUPPE = [
    "hd_assets_part1.zip",
    "hd_assets_part2.zip",
    "hd_assets_part3.zip",
]

ZEHN_NAMEN = [
    "costumes/0001_x.png",
    "costumes/0002_x.png",
    "costumes/0003_x.png",
    "costumes/0004_x.png",
    "costumes/0005_x.png",
    "costumes/0006_x.png",
    "costumes/0007_x.png",
    "costumes/0008_x.png",
    "costumes/0009_x.png",
    "costumes/0010_x.png",
]


class GruppeTest(unittest.TestCase):
    def test_zehn_namen_immer_in_gruppe_0_bis_2(self):
        for name in ZEHN_NAMEN:
            self.assertIn(r.gruppe(name), {0, 1, 2}, name)

    def test_derselbe_name_zweimal_gleiche_gruppe(self):
        for name in ZEHN_NAMEN:
            self.assertEqual(r.gruppe(name), r.gruppe(name), name)

    def test_gruppe_liefert_int(self):
        for name in ZEHN_NAMEN:
            self.assertIsInstance(r.gruppe(name), int, name)

    def test_zehn_namen_decken_alle_drei_gruppen(self):
        self.assertEqual({r.gruppe(name) for name in ZEHN_NAMEN}, {0, 1, 2})

    def test_leerer_name_bleibt_gueltige_gruppe(self):
        self.assertIn(r.gruppe(""), {0, 1, 2})

    def test_aufrufreihenfolge_aendert_gruppe_nicht(self):
        vorher = {name: r.gruppe(name) for name in ZEHN_NAMEN}
        nachher = {name: r.gruppe(name) for name in reversed(ZEHN_NAMEN)}
        self.assertEqual(vorher, nachher)


class ZielTest(unittest.TestCase):
    def test_backgrounds_nach_part1(self):
        self.assertEqual(r.ziel("backgrounds/0001.png"), "hd_assets_part1.zip")

    def test_audio_nach_part1(self):
        self.assertEqual(r.ziel("audio/0007.wav"), "hd_assets_part1.zip")

    def test_objects_nach_part3(self):
        self.assertEqual(r.ziel("objects/0001_01.png"), "hd_assets_part3.zip")

    def test_objects_layers_nach_part3(self):
        self.assertEqual(r.ziel("objects_layers/x.png"), "hd_assets_part3.zip")

    def test_fonts_nach_part3(self):
        self.assertEqual(r.ziel("fonts/f0.png"), "hd_assets_part3.zip")

    def test_object_map_nach_part3(self):
        self.assertEqual(r.ziel("object_map.json"), "hd_assets_part3.zip")

    def test_unbekannter_ordner_nach_part3(self):
        self.assertEqual(r.ziel("sonstiges/x.png"), "hd_assets_part3.zip")

    def test_dot_slash_praefix_wird_nicht_gesondert_behandelt(self):
        self.assertEqual(r.ziel("./objects/x.png"), "hd_assets_part3.zip")

    def test_costume_einzelbeispiel_laut_gruppe(self):
        rel = "costumes/0001_x.png"
        erwartet = PACKS_NACH_GRUPPE[r.gruppe(rel)]
        self.assertEqual(r.ziel(rel), erwartet)

    def test_costumes_drei_gruppen_gehen_in_drei_packs(self):
        vertreter = {}
        for name in ZEHN_NAMEN:
            vertreter.setdefault(r.gruppe(name), name)
        self.assertEqual(set(vertreter), {0, 1, 2})
        erwartet = [PACKS_NACH_GRUPPE[r.gruppe(vertreter[g])] for g in (0, 1, 2)]
        self.assertEqual(
            erwartet,
            ["hd_assets_part1.zip", "hd_assets_part2.zip", "hd_assets_part3.zip"],
        )
        for name in vertreter.values():
            self.assertEqual(r.ziel(name), PACKS_NACH_GRUPPE[r.gruppe(name)])


class IsolationTest(unittest.TestCase):
    def test_ziel_ruft_lies_nicht_auf(self):
        with mock.patch.object(r, "lies", side_effect=AssertionError("lies darf nicht laufen")):
            for rel in ("backgrounds/0001.png", "objects/a.png", "costumes/0001_x.png"):
                r.ziel(rel)

    def test_gruppe_und_ziel_ohne_dateizugriff_auf_hd_oder_release(self):
        with mock.patch.object(r.os, "walk", side_effect=AssertionError("os.walk unerwartet")):
            with mock.patch.object(builtins, "open", side_effect=AssertionError("open unerwartet")):
                r.gruppe("costumes/0001_x.png")
                r.ziel("backgrounds/0001.png")
                r.ziel("costumes/0001_x.png")

    def test_modul_ohne_netz_und_subprocess(self):
        quelle = inspect.getsource(r)
        for verboten in ("subprocess", "urllib", "socket", "requests", "http.client"):
            self.assertNotIn(verboten, quelle)
        for name in ("subprocess", "urllib", "socket", "requests"):
            self.assertFalse(hasattr(r, name), name)

    def test_import_startet_main_nicht(self):
        self.assertIsInstance(r, type(sys))
        self.assertNotEqual(r.__name__, "__main__")
        self.assertTrue(callable(r.main))


if __name__ == "__main__":
    unittest.main(verbosity=2)
