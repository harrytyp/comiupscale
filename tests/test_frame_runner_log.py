#!/usr/bin/env python3
"""Ausgabeform und Einmal-Semantik von frame_runner.Log festhalten."""
import sys
import tempfile
import time
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import frame_runner


class FrameRunnerLogTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "lauf.log"
        self.log = frame_runner.Log(self.path)
        self.addCleanup(self._close_log)

    def _close_log(self):
        try:
            self.log.close()
        except Exception:
            pass

    def _read(self):
        self.log.close()
        return self.path.read_text(encoding="utf-8")

    def test_write_no_stamp_exact_line(self):
        self.log.write("a", stamp=False)
        self.assertEqual(self._read(), "a\n")

    def test_write_no_stamp_rstrip_trailing_newlines(self):
        self.log.write("a\n\n", stamp=False)
        self.assertEqual(self._read(), "a\n")

    def test_write_stamp_prefix_and_suffix(self):
        self.log.write("b")
        zeile = self._read()
        self.assertTrue(zeile.startswith("+"))
        self.assertTrue(zeile.endswith("b\n"))
        self.assertIn("s b\n", zeile)

    def test_mark_first_image_has_frame_runner_name_and_time(self):
        self.log.mark("erstes_bild")
        zeile = self._read()
        self.assertIn("FRAME_RUNNER", zeile)
        self.assertIn("erstes_bild", zeile)
        self.assertRegex(zeile, r"FRAME_RUNNER erstes_bild\s+t=\d+\.\d+")

    def test_mark_same_name_keeps_first_timestamp(self):
        self.log.mark("erstes_bild")
        self.assertIn("erstes_bild", self.log.marks)
        erster = self.log.marks["erstes_bild"]
        time.sleep(0.002)
        self.log.mark("erstes_bild")
        self.assertEqual(self.log.marks["erstes_bild"], erster)

    def test_mark_empty_detail_writes_name_line(self):
        self.log.mark("erstes_bild", "")
        zeile = self._read()
        self.assertIn("erstes_bild", zeile)
        self.assertRegex(zeile, r"t=\d+\.\d+ \n")

    def test_mark_detail_is_written(self):
        self.log.mark("fenster", "display=:97")
        zeile = self._read()
        self.assertIn("FRAME_RUNNER", zeile)
        self.assertIn("fenster", zeile)
        self.assertTrue(zeile.endswith("display=:97\n"))

    def test_elapsed_nonnegative_and_grows(self):
        t1 = self.log.elapsed()
        self.assertGreaterEqual(t1, 0.0)
        time.sleep(0.002)
        t2 = self.log.elapsed()
        self.assertGreaterEqual(t2, 0.0)
        self.assertGreater(t2, t1)

    def test_close_closes_file_and_content_has_newlines(self):
        self.log.write("a", stamp=False)
        self.log.write("b", stamp=False)
        self.log.close()
        inhalt = self.path.read_text(encoding="utf-8")
        self.assertEqual(inhalt, "a\nb\n")
        self.assertTrue(inhalt.endswith("\n"))
        self.assertTrue(self.log._f.closed)


if __name__ == "__main__":
    unittest.main()
