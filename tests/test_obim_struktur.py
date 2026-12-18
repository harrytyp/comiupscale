#!/usr/bin/env python3
"""Selbsttest fuer scripts/obim_struktur.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_obim_struktur.py

Alle Spieldateien sind Fakes: weder paths.GAME_DIR noch echte Ressourcen werden
geoeffnet. open_game_resource, get_rooms und sputm sind gepatcht.
"""
import contextlib
import io
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import obim_struktur as obs  # noqa: E402

SENTINEL_GAME_DIR = "/sentinel/comi-game-dir-does-not-exist"


class FakeElement:
    def __init__(self, tag, attribs=None, children=None):
        self.tag = tag
        self.attribs = dict(attribs or {})
        self._children = list(children or [])

    def children(self):
        return list(self._children)


class FakeSputm:
    def __init__(self):
        self.find_calls = []
        self.findall_calls = []

    def find(self, name, el):
        self.find_calls.append((name, el))
        if el is None:
            return None
        for child in el.children():
            if child.tag == name:
                return child
        return None

    def findall(self, name, el):
        self.findall_calls.append((name, el))
        if el is None:
            return []
        return [child for child in el.children() if child.tag == name]


class FakeResource:
    def __init__(self, children=None):
        self._children = list(children or [])

    def children(self):
        return list(self._children)


class FakeGame:
    def __init__(self, resources):
        self._resources = list(resources)

    def read_resources(self):
        return list(self._resources)


def make_obim(tags=()):
    return FakeElement("OBIM", children=[FakeElement(tag) for tag in tags])


def make_lflf(gid=None, room_children=None, include_gid=True):
    attribs = {}
    if include_gid:
        attribs["gid"] = gid
    return FakeElement("LFLF", attribs=attribs, children=room_children or [])


def make_room_with_obims(obims, rmda_obims=None, include_room=True):
    children = []
    if include_room:
        children.append(FakeElement(
            "ROOM", children=[make_obim(tags) for tags in obims]))
    if rmda_obims is not None:
        children.append(FakeElement(
            "RMDA", children=[make_obim(tags) for tags in rmda_obims]))
    return children


class MainTest(unittest.TestCase):
    def run_main(self, argv, resources, get_rooms_side_effect=None, sputm=None):
        sputm = sputm if sputm is not None else FakeSputm()
        game = FakeGame(resources)
        if get_rooms_side_effect is None:
            get_rooms_side_effect = lambda children: children
        with mock.patch.object(obs.paths, "GAME_DIR", SENTINEL_GAME_DIR), \
                mock.patch.object(sys, "argv", ["obim_struktur.py"] + [str(a) for a in argv]), \
                mock.patch.object(obs, "open_game_resource", return_value=game) as open_mock, \
                mock.patch.object(obs, "get_rooms", side_effect=get_rooms_side_effect) as rooms_mock, \
                mock.patch.object(obs, "sputm", sputm):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = obs.main()
        return {
            "rc": rc,
            "out": out.getvalue(),
            "lines": out.getvalue().splitlines(),
            "open_mock": open_mock,
            "rooms_mock": rooms_mock,
            "sputm": sputm,
        }

    def test_open_game_resource_uses_sentinel_collao_path(self):
        room = make_lflf(gid=0, room_children=make_room_with_obims([["AKOS"]]))
        result = self.run_main(["0"], [FakeResource([room])])
        self.assertEqual(result["rc"], 0)
        result["open_mock"].assert_called_once_with(
            os.path.join(SENTINEL_GAME_DIR, "COMI.LA0"))

    def test_seven_obims_prints_count_and_only_five_obim_lines(self):
        obims = [["AKOS"] for _ in range(7)]
        room = make_lflf(gid=9, room_children=make_room_with_obims(obims))
        result = self.run_main(["9"], [FakeResource([room])])
        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["lines"][0], "Raum 9: 7 OBIM")
        self.assertEqual(len(result["lines"]), 6)
        obim_lines = [line for line in result["lines"] if line.startswith("  OBIM ")]
        self.assertEqual(len(obim_lines), 5)
        for i, line in enumerate(obim_lines):
            self.assertTrue(line.startswith("  OBIM %d:" % i), line)
        self.assertFalse(any("  OBIM 5:" in line or "  OBIM 6:" in line
                             for line in result["lines"]))

    def test_tag_count_per_obim_preserves_first_seen_order(self):
        room = make_lflf(
            gid=9,
            room_children=make_room_with_obims([["AKOS", "AKOS", "OBIM", "OBHD"]]))
        result = self.run_main(["9"], [FakeResource([room])])
        self.assertEqual(result["rc"], 0)
        self.assertEqual(
            result["lines"][1],
            "  OBIM 0: {'AKOS': 2, 'OBIM': 1, 'OBHD': 1}")

    def test_room_found_uses_room_and_counts_obims(self):
        room = make_lflf(gid=9, room_children=make_room_with_obims([["AKOS", "OBHD"]]))
        result = self.run_main(["9"], [FakeResource([room])])
        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["lines"], [
            "Raum 9: 1 OBIM",
            "  OBIM 0: {'AKOS': 1, 'OBHD': 1}",
        ])
        self.assertEqual([name for name, _ in result["sputm"].find_calls], ["ROOM"])

    def test_room_preferred_over_rmda_when_both_present(self):
        room = make_lflf(
            gid=9,
            room_children=make_room_with_obims(
                [["AKOS"]], rmda_obims=[["OBIM"], ["OBHD"]]))
        result = self.run_main(["9"], [FakeResource([room])])
        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["lines"], [
            "Raum 9: 1 OBIM",
            "  OBIM 0: {'AKOS': 1}",
        ])
        self.assertEqual([name for name, _ in result["sputm"].find_calls], ["ROOM"])

    def test_missing_room_falls_back_to_rmda(self):
        room = make_lflf(
            gid=9,
            room_children=make_room_with_obims(
                [], rmda_obims=[["AKOS", "OBHD"]], include_room=False))
        result = self.run_main(["9"], [FakeResource([room])])
        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["lines"], [
            "Raum 9: 1 OBIM",
            "  OBIM 0: {'AKOS': 1, 'OBHD': 1}",
        ])
        self.assertEqual(
            [name for name, _ in result["sputm"].find_calls], ["ROOM", "RMDA"])

    def test_missing_room_and_rmda_prints_zero_obims_and_returns_zero(self):
        room = make_lflf(gid=9, room_children=[])
        result = self.run_main(["9"], [FakeResource([room])])
        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["lines"], ["Raum 9: 0 OBIM"])
        self.assertFalse(any("  OBIM " in line for line in result["lines"]))
        self.assertEqual(
            [name for name, _ in result["sputm"].find_calls], ["ROOM", "RMDA"])

    def test_missing_room_and_rmda_does_not_count_obims_outside_room(self):
        lflf = make_lflf(gid=9, room_children=[make_obim(["AKOS"])])
        result = self.run_main(["9"], [FakeResource([lflf])])
        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["lines"], ["Raum 9: 0 OBIM"])

    def test_missing_gid_counts_as_zero_and_does_not_match_room_nine(self):
        room = make_lflf(
            room_children=make_room_with_obims([["AKOS"]]),
            include_gid=False)
        result = self.run_main(["9"], [FakeResource([room])])
        self.assertEqual(result["rc"], 1)
        self.assertEqual(result["lines"], ["Raum nicht gefunden"])

    def test_none_gid_counts_as_zero_and_matches_room_zero(self):
        room = make_lflf(
            gid=None, include_gid=True,
            room_children=make_room_with_obims([["AKOS", "AKOS"]]))
        result = self.run_main(["0"], [FakeResource([room])])
        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["lines"], [
            "Raum 0: 1 OBIM",
            "  OBIM 0: {'AKOS': 2}",
        ])

    def test_missing_gid_matches_room_zero(self):
        room = make_lflf(
            room_children=make_room_with_obims([["AKOS"]]),
            include_gid=False)
        result = self.run_main(["0"], [FakeResource([room])])
        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["lines"], [
            "Raum 0: 1 OBIM",
            "  OBIM 0: {'AKOS': 1}",
        ])

    def test_room_in_second_resource_is_found(self):
        first = make_lflf(gid=1, room_children=make_room_with_obims([["AKOS"]]))
        second = make_lflf(gid=9, room_children=make_room_with_obims([["OBHD"]]))
        resources = [FakeResource([first]), FakeResource([second])]
        result = self.run_main(["9"], resources)
        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["lines"], [
            "Raum 9: 1 OBIM",
            "  OBIM 0: {'OBHD': 1}",
        ])

    def test_room_in_second_get_rooms_return_is_found(self):
        first = make_lflf(gid=1, room_children=make_room_with_obims([["AKOS"]]))
        second = make_lflf(gid=9, room_children=make_room_with_obims([["AKOS", "OBHD"]]))
        result = self.run_main(
            ["9"],
            [FakeResource([])],
            get_rooms_side_effect=lambda children: [first, second],
        )
        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["lines"], [
            "Raum 9: 1 OBIM",
            "  OBIM 0: {'AKOS': 1, 'OBHD': 1}",
        ])

    def test_stops_after_first_match_and_ignores_later_lflf_same_gid(self):
        first = make_lflf(gid=9, room_children=make_room_with_obims([["AKOS"]]))
        second = make_lflf(
            gid=9,
            room_children=make_room_with_obims([["OBIM"], ["OBHD"], ["AKOS"]]))
        resources = [FakeResource([first]), FakeResource([second])]
        result = self.run_main(["9"], resources)
        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["lines"], [
            "Raum 9: 1 OBIM",
            "  OBIM 0: {'AKOS': 1}",
        ])
        self.assertNotIn("Raum 9: 3 OBIM", result["out"])
        self.assertNotIn("  OBIM 1:", result["out"])

    def test_room_not_found_returns_one(self):
        room = make_lflf(gid=3, room_children=make_room_with_obims([["AKOS"]]))
        result = self.run_main(["9"], [FakeResource([room])])
        self.assertEqual(result["rc"], 1)
        self.assertEqual(result["lines"], ["Raum nicht gefunden"])

    def test_empty_read_resources_prints_not_found_and_returns_one(self):
        result = self.run_main(["9"], [])
        self.assertEqual(result["rc"], 1)
        self.assertEqual(result["lines"], ["Raum nicht gefunden"])
        result["open_mock"].assert_called_once_with(
            os.path.join(SENTINEL_GAME_DIR, "COMI.LA0"))

    def test_non_numeric_argv_raises_value_error(self):
        game = FakeGame([])
        with mock.patch.object(obs.paths, "GAME_DIR", SENTINEL_GAME_DIR), \
                mock.patch.object(sys, "argv", ["obim_struktur.py", "abc"]), \
                mock.patch.object(obs, "open_game_resource", return_value=game) as open_mock, \
                mock.patch.object(obs, "get_rooms", side_effect=lambda children: children) as rooms_mock, \
                mock.patch.object(obs, "sputm", FakeSputm()):
            with self.assertRaises(ValueError):
                obs.main()
        open_mock.assert_not_called()
        rooms_mock.assert_not_called()

    def test_get_rooms_receives_resource_children(self):
        room = make_lflf(gid=9, room_children=make_room_with_obims([["AKOS"]]))
        result = self.run_main(["9"], [FakeResource([room])])
        self.assertEqual(result["rc"], 0)
        result["rooms_mock"].assert_called_once_with([room])

    def test_stdout_is_captured_via_redirect_stdout(self):
        room = make_lflf(gid=9, room_children=make_room_with_obims([["AKOS"]]))
        result = self.run_main(["9"], [FakeResource([room])])
        self.assertIn("Raum 9: 1 OBIM", result["out"])
        self.assertTrue(result["out"].endswith("\n"))


if __name__ == "__main__":
    unittest.main()
