#!/usr/bin/env python3
"""Selbsttest fuer scripts/top_tags.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_top_tags.py

Oeffnet keine echten Spieldateien: `open_game_resource` und `paths.GAME_DIR`
werden gepatcht, die Ressourcen sind kleine Fakes.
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

import top_tags as mod  # noqa: E402

SENTINEL = "/tmp/fake-comi-game-dir"
COMI_PATH = os.path.join(SENTINEL, "COMI.LA0")


class Element:
    def __init__(self, tag, children=None):
        self.tag = tag
        self._children = list(children or [])

    def children(self):
        return list(self._children)


class Tree:
    def __init__(self, children=None):
        self._children = list(children or [])

    def children(self):
        return list(self._children)


class FakeGame:
    def __init__(self, resources=None):
        self._resources = list(resources or [])

    def read_resources(self):
        return list(self._resources)


def run_main(resources):
    game = FakeGame(resources)
    buf = io.StringIO()
    with mock.patch.object(mod.paths, "GAME_DIR", SENTINEL), mock.patch.object(
        mod, "open_game_resource", return_value=game
    ) as opener, contextlib.redirect_stdout(buf):
        rc = mod.main()
    return rc, buf.getvalue(), opener


class TopTagsTest(unittest.TestCase):
    def test_returns_zero_with_no_output_for_empty_resources(self):
        rc, out, _ = run_main([])
        self.assertEqual(rc, 0)
        self.assertEqual(out, "")

    def test_childless_tree_produces_no_output(self):
        rc, out, _ = run_main([Tree([])])
        self.assertEqual(rc, 0)
        self.assertEqual(out, "")

    def test_open_game_resource_receives_sentinel_comi_la0(self):
        _, _, opener = run_main([])
        opener.assert_called_once_with(COMI_PATH)
        self.assertEqual(opener.call_count, 1)

    def test_counts_nested_children_across_two_trees(self):
        resources = [
            Tree([
                Element("A"),
                Element("A"),
                Element("B"),
                Element("A", [Element("Z")]),
            ]),
            Tree([
                Element("B"),
                Element("C"),
            ]),
        ]
        rc, out, _ = run_main(resources)
        self.assertEqual(rc, 0)
        lines = out.splitlines()
        self.assertEqual(len(lines), 3)
        self.assertEqual(
            [line.split() for line in lines],
            [["A", "3"], ["B", "2"], ["C", "1"]],
        )

    def test_case_sensitive_tag_names(self):
        resources = [
            Tree([
                Element("OBIM"),
                Element("OBIM"),
                Element("obim"),
            ])
        ]
        _, out, _ = run_main(resources)
        lines = out.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(
            [line.split() for line in lines],
            [["OBIM", "2"], ["obim", "1"]],
        )

    def test_output_format_left_tag_right_number_exact(self):
        resources = [Tree([Element("LECF"), Element("LECF")])]
        _, out, _ = run_main(resources)
        self.assertEqual(out, "LECF       2\n")
        self.assertEqual(len(out.splitlines()[0]), 12)
        self.assertEqual(repr(out.splitlines()[0]), repr("LECF       2"))

    def test_top_12_limit_drops_rank_13(self):
        elements = []
        for rank, count in enumerate(range(13, 1, -1), start=1):
            tag = "T%02d" % rank
            elements.extend(Element(tag) for _ in range(count))
        elements.append(Element("LOW"))
        _, out, _ = run_main([Tree(elements)])
        lines = out.splitlines()
        self.assertEqual(len(lines), 12)
        tags = [line.split()[0] for line in lines]
        self.assertEqual(tags, ["T%02d" % rank for rank in range(1, 13)])
        self.assertNotIn("LOW", tags)

    def test_ties_keep_first_occurrence_order(self):
        resources = [
            Tree([
                Element("a"),
                Element("b"),
                Element("a"),
                Element("b"),
            ])
        ]
        _, out, _ = run_main(resources)
        lines = out.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual([line.split() for line in lines], [["a", "2"], ["b", "2"]])

    def test_single_tree_with_children_counts(self):
        resources = [Tree([Element("FLOB"), Element("FLOB"), Element("LECF")])]
        rc, out, _ = run_main(resources)
        self.assertEqual(rc, 0)
        self.assertEqual(
            [line.split() for line in out.splitlines()],
            [["FLOB", "2"], ["LECF", "1"]],
        )

    def test_only_direct_tree_children_are_counted(self):
        resources = [Tree([Element("A", [Element("Z"), Element("Z")])])]
        _, out, _ = run_main(resources)
        self.assertEqual(
            [line.split() for line in out.splitlines()],
            [["A", "1"]],
        )

    def test_most_common_orders_by_descending_count(self):
        resources = [
            Tree([
                Element("C"),
                Element("B"),
                Element("A"),
                Element("A"),
                Element("B"),
                Element("A"),
            ])
        ]
        _, out, _ = run_main(resources)
        self.assertEqual(
            [line.split() for line in out.splitlines()],
            [["A", "3"], ["B", "2"], ["C", "1"]],
        )

    def test_counts_accumulate_over_multiple_resources(self):
        resources = [
            Tree([Element("R")]),
            Tree([Element("R")]),
            Tree([Element("R")]),
        ]
        rc, out, _ = run_main(resources)
        self.assertEqual(rc, 0)
        self.assertEqual(out, "R          3\n")


if __name__ == "__main__":
    unittest.main()
