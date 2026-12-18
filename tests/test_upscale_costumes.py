#!/usr/bin/env python3
"""Selbsttest fuer scripts/upscale_costumes.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_upscale_costumes.py
Es wird kein echtes RealESRGAN-Binary aufgerufen; alle Temp-Dateien liegen
unter tempfile.TemporaryDirectory().
"""
import contextlib
import io
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import upscale_costumes as uc  # noqa: E402


class UpscaleCostumesTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name
        self.src = os.path.join(self.root, "src")
        self.dst = os.path.join(self.root, "dst")
        os.makedirs(self.src)
        self.esrgan = os.path.join(self.root, "realesrgan.exe")
        self.models = os.path.join(self.root, "models")
        self.model_name = "realesrgan-x4plus-anime"

    def tearDown(self):
        self._tmp.cleanup()

    def make_file(self, directory, name, data=b"png"):
        path = os.path.join(directory, name)
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    def run_main(self, *extra, returncode=0, stderr="", stdout="",
                 side_effect=None):
        argv = [
            "upscale_costumes.py",
            "--src", self.src,
            "--dst", self.dst,
            "--esrgan", self.esrgan,
            "--models", self.models,
            "--no-progress",
            *extra,
        ]
        out = io.StringIO()
        err = io.StringIO()
        with mock.patch.object(uc.subprocess, "run") as run, \
                mock.patch.object(sys, "argv", argv), \
                contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            if side_effect is not None:
                run.side_effect = side_effect
            else:
                run.return_value = mock.Mock(
                    returncode=returncode, stdout=stdout, stderr=stderr)
            uc.main()
        return run, out.getvalue(), err.getvalue()

    def commands(self, run):
        return [call.args[0] for call in run.call_args_list]

    def done_line(self, out):
        for line in out.splitlines():
            if "Done!" in line:
                return line
        self.fail(f"keine Done!-Zeile in Ausgabe: {out!r}")

    def assert_done_counts(self, out, upscaled, skipped, errors):
        line = self.done_line(out)
        pattern = (
            rf"{upscaled} upscaled\s+\|\s+{skipped} skipped\s+\|\s+"
            rf"{errors} errors"
        )
        self.assertRegex(line, pattern)

    def test_empty_src_dir_reports_nothing_to_do_and_creates_dst(self):
        run, out, _ = self.run_main()
        self.assertIn("Nothing to do.", out)
        run.assert_not_called()
        self.assertTrue(os.path.isdir(self.dst))

    def test_only_png_files_are_processed(self):
        self.make_file(self.src, "a.png")
        self.make_file(self.src, "b.txt")
        os.makedirs(os.path.join(self.src, "sub.png"))

        run, _, _ = self.run_main()

        self.assertEqual(run.call_count, 1)
        command = self.commands(run)[0]
        self.assertEqual(command[2], os.path.join(self.src, "a.png"))

    def test_entries_are_sorted(self):
        self.make_file(self.src, "c.png")
        self.make_file(self.src, "b.png")
        self.make_file(self.src, "a.png")

        run, _, _ = self.run_main()

        sources = [cmd[2] for cmd in self.commands(run)]
        self.assertEqual(sources, [
            os.path.join(self.src, "a.png"),
            os.path.join(self.src, "b.png"),
            os.path.join(self.src, "c.png"),
        ])

    def test_existing_destination_is_skipped_by_default(self):
        self.make_file(self.src, "a.png")
        os.makedirs(self.dst)
        self.make_file(self.dst, "a.png")

        run, out, _ = self.run_main()

        run.assert_not_called()
        self.assert_done_counts(out, 0, 1, 0)

    def test_mixed_existing_and_missing_only_upscales_missing(self):
        self.make_file(self.src, "a.png")
        self.make_file(self.src, "b.png")
        os.makedirs(self.dst)
        self.make_file(self.dst, "a.png")

        run, out, _ = self.run_main()

        self.assertEqual(run.call_count, 1)
        self.assertEqual(self.commands(run)[0][2],
                         os.path.join(self.src, "b.png"))
        self.assert_done_counts(out, 1, 1, 0)

    def test_limit_one_upscales_single_file(self):
        self.make_file(self.src, "a.png")
        self.make_file(self.src, "b.png")

        run, out, _ = self.run_main("--limit", "1")

        self.assertEqual(run.call_count, 1)
        self.assertEqual(self.commands(run)[0][2],
                         os.path.join(self.src, "a.png"))
        self.assert_done_counts(out, 1, 0, 0)

    def test_limit_zero_upscales_all_files(self):
        self.make_file(self.src, "a.png")
        self.make_file(self.src, "b.png")

        run, out, _ = self.run_main("--limit", "0")

        self.assertEqual(run.call_count, 2)
        self.assert_done_counts(out, 2, 0, 0)

    def test_limit_counts_upscaled_not_skipped(self):
        self.make_file(self.src, "a.png")
        self.make_file(self.src, "b.png")
        self.make_file(self.src, "c.png")
        os.makedirs(self.dst)
        self.make_file(self.dst, "a.png")

        run, out, _ = self.run_main("--limit", "1")

        self.assertEqual(run.call_count, 1)
        self.assertEqual(self.commands(run)[0][2],
                         os.path.join(self.src, "b.png"))
        self.assert_done_counts(out, 1, 1, 0)

    def test_subprocess_command_argument_order(self):
        self.make_file(self.src, "a.png")

        run, _, _ = self.run_main()

        command = self.commands(run)[0]
        self.assertEqual(command, [
            self.esrgan,
            "-i", os.path.join(self.src, "a.png"),
            "-o", os.path.join(self.dst, "a.png"),
            "-m", self.models,
            "-n", self.model_name,
            "-g", "auto",
        ])

    def test_custom_gpu_and_model_are_forwarded(self):
        self.make_file(self.src, "a.png")

        run, _, _ = self.run_main(
            "--gpu", "1", "--model-name", "custom-anime")

        command = self.commands(run)[0]
        self.assertEqual(command[5:], [
            "-m", self.models,
            "-n", "custom-anime",
            "-g", "1",
        ])

    def test_subprocess_timeout_and_capture_options(self):
        self.make_file(self.src, "a.png")

        run, _, _ = self.run_main()

        kwargs = run.call_args.kwargs
        self.assertEqual(kwargs, {
            "capture_output": True,
            "text": True,
            "timeout": 300,
        })

    def test_nonzero_returncode_is_counted_without_crash(self):
        self.make_file(self.src, "a.png")

        run, out, _ = self.run_main(returncode=1, stderr="boom")

        self.assertEqual(run.call_count, 1)
        self.assert_done_counts(out, 1, 0, 1)
        self.assertIn("ERROR on a.png: boom", out)

    def test_only_first_ten_errors_are_reported(self):
        for index in range(12):
            self.make_file(self.src, f"img{index:02d}.png")
        side_effect = [
            mock.Mock(returncode=1, stdout="", stderr=f"err{index}")
            for index in range(12)
        ]

        run, out, _ = self.run_main(side_effect=side_effect)

        self.assertEqual(run.call_count, 12)
        self.assertEqual(out.count("ERROR on"), 10)
        self.assert_done_counts(out, 12, 0, 12)

    def test_error_stderr_is_truncated_to_200_chars(self):
        self.make_file(self.src, "a.png")

        _, out, _ = self.run_main(returncode=1, stderr="x" * 500)

        self.assertIn("ERROR on a.png: " + "x" * 200, out)
        self.assertNotIn("x" * 201, out)

    def test_no_progress_suppresses_progress_bar(self):
        self.make_file(self.src, "a.png")

        _, _, err = self.run_main()

        self.assertNotIn("Upscaling costumes", err)
        self.assertNotIn("100%", err)
        self.assertIsNone(re.search(r"\d+/\d+", err))


if __name__ == "__main__":
    unittest.main()
