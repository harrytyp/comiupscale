#!/usr/bin/env python3
"""Tests for scripts/deploy_hd.py."""

import contextlib
import io
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

SCRIPTS_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts")
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import deploy_hd


def _write(path, data):
    with open(path, "wb") as fh:
        fh.write(data)


def _result(stdout):
    return types.SimpleNamespace(stdout=stdout)


class TestShutilCopy(unittest.TestCase):
    def test_empty_source_returns_zero_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            os.makedirs(src)
            os.makedirs(dst)
            self.assertEqual(deploy_hd._shutil_copy(src, dst), (0, 0))

    def test_two_pngs_into_empty_dst(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            os.makedirs(src)
            os.makedirs(dst)
            _write(os.path.join(src, "a.png"), b"AAA")
            _write(os.path.join(src, "b.png"), b"BBB")
            self.assertEqual(deploy_hd._shutil_copy(src, dst), (2, 2))
            with open(os.path.join(dst, "a.png"), "rb") as fh:
                self.assertEqual(fh.read(), b"AAA")
            with open(os.path.join(dst, "b.png"), "rb") as fh:
                self.assertEqual(fh.read(), b"BBB")

    def test_existing_png_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            os.makedirs(src)
            os.makedirs(dst)
            _write(os.path.join(src, "a.png"), b"NEW")
            _write(os.path.join(src, "b.png"), b"BBB")
            _write(os.path.join(dst, "a.png"), b"OLD")
            self.assertEqual(deploy_hd._shutil_copy(src, dst), (2, 1))
            with open(os.path.join(dst, "a.png"), "rb") as fh:
                self.assertEqual(fh.read(), b"OLD")
            with open(os.path.join(dst, "b.png"), "rb") as fh:
                self.assertEqual(fh.read(), b"BBB")

    def test_non_png_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            os.makedirs(src)
            os.makedirs(dst)
            _write(os.path.join(src, "a.txt"), b"TXT")
            _write(os.path.join(src, "b.png"), b"PNG")
            self.assertEqual(deploy_hd._shutil_copy(src, dst), (1, 1))
            self.assertFalse(os.path.exists(os.path.join(dst, "a.txt")))
            self.assertTrue(os.path.exists(os.path.join(dst, "b.png")))

    def test_subdirectories_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            os.makedirs(src)
            os.makedirs(dst)
            os.makedirs(os.path.join(src, "sub"))
            os.makedirs(os.path.join(src, "sub.png"))
            _write(os.path.join(src, "sub", "inner.png"), b"INNER")
            _write(os.path.join(src, "sub.png", "x.png"), b"INNER2")
            _write(os.path.join(src, "top.png"), b"TOP")
            self.assertEqual(deploy_hd._shutil_copy(src, dst), (1, 1))
            self.assertTrue(os.path.exists(os.path.join(dst, "top.png")))
            self.assertFalse(os.path.exists(os.path.join(dst, "sub")))
            self.assertFalse(os.path.exists(os.path.join(dst, "sub.png")))

    def test_nothing_to_copy_when_all_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            os.makedirs(src)
            os.makedirs(dst)
            _write(os.path.join(src, "a.png"), b"SRC")
            _write(os.path.join(dst, "a.png"), b"DST")
            self.assertEqual(deploy_hd._shutil_copy(src, dst), (1, 0))


class TestRobocopy(unittest.TestCase):
    def _call(self, stdout):
        with mock.patch("subprocess.run", return_value=_result(stdout)) as run:
            copied = deploy_hd._robocopy("SRC", "DST")
        return copied, run

    def test_empty_output_returns_zero(self):
        copied, _ = self._call("")
        self.assertEqual(copied, 0)

    def test_single_count_line(self):
        copied, _ = self._call("Copied 5 files\n")
        self.assertEqual(copied, 5)

    def test_bare_leading_number_line_is_not_counted(self):
        # _robocopy reads the *second* field; "  5 files" has "files" there.
        copied, _ = self._call("  5 files\n")
        self.assertEqual(copied, 0)

    def test_last_matching_line_wins(self):
        copied, _ = self._call("a 3 x\nb 12 y\n")
        self.assertEqual(copied, 12)

    def test_non_numeric_second_field_returns_zero(self):
        copied, _ = self._call("Total Copied\n")
        self.assertEqual(copied, 0)

    def test_command_arguments(self):
        _, run = self._call("")
        args, kwargs = run.call_args
        cmd = args[0]
        self.assertEqual(cmd[0], "robocopy")
        self.assertEqual(cmd[-1], "//mt:4")
        self.assertIn("SRC", cmd)
        self.assertIn("DST", cmd)
        self.assertEqual(kwargs.get("timeout"), 600)
        self.assertTrue(kwargs.get("capture_output"))
        self.assertTrue(kwargs.get("text"))


class TestMain(unittest.TestCase):
    def _run_main(self, argv):
        buf = io.StringIO()
        with mock.patch.object(sys, "argv", ["deploy_hd.py"] + argv):
            with contextlib.redirect_stdout(buf):
                deploy_hd.main()
        return buf.getvalue()

    def test_missing_source_prints_message_and_does_not_create_dst(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "missing_src")
            dst = os.path.join(tmp, "dst")
            out = self._run_main(["--src", src, "--dst", dst])
            self.assertIn("Source not found", out)
            self.assertFalse(os.path.exists(dst))

    def test_copies_png_and_reports_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            os.makedirs(src)
            _write(os.path.join(src, "a.png"), b"PNG")
            out = self._run_main(["--src", src, "--dst", dst])
            self.assertIn("1 total, 1 newly copied", out)
            self.assertTrue(os.path.exists(os.path.join(dst, "a.png")))

    def test_creates_destination_when_source_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "new_dst")
            os.makedirs(src)
            out = self._run_main(["--src", src, "--dst", dst])
            self.assertTrue(os.path.isdir(dst))
            self.assertIn("0 total, 0 newly copied", out)

    def test_second_run_does_not_recopy(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            os.makedirs(src)
            _write(os.path.join(src, "a.png"), b"PNG")
            self._run_main(["--src", src, "--dst", dst])
            out = self._run_main(["--src", src, "--dst", dst])
            self.assertIn("1 total, 0 newly copied", out)


if __name__ == "__main__":
    unittest.main()
