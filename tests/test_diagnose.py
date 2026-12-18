#!/usr/bin/env python3
"""Tests for scripts/diagnose.py using synthetic log files."""

import contextlib
import io
import os
import runpy
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import diagnose  # noqa: E402

SCRIPT_PATH = os.path.join(SCRIPTS, "diagnose.py")


def frame_line(room=1, hd_room=1, bg=1, obj=(1, 1), cost=(1, 1), font=(1, 1), chars=10):
    return (
        f"HDDBG room={room} hdRoom={hd_room} bg={bg} "
        f"objMgr={obj[0]}/{obj[1]} costMgr={cost[0]}/{cost[1]} "
        f"fontMgr={font[0]}/{font[1]} fontChars={chars}\n"
    )


HEALTHY_LOG = frame_line(
    room=9, hd_room=9, bg=1, obj=(1, 1), cost=(1, 1), font=(1, 1), chars=10
)


class DiagnoseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def _write_log(self, text, name="sample.log"):
        path = os.path.join(self.tmp.name, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def _run(self, text):
        path = self._write_log(text)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = diagnose.diagnose(path)
        return output.getvalue(), path, result

    def test_full_hddbg_line_reports_one_frame_and_room(self):
        out, path, result = self._run(HEALTHY_LOG)

        self.assertIsNone(result)
        self.assertIn("HD ASSET DIAGNOSE: " + path, out)
        self.assertIn("Räume besucht:     {9}", out)
        self.assertIn("Frames analysiert: 1", out)

    def test_two_hddbg_lines_yield_two_frames(self):
        text = frame_line(room=9) + frame_line(room=9, bg=0)
        out, _, _ = self._run(text)

        self.assertIn("Frames analysiert: 2", out)
        self.assertIn("Räume besucht:     {9}", out)

    def test_last_frame_wins_and_rooms_are_unique(self):
        text = frame_line(room=2, bg=1, font=(1, 1), chars=10) + frame_line(
            room=3, bg=0, font=(1, 1), chars=10
        )
        out, _, _ = self._run(text)

        self.assertIn("Räume besucht:     {2, 3}", out)
        self.assertIn("Frames analysiert: 2", out)
        self.assertIn("Kein HD-Background", out)

    def test_bg_zero_reports_missing_background(self):
        out, _, _ = self._run(frame_line(room=1, bg=0))

        self.assertIn("PROBLEME:", out)
        self.assertIn("- Kein HD-Background", out)

    def test_bg_one_has_no_background_problem(self):
        out, _, _ = self._run(HEALTHY_LOG)

        self.assertNotIn("Kein HD-Background", out)
        self.assertNotIn("PROBLEME", out)
        self.assertIn("Alles OK", out)

    def test_zero_cost_mgr_and_zero_font_chars_reports_font_manager_inactive(self):
        text = (
            frame_line(room=1, bg=1, cost=(0, 0), font=(0, 0), chars=0)
            + "step2.6 costumes: loaded=0 skipped=0 "
            "(noCostume=0 noCel=0 noHdCostume=0 loadFail=0)\n"
        )
        out, _, _ = self._run(text)

        self.assertIn("PROBLEME:", out)
        self.assertIn("- HD Font Manager nicht aktiv!", out)
        self.assertNotIn("Actors ohne HD-Costume-Assets", out)
        self.assertNotIn("Ladevorgänge fehlgeschlagen", out)

    def test_no_hd_costume_count_is_reported(self):
        text = (
            frame_line(room=1, bg=1, cost=(1, 1), font=(1, 1), chars=10)
            + "step2.6 costumes: loaded=0 skipped=2 "
            "(noCostume=0 noCel=0 noHdCostume=2 loadFail=0)\n"
        )
        out, _, _ = self._run(text)

        self.assertIn("PROBLEME:", out)
        self.assertIn("- 2 Actors ohne HD-Costume-Assets", out)
        self.assertIn("Kein HD-File: 2 (HD-Datei fehlt)", out)

    def test_costume_load_fail_is_reported(self):
        text = (
            frame_line(room=1, bg=1, cost=(1, 1), font=(1, 1), chars=10)
            + "step2.6 costumes: loaded=0 skipped=1 "
            "(noCostume=0 noCel=0 noHdCostume=0 loadFail=1)\n"
        )
        out, _, _ = self._run(text)

        self.assertIn("PROBLEME:", out)
        self.assertIn("- 1 HD-Costume-Ladevorgänge fehlgeschlagen", out)

    def test_fg_pixels_percentage_is_printed(self):
        text = HEALTHY_LOG + "step2: fgPixels=500/1000 (50.0%)\n"
        out, _, _ = self._run(text)

        self.assertIn("fgPixel %:    50.0%", out)

    def test_object_counts_are_printed_in_section(self):
        text = HEALTHY_LOG + "step2.5 objects: loaded=3 skipped=2 culled=1\n"
        out, _, _ = self._run(text)

        section = out.split("── Step 2.5: HD Objects ──", 1)[1]
        section = section.split("── Step 2.6: HD Costumes ──", 1)[0]
        self.assertIn("Geladen:      3", section)
        self.assertIn("Skipped:      2 (kein HD-Asset)", section)
        self.assertIn("Culled:       1 (unsichtbar)", section)

    def test_font_chars_and_drawn_are_printed(self):
        text = HEALTHY_LOG + "step2.7 fonts: chars=5 drawn=4\n"
        out, _, _ = self._run(text)

        self.assertIn("Chars recorded: 10", out)
        self.assertIn("Chars drawn:  4", out)

    def test_costume_hits_deduplicated_by_actor_and_costume(self):
        text = (
            HEALTHY_LOG
            + "HDDBG costume HIT: actor=10 costume=123 cel=4 pos=(56,78) surf=32x48\n"
            + "HDDBG costume HIT: actor=10 costume=123 cel=5 pos=(57,79) surf=64x64\n"
            + "HDDBG costume HIT: actor=11 costume=7 cel=2 pos=(1,2) surf=16x16\n"
        )
        out, _, _ = self._run(text)

        self.assertEqual(out.count("Actor 10: costume 0123"), 1)
        self.assertEqual(out.count("Actor 11: costume 0007"), 1)
        self.assertEqual(out.count("→ cel"), 2)
        self.assertIn(
            "Actor 10: costume 0123 → cel   4 pos=(56, 78) surf=32x48", out
        )
        self.assertIn("Actor 11: costume 0007 → cel   2 pos=(1, 2) surf=16x16", out)
        self.assertNotIn("pos=(57, 79)", out)

    def test_costume_misses_deduplicated_by_actor_and_costume(self):
        text = (
            HEALTHY_LOG
            + "HDDBG costume MISS: actor=10 costume=99 cel=2\n"
            + "HDDBG costume MISS: actor=10 costume=99 cel=3\n"
            + "HDDBG costume MISS: actor=12 costume=5 cel=9\n"
        )
        out, _, _ = self._run(text)

        self.assertIn("FEHLENDE HD-ASSETS:", out)
        self.assertEqual(out.count("Actor 10: costume 0099"), 1)
        self.assertEqual(out.count("Actor 12: costume 0005"), 1)
        self.assertEqual(out.count("→ keine HD-Datei"), 2)

    def test_two_offscreen_warnings_reported(self):
        text = (
            HEALTHY_LOG
            + "warning: actor off-screen at 1\n"
            + "warning: actor off-screen at 2\n"
        )
        out, _, _ = self._run(text)

        self.assertIn("PROBLEME:", out)
        self.assertIn("- 2 Off-Screen-Warnungen", out)

    def test_offscreen_list_truncated_to_five(self):
        lines = "".join(
            f"warning: actor off-screen warn {i}\n" for i in range(7)
        )
        out, _, _ = self._run(HEALTHY_LOG + lines)

        offscreen_lines = [
            line for line in out.splitlines() if "off-screen" in line
        ]
        self.assertEqual(len(offscreen_lines), 5)
        self.assertIn("- 7 Off-Screen-Warnungen", out)
        self.assertNotIn("off-screen warn 5", out)
        self.assertNotIn("off-screen warn 6", out)

    def test_log_without_hddbg_reports_zero_frames(self):
        out, _, result = self._run("nur ein normaler Logeintrag\n")

        self.assertIsNone(result)
        self.assertIn("Frames analysiert: 0", out)
        self.assertIn("Räume besucht:     set()", out)
        self.assertIn("Keine HDDBG-Zeilen im Log gefunden!", out)
        self.assertNotIn("PROBLEME", out)

    def test_usage_exit_without_argument(self):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["diagnose.py"]):
            with contextlib.redirect_stdout(out):
                with self.assertRaises(SystemExit) as caught:
                    runpy.run_path(SCRIPT_PATH, run_name="__main__")

        self.assertEqual(caught.exception.code, 1)
        self.assertIn("Usage:", out.getvalue())


if __name__ == "__main__":
    unittest.main()
