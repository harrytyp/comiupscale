#!/usr/bin/env python3
"""Tests fuer scripts/check_hd_dumps.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_check_hd_dumps.py
Oder:     python3 tests/test_check_hd_dumps.py

Legt synthetische Dumps in einem TemporaryDirectory an und prueft die
Rueckgabetexte von analyze_dump sowie die Raumauswertung von main.
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import check_hd_dumps  # noqa: E402


class AnalyzeDumpTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = self._tmp.name

    def write_bytes(self, name, data):
        path = os.path.join(self.tmp, name)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def test_missing_file_reports_miss_not_found(self):
        path = os.path.join(self.tmp, "fehlt.raw")
        result = check_hd_dumps.analyze_dump(path, "composite", 4, 4, 4)
        self.assertIn("MISS", result)
        self.assertIn("NOT FOUND", result)
        self.assertIn(path, result)

    def test_empty_file_reports_miss_empty_file(self):
        path = self.write_bytes("leer.raw", b"")
        result = check_hd_dumps.analyze_dump(path, "composite", 4, 4, 4)
        self.assertIn("MISS", result)
        self.assertIn("EMPTY file", result)

    def test_short_file_reports_warn_wrong_size(self):
        path = self.write_bytes("kurz.raw", bytes([1, 2, 3]))
        result = check_hd_dumps.analyze_dump(path, "composite", 4, 4, 4)
        self.assertIn("WARN", result)
        self.assertIn("wrong size: 3 (expected 64)", result)

    def test_two_unique_bytes_reports_same_value(self):
        path = self.write_bytes("zwei.raw", bytes([0, 1]) * 32)
        result = check_hd_dumps.analyze_dump(path, "composite", 4, 4, 4)
        self.assertIn("WARN", result)
        self.assertIn("all pixels same value", result)

    def test_all_zero_file_reports_zero_and_same_value(self):
        path = self.write_bytes("nullen.raw", bytes(64))
        result = check_hd_dumps.analyze_dump(path, "composite", 4, 4, 4)
        self.assertIn("WARN", result)
        self.assertIn("all zeros (no content)", result)
        self.assertIn("all pixels same value", result)

    def test_filled_file_reports_ok_with_dimensions_and_size(self):
        data = bytes(range(1, 65))
        path = self.write_bytes("gefuellt.raw", data)
        result = check_hd_dumps.analyze_dump(path, "composite", 4, 4, 4)
        self.assertIn("OK", result)
        self.assertIn("4x4 64 bytes OK", result)


class MainTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = self._tmp.name

    def write_bytes(self, name, data):
        path = os.path.join(self.tmp, name)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def run_main(self, argv):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", argv):
            with contextlib.redirect_stdout(out):
                try:
                    check_hd_dumps.main()
                except SystemExit as exc:
                    self.fail(f"unexpected SystemExit {exc.code}")
        return out.getvalue()

    def run_main_exit(self, argv, expected_code):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", argv):
            with contextlib.redirect_stdout(out):
                with self.assertRaises(SystemExit) as raised:
                    check_hd_dumps.main()
        self.assertEqual(raised.exception.code, expected_code)
        return out.getvalue()

    def test_no_argument_exits_with_code_one(self):
        out = self.run_main_exit(["check_hd_dumps.py"], 1)
        self.assertIn("Usage:", out)

    def test_empty_directory_exits_zero_with_no_files_message(self):
        out = self.run_main_exit(["check_hd_dumps.py", self.tmp], 0)
        self.assertIn("No hd_dump_*.raw files found.", out)

    def test_small_composite_and_state_file(self):
        self.write_bytes("hd_dump_42_composite.raw", bytes([1, 2, 3]) * 16)
        self.write_bytes("hd_dump_42_state.txt", b"hdScale=4\n")
        out = self.run_main(["check_hd_dumps.py", self.tmp])
        self.assertIn("--- Room 42 ---", out)
        self.assertIn("  state: hdScale=4", out)
        self.assertIn("composite too small", out)

    def test_full_composite_reports_healthy(self):
        size = 2560 * 1920 * 4
        pattern = bytes(range(256))
        data = (pattern * ((size // len(pattern)) + 1))[:size]
        self.write_bytes("hd_dump_42_composite.raw", data)
        out = self.run_main(["check_hd_dumps.py", self.tmp])
        self.assertIn("OK  All dumps look healthy", out)


if __name__ == "__main__":
    unittest.main()
