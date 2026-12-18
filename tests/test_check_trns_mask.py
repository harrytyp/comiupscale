#!/usr/bin/env python3
"""Tests fuer scripts/check_trns_mask.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_check_trns_mask.py

Patched die Nutcracker-Funktionen und prueft die Ausgabe von main mit
synthetischen Raeumen und kleinen PIL-Bildern im Modus P.
"""
import contextlib
import io
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
TOOLS_DIR = os.path.join(ROOT, "tools")
for path in (SCRIPTS_DIR, TOOLS_DIR):
    if path not in sys.path:
        sys.path.insert(0, path)

import check_trns_mask  # noqa: E402


def make_palette(red_index=255):
    palette = [0] * 768
    palette[red_index * 3:red_index * 3 + 3] = [255, 0, 0]
    return palette


def make_image(pixels):
    width = len(pixels[0])
    height = len(pixels)
    image = Image.new("P", (width, height))
    for y, row in enumerate(pixels):
        for x, value in enumerate(row):
            image.putpixel((x, y), value)
    return image


class CheckTrnsMaskTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = self._tmp.name
        self.opened_path = None
        self.settings_calls = 0

    def run_main(self, specs, args=(), argv0="check_trns_mask.py"):
        lflfs = []
        lookup = {}
        for spec in specs:
            attribs = {} if not spec.get("has_gid", True) else {"gid": spec["gid"]}
            lflf = types.SimpleNamespace(attribs=attribs)
            lookup[id(lflf)] = spec
            lflfs.append(lflf)

        root = types.SimpleNamespace(children=lambda: lflfs)
        gameres = types.SimpleNamespace(read_resources=lambda: [root])

        def fake_open(path):
            self.opened_path = path
            return gameres

        def fake_get_rooms(children):
            return list(children)

        def fake_read_room_settings(lflf):
            self.settings_calls += 1
            spec = lookup[id(lflf)]
            header = types.SimpleNamespace(transparency=spec.get("trns"))
            palette = spec.get("palette", make_palette())
            room = types.SimpleNamespace(spec=spec)
            return header, palette, room, None

        def fake_read_objects(header, room, depth):
            self.assertEqual(depth, 8)
            return list(room.spec.get("objects", []))

        out = io.StringIO()
        argv = [argv0, self.tmp] + list(args)
        with mock.patch.object(
            check_trns_mask, "open_game_resource", fake_open
        ), mock.patch.object(
            check_trns_mask, "get_rooms", fake_get_rooms
        ), mock.patch.object(
            check_trns_mask, "read_room_settings", fake_read_room_settings
        ), mock.patch.object(
            check_trns_mask, "read_objects", fake_read_objects
        ), mock.patch.object(
            sys, "argv", argv
        ), contextlib.redirect_stdout(out):
            result = check_trns_mask.main()
        return out.getvalue(), result

    def obj(self, name, pixels):
        return ("PATH", name, make_image(pixels), 0, 0)

    def test_open_game_resource_receives_comi_la0_path(self):
        self.run_main([])
        self.assertEqual(self.opened_path, self.tmp + "/COMI.LA0")

    def test_trns_255_prints_transparency_and_palette_color(self):
        spec = {
            "gid": 1,
            "trns": 255,
            "palette": make_palette(255),
            "objects": [self.obj("rot", [[255, 0], [0, 0]])],
        }
        out, _ = self.run_main([spec])
        self.assertIn("Raum 1", out)
        self.assertIn("TRNS=255", out)
        self.assertIn("Farbe=(255, 0, 0)", out)
        self.assertIn("rot", out)

    def test_missing_trns_prints_none_and_minus_one_share(self):
        spec = {
            "gid": 1,
            "trns": None,
            "objects": [self.obj("ohne", [[0, 0], [0, 0]])],
        }
        out, _ = self.run_main([spec])
        self.assertIn("TRNS=None", out)
        self.assertIn("Farbe=n/a", out)
        self.assertIn("Anteil TRNS-Index: -100.0%", out)

    def test_trns_with_empty_palette_prints_na(self):
        spec = {
            "gid": 1,
            "trns": 7,
            "palette": [],
            "objects": [self.obj("leer", [[0, 0], [0, 0]])],
        }
        out, _ = self.run_main([spec])
        self.assertIn("TRNS=7", out)
        self.assertIn("Farbe=n/a", out)
        self.assertNotIn("Farbe=(", out)

    def test_trns_with_none_palette_prints_na(self):
        spec = {
            "gid": 1,
            "trns": 7,
            "palette": None,
            "objects": [self.obj("keine", [[0, 0], [0, 0]])],
        }
        out, _ = self.run_main([spec])
        self.assertIn("TRNS=7", out)
        self.assertIn("Farbe=n/a", out)

    def test_default_selection_skips_unlisted_room(self):
        spec = {"gid": 9, "trns": None, "objects": []}
        out, _ = self.run_main([spec])
        self.assertNotIn("Raum 9", out)
        self.assertEqual(self.settings_calls, 0)
        self.assertIn("keine der Raeume gefunden:", out)

    def test_explicit_room_argument_includes_unlisted_room(self):
        spec = {"gid": 9, "trns": None, "objects": []}
        out, _ = self.run_main([spec], args=["9"])
        self.assertIn("Raum 9", out)
        self.assertNotIn("keine der Raeume gefunden:", out)

    def test_only_first_four_objects_are_printed(self):
        objects = [
            self.obj("obj%d" % i, [[0, 0], [0, 0]]) for i in range(6)
        ]
        spec = {"gid": 1, "trns": None, "objects": objects}
        out, _ = self.run_main([spec])
        for i in range(4):
            self.assertIn("obj%d" % i, out)
        self.assertNotIn("obj4", out)
        self.assertNotIn("obj5", out)
        self.assertEqual(out.count("Anteil TRNS-Index:"), 4)

    def test_share_75_percent_for_three_of_four_pixels(self):
        spec = {
            "gid": 1,
            "trns": 255,
            "objects": [self.obj("drei", [[255, 255], [255, 0]])],
        }
        out, _ = self.run_main([spec])
        drei_lines = [line for line in out.splitlines() if "drei" in line]
        self.assertEqual(len(drei_lines), 1)
        self.assertIn("Anteil TRNS-Index:", drei_lines[0])
        self.assertIn("75.0%", drei_lines[0])

    def test_share_zero_percent_without_trns_pixels(self):
        spec = {
            "gid": 1,
            "trns": 255,
            "objects": [self.obj("null", [[1, 2], [3, 4]])],
        }
        out, _ = self.run_main([spec])
        null_lines = [line for line in out.splitlines() if "null" in line]
        self.assertEqual(len(null_lines), 1)
        self.assertIn("Anteil TRNS-Index:", null_lines[0])
        self.assertIn("0.0%", null_lines[0])

    def test_border_majority_index_is_reported(self):
        spec = {
            "gid": 1,
            "trns": None,
            "objects": [self.obj("rand", [[5, 5], [5, 3]])],
        }
        out, _ = self.run_main([spec])
        rand_lines = [line for line in out.splitlines() if "rand" in line]
        self.assertEqual(len(rand_lines), 1)
        self.assertIn("Randindex: 5", rand_lines[0])

    def test_no_matching_room_prints_missing_message_with_wanted_list(self):
        spec = {"gid": 9, "trns": None, "objects": []}
        out, _ = self.run_main([spec])
        self.assertIn("keine der Raeume gefunden:", out)
        self.assertIn("[1, 3, 22, 28]", out)

    def test_no_matching_room_prints_custom_wanted_list(self):
        out, _ = self.run_main([], args=["9", "10"])
        self.assertIn("keine der Raeume gefunden: [9, 10]", out)

    def test_main_always_returns_none(self):
        spec = {"gid": 1, "trns": None, "objects": []}
        _, result = self.run_main([spec])
        self.assertIsNone(result)

    def test_room_without_gid_defaults_to_zero(self):
        spec = {"has_gid": False, "trns": None, "objects": []}
        out, _ = self.run_main([spec], args=["0"])
        self.assertIn("Raum 0", out)


if __name__ == "__main__":
    unittest.main()
