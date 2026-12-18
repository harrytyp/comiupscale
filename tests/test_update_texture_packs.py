#!/usr/bin/env python3
"""Selbsttest fuer scripts/update_texture_packs.py (stdlib unittest, kein pytest noetig).

Aufruf:  ./venv/bin/python3 tests/test_update_texture_packs.py
Arbeitet ausschliesslich mit Temp-ZIPs unter /opt/data/cache/scratch und beruehrt
weder das echte release/ noch das Netz.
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

import update_texture_packs as mod  # noqa: E402

SCRATCH = "/opt/data/cache/scratch"
PART1 = "hd_assets_part1.zip"
PART2 = "hd_assets_part2.zip"
PART3 = "hd_assets_part3.zip"
PACK_NAMES = (PART1, PART2, PART3)


def make_zip(path, entries=()):
    with zipfile.ZipFile(path, "w") as z:
        for name in entries:
            z.writestr(name, b"x")
    return path


class UpdateTexturePacksTest(unittest.TestCase):
    def setUp(self):
        self.tmp_ctx = tempfile.TemporaryDirectory(dir=SCRATCH, prefix="texture-packs-")
        self.tmp = self.tmp_ctx.name
        self.alt_root = mod.ROOT
        self.alt_hd = mod.HD
        mod.ROOT = self.tmp
        mod.HD = os.path.join(self.tmp, "release", "linux", "hd")
        os.makedirs(mod.HD, exist_ok=True)
        os.makedirs(os.path.join(self.tmp, "release"), exist_ok=True)

    def tearDown(self):
        mod.ROOT = self.alt_root
        mod.HD = self.alt_hd
        self.tmp_ctx.cleanup()

    def make_pack(self, name, entries=()):
        path = os.path.join(self.tmp, "release", name)
        with zipfile.ZipFile(path, "w") as z:
            for entry in entries:
                z.writestr(entry, b"alt")
        return path

    def make_hd_file(self, rel, data=b"hd"):
        path = os.path.join(mod.HD, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def run_main(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            mod.main()
        return out.getvalue()

    def all_pack_entries(self):
        result = {}
        for name in PACK_NAMES:
            path = os.path.join(self.tmp, "release", name)
            result[name] = mod.inhalt(path)
        return result

    def test_inhalt_normalisiert_praefix_und_ueberspringt_verzeichnis(self):
        pack = os.path.join(self.tmp, "mixed.zip")
        with zipfile.ZipFile(pack, "w") as z:
            z.writestr("./hd/objects/a.png", b"a")
            z.writestr("hd/objects/b.png", b"b")
            z.writestr("hd/objects/", b"")
        result = mod.inhalt(pack)
        self.assertEqual(result, {"hd/objects/a.png", "hd/objects/b.png"})
        self.assertEqual(len(result), 2)

    def test_inhalt_leere_zip_liefert_leere_menge(self):
        pack = os.path.join(self.tmp, "empty.zip")
        with zipfile.ZipFile(pack, "w"):
            pass
        self.assertEqual(mod.inhalt(pack), set())

    def test_inhalt_gleiches_ergebnis_bei_zweitem_aufruf(self):
        pack = os.path.join(self.tmp, "repeat.zip")
        make_zip(pack, ["./hd/objects/a.png", "hd/objects/b.png", "hd/objects/"])
        first = mod.inhalt(pack)
        second = mod.inhalt(pack)
        self.assertEqual(first, second)
        self.assertIsInstance(first, set)

    def test_inhalt_enthaelt_keinen_praefix_punkt_slash(self):
        pack = os.path.join(self.tmp, "prefix.zip")
        make_zip(pack, ["./hd/objects/a.png", "./hd/objects/b.png"])
        result = mod.inhalt(pack)
        self.assertTrue(result)
        for name in result:
            self.assertFalse(name.startswith("./"))
            self.assertFalse(name.endswith("/"))

    def test_pack_paths_hat_genau_drei_schluessel(self):
        paths = mod.pack_paths()
        self.assertEqual(set(paths), set(PACK_NAMES))
        self.assertEqual(len(paths), 3)

    def test_pack_paths_werte_enden_auf_release_name(self):
        paths = mod.pack_paths()
        for name, path in paths.items():
            expected = os.path.join("release", name)
            self.assertTrue(path.endswith(expected), path)
            self.assertEqual(path, os.path.join(mod.ROOT, "release", name))

    def test_ziel_hat_genau_sechs_ordner(self):
        self.assertEqual(
            set(mod.ZIEL),
            {"backgrounds", "audio", "objects", "objects_layers", "fonts", "costumes"},
        )
        self.assertEqual(len(mod.ZIEL), 6)

    def test_ziel_werte_sind_gueltige_part_dateien(self):
        for ordner, pack in mod.ZIEL.items():
            self.assertIn(pack, PACK_NAMES, ordner)

    def test_ziel_zuordnung_laut_packs(self):
        self.assertEqual(mod.ZIEL["backgrounds"], PART1)
        self.assertEqual(mod.ZIEL["audio"], PART1)
        self.assertEqual(mod.ZIEL["costumes"], PART2)
        self.assertEqual(mod.ZIEL["objects"], PART3)
        self.assertEqual(mod.ZIEL["objects_layers"], PART3)
        self.assertEqual(mod.ZIEL["fonts"], PART3)

    def setup_main_tree(self):
        self.make_pack(PART1, ["hd/backgrounds/0000_alt.png"])
        self.make_pack(PART2)
        self.make_pack(PART3)
        self.make_hd_file("objects/0001_x.png")
        self.make_hd_file("costumes/0001_y.png")

    def test_main_ergaenzt_objekte_in_part3(self):
        self.setup_main_tree()
        self.run_main()
        self.assertIn("hd/objects/0001_x.png", mod.inhalt(os.path.join(self.tmp, "release", PART3)))

    def test_main_ergaenzt_kostueme_in_part2(self):
        self.setup_main_tree()
        self.run_main()
        self.assertIn("hd/costumes/0001_y.png", mod.inhalt(os.path.join(self.tmp, "release", PART2)))

    def test_main_bewahrt_vorhandene_eintraege(self):
        self.setup_main_tree()
        self.run_main()
        self.assertEqual(
            mod.inhalt(os.path.join(self.tmp, "release", PART1)),
            {"hd/backgrounds/0000_alt.png"},
        )

    def test_main_keine_doppelten_eintraege(self):
        self.setup_main_tree()
        self.run_main()
        entries = self.all_pack_entries()
        alle = [name for names in entries.values() for name in names]
        self.assertEqual(len(alle), len(set(alle)))
        self.assertEqual(len(alle), 3)

    def test_main_ist_idempotent(self):
        self.setup_main_tree()
        self.run_main()
        vorher = self.all_pack_entries()
        self.run_main()
        nachher = self.all_pack_entries()
        self.assertEqual(vorher, nachher)

    def test_main_ueberspringt_bereits_vorhandene_datei(self):
        self.make_pack(PART1)
        self.make_pack(PART2)
        self.make_pack(PART3, ["hd/objects/0001_x.png"])
        self.make_hd_file("objects/0001_x.png")
        self.run_main()
        self.assertEqual(
            mod.inhalt(os.path.join(self.tmp, "release", PART3)),
            {"hd/objects/0001_x.png"},
        )

    def test_main_leerer_hd_ordner_aendert_packs_nicht(self):
        self.make_pack(PART1, ["hd/backgrounds/0000_alt.png"])
        self.make_pack(PART2, ["hd/costumes/0000_alt.png"])
        self.make_pack(PART3, ["hd/objects/0000_alt.png"])
        vorher = self.all_pack_entries()
        self.run_main()
        self.assertEqual(self.all_pack_entries(), vorher)


if __name__ == "__main__":
    unittest.main(verbosity=2)
