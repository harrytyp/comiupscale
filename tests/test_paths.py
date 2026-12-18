#!/usr/bin/env python3
"""Selbsttest fuer scripts/paths.py (stdlib unittest, kein pytest noetig).

Aufruf:  python3 tests/test_paths.py
Braucht nur die Standardbibliothek.
"""
import contextlib
import io
import os
import sys
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import paths as paths_mod  # noqa: E402


class PathsTest(unittest.TestCase):
    def test_project_root_is_parent_of_scripts(self):
        self.assertEqual(paths_mod.PROJECT_ROOT,
                         os.path.normpath(ROOT))
        self.assertTrue(os.path.isdir(
            os.path.join(paths_mod.PROJECT_ROOT, "scripts")))
        self.assertTrue(os.path.isdir(
            os.path.join(paths_mod.PROJECT_ROOT, "launcher")))

    def test_path_joins_parts_under_project_root(self):
        with patch.object(paths_mod, "trace", False):
            resolved = paths_mod._path("a", "b")
        expected = os.path.normpath(
            os.path.join(paths_mod.PROJECT_ROOT, "a", "b"))
        self.assertEqual(resolved, expected)

    def test_path_normalizes_parent_segments(self):
        with patch.object(paths_mod, "trace", False):
            resolved = paths_mod._path("a", "..", "b")
        expected = os.path.normpath(
            os.path.join(paths_mod.PROJECT_ROOT, "a", "..", "b"))
        self.assertEqual(resolved, expected)
        self.assertEqual(resolved, os.path.join(paths_mod.PROJECT_ROOT, "b"))

    def test_path_without_parts_returns_project_root(self):
        with patch.object(paths_mod, "trace", False):
            resolved = paths_mod._path()
        self.assertEqual(resolved, paths_mod.PROJECT_ROOT)

    def test_trace_marks_existing_and_missing_paths(self):
        before = paths_mod.trace
        missing = "__paths_test_missing_probe__"
        self.assertFalse(
            os.path.exists(os.path.join(paths_mod.PROJECT_ROOT, missing)))
        out = io.StringIO()
        with patch.object(paths_mod, "trace", True):
            with contextlib.redirect_stdout(out):
                paths_mod._path("scripts")
                paths_mod._path(missing)
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("[paths]", lines[0])
        self.assertIn("✓", lines[0])
        self.assertIn("scripts", lines[0])
        self.assertIn("[paths]", lines[1])
        self.assertIn("✗", lines[1])
        self.assertIn(missing, lines[1])
        self.assertEqual(paths_mod.trace, before)

    def test_trace_attribute_is_restored_by_patch(self):
        before = paths_mod.trace
        with patch.object(paths_mod, "trace", not before):
            self.assertEqual(paths_mod.trace, not before)
        self.assertEqual(paths_mod.trace, before)

    def test_game_dir_is_game_under_project_root(self):
        self.assertTrue(paths_mod.GAME_DIR.endswith(os.sep + "game"))
        self.assertTrue(
            paths_mod.GAME_DIR.startswith(paths_mod.PROJECT_ROOT + os.sep))
        self.assertEqual(paths_mod.GAME_DIR,
                         os.path.normpath(
                             os.path.join(paths_mod.PROJECT_ROOT, "game")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
