#!/usr/bin/env python3
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import dump_dobj


class FakeElement:
    def __init__(self, tag=None, data=None, children=None, attribs=None):
        if tag is not None:
            self.tag = tag
        self._data = data
        self._children = list(children or [])
        if attribs is not None:
            self.attribs = attribs

    def data(self):
        return self._data

    def children(self):
        return self._children


class TestFindDobj(unittest.TestCase):
    def test_matches_uppercase_dobj_tag(self):
        el = FakeElement(tag="DOBJ", data=b"x")
        self.assertEqual(dump_dobj.find_dobj([el]), b"x")

    def test_matches_lowercase_dobj_tag(self):
        el = FakeElement(tag="dobj", data=b"lower")
        self.assertEqual(dump_dobj.find_dobj([el]), b"lower")

    def test_matches_tag_endswith_dobj_without_separator(self):
        el = FakeElement(tag="FOOB_OBJDOBJ", data=b"endswith")
        self.assertEqual(dump_dobj.find_dobj([el]), b"endswith")

    def test_non_string_tag_uses_attribs_name(self):
        el = FakeElement(tag=123, attribs={"name": "DOBJ"}, data=b"attr")
        self.assertEqual(dump_dobj.find_dobj([el]), b"attr")

    def test_matching_tag_without_data_is_skipped_for_child(self):
        child = FakeElement(tag="DOBJ", data=b"child")
        parent = FakeElement(tag="DOBJ", data=None, children=[child])
        self.assertEqual(dump_dobj.find_dobj([parent]), b"child")

    def test_matching_tag_without_data_is_skipped_for_next_element(self):
        empty = FakeElement(tag="DOBJ", data=None)
        good = FakeElement(tag="DOBJ", data=b"next")
        self.assertEqual(dump_dobj.find_dobj([empty, good]), b"next")

    def test_nested_children_are_searched_recursively(self):
        leaf = FakeElement(tag="DOBJ", data=b"deep")
        middle = FakeElement(tag="ROOT", data=None, children=[leaf])
        top = FakeElement(tag="INDEX", data=None, children=[middle])
        self.assertEqual(dump_dobj.find_dobj([top]), b"deep")

    def test_returns_none_without_match(self):
        elements = [
            FakeElement(tag="ROOT", data=None),
            FakeElement(tag="OTHER", data=b"ignored"),
        ]
        self.assertIsNone(dump_dobj.find_dobj(elements))

    def test_returns_none_for_empty_list(self):
        self.assertIsNone(dump_dobj.find_dobj([]))

    def test_object_without_tag_or_children_is_skipped(self):
        self.assertIsNone(dump_dobj.find_dobj([object()]))

    def test_object_without_tag_or_children_does_not_block_later_match(self):
        good = FakeElement(tag="DOBJ", data=b"later")
        self.assertEqual(dump_dobj.find_dobj([object(), good]), b"later")


class TestMain(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmpdir = self._tmp.name

    def run_main(self, args, entries=(), dobj_data=b"payload"):
        fake_game = mock.Mock()
        fake_game.index = ["INDEX"]
        out = io.StringIO()
        with (
            mock.patch.object(
                dump_dobj, "load_resource", return_value=fake_game
            ) as load_mock,
            mock.patch.object(
                dump_dobj, "find_dobj_in_elements", return_value=dobj_data
            ) as find_mock,
            mock.patch.object(
                dump_dobj, "read_dobj_v8", return_value=list(entries)
            ) as read_mock,
            mock.patch.object(dump_dobj.paths, "GAME_DIR", self.tmpdir),
            mock.patch.object(
                dump_dobj.sys, "argv", ["dump_dobj.py"] + list(args)
            ),
            contextlib.redirect_stdout(out),
        ):
            rc = dump_dobj.main()
        return rc, out.getvalue().splitlines(), load_mock, find_mock, read_mock, fake_game

    def test_missing_dobj_prints_message_and_returns_one(self):
        rc, lines, load_mock, find_mock, read_mock, fake_game = self.run_main(
            [], dobj_data=None
        )
        self.assertEqual(rc, 1)
        self.assertEqual(lines, ["DOBJ nicht gefunden"])
        load_mock.assert_called_once_with(os.path.join(self.tmpdir, "COMI.LA0"))
        find_mock.assert_called_once_with(fake_game.index)
        self.assertFalse(read_mock.called)

    def test_empty_dobj_prints_zero_header_and_returns_zero(self):
        rc, lines, load_mock, find_mock, read_mock, fake_game = self.run_main([], [])
        self.assertEqual(rc, 0)
        self.assertEqual(lines, ["# DOBJ-Eintraege gesamt: 0"])
        load_mock.assert_called_once_with(os.path.join(self.tmpdir, "COMI.LA0"))
        find_mock.assert_called_once_with(fake_game.index)
        read_mock.assert_called_once_with(b"payload")

    def test_two_entries_without_filter_print_both_rows(self):
        entries = [
            ("alpha", (1, 2, 3, 4)),
            ("beta", (5, 6, 7, 8)),
        ]
        rc, lines, *_ = self.run_main([], entries)
        self.assertEqual(rc, 0)
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0], "# DOBJ-Eintraege gesamt: 2")
        self.assertIn("    1  alpha", lines[1])
        self.assertIn("room=3    state=2   class=4", lines[1])
        self.assertIn("    5  beta", lines[2])
        self.assertIn("room=7    state=6   class=8", lines[2])

    def test_room_argument_filters_by_room(self):
        entries = [
            ("alpha", (1, 2, 15, 4)),
            ("beta", (5, 6, 16, 8)),
        ]
        rc, lines, *_ = self.run_main(["15"], entries)
        self.assertEqual(rc, 0)
        self.assertEqual(lines[0], "# DOBJ-Eintraege gesamt: 2")
        self.assertEqual(len(lines), 2)
        self.assertIn("alpha", lines[1])
        self.assertNotIn("beta", "\n".join(lines))

    def test_obj_argument_filters_by_object_id(self):
        entries = [
            ("alpha", (398, 2, 3, 4)),
            ("beta", (399, 6, 7, 8)),
        ]
        rc, lines, *_ = self.run_main(["--obj", "398"], entries)
        self.assertEqual(rc, 0)
        self.assertEqual(lines[0], "# DOBJ-Eintraege gesamt: 2")
        self.assertEqual(len(lines), 2)
        self.assertIn("398", lines[1])
        self.assertIn("alpha", lines[1])
        self.assertNotIn("399", "\n".join(lines))

    def test_filter_with_empty_selection_prints_header_only(self):
        entries = [
            ("alpha", (1, 2, 3, 4)),
            ("beta", (5, 6, 7, 8)),
        ]
        rc, lines, *_ = self.run_main(["99"], entries)
        self.assertEqual(rc, 0)
        self.assertEqual(lines, ["# DOBJ-Eintraege gesamt: 2"])


if __name__ == "__main__":
    unittest.main()
