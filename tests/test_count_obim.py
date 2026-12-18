#!/usr/bin/env python3
import contextlib
import io
import os
import sys
import unittest
from unittest import mock

sys.dont_write_bytecode = True

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(PROJECT_ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import count_obim


MISSING = object()


class FakeElement:
    def __init__(self, tag="", attribs=None, children=None):
        self.tag = tag
        self.attribs = {} if attribs is None else dict(attribs)
        self._children = list(children or [])

    def children(self):
        return list(self._children)


class FakeSputm:
    def find(self, name, element):
        for child in element.children():
            if getattr(child, "tag", None) == name:
                return child
        return None

    def findall(self, name, element):
        return [
            child
            for child in element.children()
            if getattr(child, "tag", None) == name
        ]


class FakeGameResource:
    def __init__(self, root):
        self.root = root

    def read_resources(self):
        return self.root


def make_room(gid=MISSING, room_tag="ROOM", obim=0, rmim=0):
    room_children = [
        FakeElement("OBIM") for _ in range(obim)
    ] + [FakeElement("RMIM") for _ in range(rmim)]
    lflf_children = (
        [FakeElement(room_tag, children=room_children)] if room_tag else []
    )
    attribs = {} if gid is MISSING else {"gid": gid}
    return FakeElement("LFLF", attribs=attribs, children=lflf_children)


def make_root(rooms):
    return [FakeElement("TOP", children=rooms)]


class TestCountObim(unittest.TestCase):
    def run_main(self, rooms, argv=None):
        if argv is None:
            argv = ["count_obim.py"]
        resource = FakeGameResource(make_root(rooms))
        out = io.StringIO()
        with mock.patch.object(
            count_obim, "open_game_resource", return_value=resource
        ) as opener, mock.patch.object(
            count_obim, "get_rooms", side_effect=lambda children: list(children)
        ), mock.patch.object(
            count_obim, "sputm", FakeSputm()
        ), mock.patch.object(
            count_obim.sys, "argv", argv
        ):
            with contextlib.redirect_stdout(out):
                result = count_obim.main()
        return out.getvalue(), result, opener

    def test_two_rooms_without_filter_print_both_and_total(self):
        rooms = [
            make_room(gid=9, obim=3, rmim=1),
            make_room(gid=30, obim=0, rmim=2),
        ]
        output, result, _ = self.run_main(rooms)
        self.assertIsNone(result)
        self.assertEqual(
            output,
            "Raum 9    OBIM=  3  RMIM=  1\n"
            "Raum 30   OBIM=  0  RMIM=  2\n"
            "OBIM gesamt: 3\n",
        )

    def test_filter_room_9_prints_only_room_9_without_total(self):
        rooms = [
            make_room(gid=9, obim=3, rmim=1),
            make_room(gid=30, obim=0, rmim=2),
        ]
        output, result, _ = self.run_main(rooms, ["count_obim.py", "9"])
        self.assertIsNone(result)
        self.assertEqual(output, "Raum 9    OBIM=  3  RMIM=  1\n")
        self.assertNotIn("OBIM gesamt", output)

    def test_multiple_filters_print_matching_rooms_only(self):
        rooms = [
            make_room(gid=9, obim=3, rmim=1),
            make_room(gid=30, obim=1, rmim=2),
            make_room(gid=40, obim=5, rmim=0),
        ]
        output, _, _ = self.run_main(rooms, ["count_obim.py", "9", "40"])
        self.assertEqual(
            output,
            "Raum 9    OBIM=  3  RMIM=  1\n"
            "Raum 40   OBIM=  5  RMIM=  0\n",
        )
        self.assertNotIn("OBIM gesamt", output)

    def test_filter_without_match_prints_nothing(self):
        rooms = [make_room(gid=9, obim=3, rmim=1)]
        output, _, _ = self.run_main(rooms, ["count_obim.py", "99"])
        self.assertEqual(output, "")

    def test_missing_gid_defaults_to_room_zero(self):
        rooms = [make_room(gid=MISSING, obim=2, rmim=1)]
        output, _, _ = self.run_main(rooms)
        self.assertEqual(
            output,
            "Raum 0    OBIM=  2  RMIM=  1\n"
            "OBIM gesamt: 2\n",
        )

    def test_none_gid_defaults_to_room_zero(self):
        rooms = [make_room(gid=None, obim=1, rmim=4)]
        output, _, _ = self.run_main(rooms)
        self.assertEqual(
            output,
            "Raum 0    OBIM=  1  RMIM=  4\n"
            "OBIM gesamt: 1\n",
        )

    def test_filter_zero_matches_room_zero(self):
        rooms = [
            make_room(gid=MISSING, obim=2, rmim=1),
            make_room(gid=5, obim=4, rmim=4),
        ]
        output, _, _ = self.run_main(rooms, ["count_obim.py", "0"])
        self.assertEqual(output, "Raum 0    OBIM=  2  RMIM=  1\n")
        self.assertNotIn("OBIM gesamt", output)

    def test_missing_room_uses_rmda_fallback(self):
        rooms = [make_room(gid=11, room_tag="RMDA", obim=4, rmim=3)]
        output, _, _ = self.run_main(rooms)
        self.assertEqual(
            output,
            "Raum 11   OBIM=  4  RMIM=  3\n"
            "OBIM gesamt: 4\n",
        )

    def test_missing_room_and_rmda_gives_zero_counts_without_crash(self):
        rooms = [make_room(gid=7, room_tag=None, obim=5, rmim=5)]
        output, _, _ = self.run_main(rooms)
        self.assertEqual(
            output,
            "Raum 7    OBIM=  0  RMIM=  0\n"
            "OBIM gesamt: 0\n",
        )

    def test_empty_resource_list_prints_only_total_zero(self):
        output, result, _ = self.run_main([])
        self.assertIsNone(result)
        self.assertEqual(output, "OBIM gesamt: 0\n")

    def test_invalid_filter_raises_value_error_before_opening_resource(self):
        out = io.StringIO()
        with mock.patch.object(
            count_obim, "open_game_resource"
        ) as opener, mock.patch.object(
            count_obim.sys, "argv", ["count_obim.py", "abc"]
        ):
            with contextlib.redirect_stdout(out):
                with self.assertRaises(ValueError):
                    count_obim.main()
        self.assertEqual(opener.call_count, 0)
        self.assertEqual(out.getvalue(), "")

    def test_main_returns_none_so_sys_exit_ends_with_zero_code(self):
        output, result, _ = self.run_main(
            [make_room(gid=9, obim=1, rmim=0)]
        )
        self.assertEqual(output, "Raum 9    OBIM=  1  RMIM=  0\nOBIM gesamt: 1\n")
        self.assertIsNone(result)
        with self.assertRaises(SystemExit) as caught:
            sys.exit(result)
        self.assertIsNone(caught.exception.code)

    def test_open_game_resource_gets_comi_la0_under_game_dir(self):
        _, _, opener = self.run_main([make_room(gid=9, obim=0, rmim=0)])
        opener.assert_called_once_with(
            os.path.join(count_obim.paths.GAME_DIR, "COMI.LA0")
        )


if __name__ == "__main__":
    unittest.main()
