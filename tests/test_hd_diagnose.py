#!/usr/bin/env python3
"""Tests for scripts/hd_diagnose.py using synthetic log lines."""

import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import hd_diagnose  # noqa: E402


MIXED_LOG = """\
HDDBG room=7 bg=1 objMgr=3/2 costMgr=4/2 fontMgr=1/1 fontChars=42
step2: fgPixels=123/200 (61.5%) cleanValid=1
step2.5 objects: loaded=5 skipped=2 culled=1
step2.6 costumes: loaded=4 skipped=3 (noCostume=1 noCel=1 noHdCostume=2 loadFail=1)
costume HIT: actor=10 costume=123 cel=4 pos=(56,78) surf=32x48
costume MISS: actor=10 costume=99 cel=2
step2.7 fonts: chars=77 drawn=55
HD issue: costume off-screen actor=5 pos=(-1,20)
"""

HEALTHY_LOG = """\
HDDBG room=1 bg=1 objMgr=1/1 costMgr=1/1 fontMgr=1/1 fontChars=10
step2: fgPixels=100/100 (100.0%) cleanValid=1
step2.5 objects: loaded=1 skipped=0 culled=0
step2.6 costumes: loaded=1 skipped=0 (noCostume=0 noCel=0 noHdCostume=0 loadFail=0)
step2.7 fonts: chars=10 drawn=10
"""


class HD_DiagnoseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def _write_log(self, text, name="sample.log"):
        path = os.path.join(self.tmp.name, name)
        with open(path, "w") as handle:
            handle.write(text)
        return path

    def _assert_defaults(self, result, filepath):
        self.assertEqual(result["file"], filepath)
        self.assertEqual(result["rooms"], set())
        self.assertEqual(result["frames"], 0)
        self.assertEqual(
            result["background"],
            {"loaded": False, "fg_pct": 0.0, "clean_valid": False},
        )
        self.assertEqual(
            result["objects"], {"loaded": 0, "skipped": 0, "culled": 0}
        )
        self.assertEqual(
            result["costumes"],
            {
                "loaded": 0,
                "skipped": 0,
                "noCostume": 0,
                "noCel": 0,
                "noHdCostume": 0,
                "loadFail": 0,
            },
        )
        self.assertEqual(result["costume_hits"], [])
        self.assertEqual(result["costume_misses"], [])
        self.assertEqual(
            result["fonts"],
            {"chars_recorded": 0, "chars_drawn": 0, "fontMgr_enabled": False},
        )
        self.assertEqual(result["issues"], [])

    def test_parse_log_reads_all_nine_patterns(self):
        path = self._write_log(MIXED_LOG)
        result = hd_diagnose.parse_log(path)

        self.assertEqual(result["file"], path)
        self.assertEqual(result["rooms"], {7})
        self.assertEqual(result["frames"], 1)
        self.assertEqual(
            result["background"],
            {"loaded": True, "fg_pct": 61.5, "clean_valid": True},
        )
        self.assertEqual(
            result["objects"], {"loaded": 5, "skipped": 2, "culled": 1}
        )
        self.assertEqual(
            result["costumes"],
            {
                "loaded": 4,
                "skipped": 3,
                "noCostume": 1,
                "noCel": 1,
                "noHdCostume": 2,
                "loadFail": 1,
            },
        )
        self.assertEqual(
            result["costume_hits"],
            [
                {
                    "actor": 10,
                    "costume": 123,
                    "cel": 4,
                    "pos": (56, 78),
                    "surf": (32, 48),
                }
            ],
        )
        self.assertEqual(
            result["costume_misses"],
            [{"actor": 10, "costume": 99, "cel": 2}],
        )
        self.assertEqual(
            result["fonts"],
            {"chars_recorded": 42, "chars_drawn": 77, "fontMgr_enabled": True},
        )
        self.assertEqual(
            result["issues"],
            ["HD issue: costume off-screen actor=5 pos=(-1,20)"],
        )

    def test_hddbg_lines_with_same_room_count_frames_and_unique_room(self):
        path = self._write_log(
            "HDDBG room=5 bg=1 objMgr=1/1 costMgr=1/1 fontMgr=1/1 fontChars=11\n"
            "HDDBG room=5 bg=0 objMgr=2/2 costMgr=2/2 fontMgr=0/1 fontChars=12\n"
        )
        result = hd_diagnose.parse_log(path)

        self.assertEqual(result["frames"], 2)
        self.assertEqual(result["rooms"], {5})
        self.assertEqual(result["background"]["loaded"], False)
        self.assertEqual(result["fonts"]["chars_recorded"], 12)
        self.assertEqual(result["fonts"]["fontMgr_enabled"], False)

    def test_missing_patterns_keep_defaults(self):
        path = self._write_log("some unrelated log line\n")
        result = hd_diagnose.parse_log(path)
        self._assert_defaults(result, path)

    def test_empty_file_gives_defaults_and_zero_frames(self):
        path = self._write_log("")
        result = hd_diagnose.parse_log(path)
        self._assert_defaults(result, path)
        self.assertEqual(result["frames"], 0)

    def test_diagnose_healthy_stand_contains_alles_ok(self):
        path = self._write_log(HEALTHY_LOG)
        output = hd_diagnose.diagnose(hd_diagnose.parse_log(path))

        self.assertIn("Alles OK", output)
        self.assertNotIn("PROBLEME", output)

    def test_diagnose_reports_no_hd_costume_count(self):
        path = self._write_log(
            "HDDBG room=1 bg=1 objMgr=1/1 costMgr=1/1 fontMgr=1/1 fontChars=10\n"
            "step2.6 costumes: loaded=0 skipped=2 "
            "(noCostume=0 noCel=0 noHdCostume=2 loadFail=0)\n"
        )
        output = hd_diagnose.diagnose(hd_diagnose.parse_log(path))

        self.assertIn("2 Actors", output)
        self.assertIn("PROBLEME", output)

    def test_diagnose_reports_load_fail_count(self):
        path = self._write_log(
            "HDDBG room=1 bg=1 objMgr=1/1 costMgr=1/1 fontMgr=1/1 fontChars=10\n"
            "step2.6 costumes: loaded=0 skipped=1 "
            "(noCostume=0 noCel=0 noHdCostume=0 loadFail=1)\n"
        )
        output = hd_diagnose.diagnose(hd_diagnose.parse_log(path))

        self.assertIn("1 HD-Costume-Loads", output)
        self.assertIn("PROBLEME", output)

    def test_diagnose_reports_issue_count(self):
        path = self._write_log(
            "HDDBG room=1 bg=1 objMgr=1/1 costMgr=1/1 fontMgr=1/1 fontChars=10\n"
            "costume off-screen actor=1\n"
            "costume off-screen actor=2\n"
        )
        output = hd_diagnose.diagnose(hd_diagnose.parse_log(path))

        self.assertIn("2 Rendering-Issues", output)
        self.assertIn("ISSUES", output)

    def test_diagnose_output_contains_filename(self):
        path = self._write_log(HEALTHY_LOG, name="mein_hd_log.log")
        output = hd_diagnose.diagnose(hd_diagnose.parse_log(path))

        self.assertIn(path, output)
        self.assertIn("HD TEXTURE DIAGNOSE: " + path, output)

    def test_diagnose_reports_missing_background(self):
        path = self._write_log(
            "HDDBG room=1 bg=0 objMgr=1/1 costMgr=1/1 fontMgr=1/1 fontChars=10\n"
        )
        output = hd_diagnose.diagnose(hd_diagnose.parse_log(path))

        self.assertIn("Kein HD-Background", output)
        self.assertIn("SD (skaliert)", output)

    def test_diagnose_reports_zero_font_chars(self):
        path = self._write_log(
            "HDDBG room=1 bg=1 objMgr=1/1 costMgr=1/1 fontMgr=1/1 fontChars=0\n"
        )
        output = hd_diagnose.diagnose(hd_diagnose.parse_log(path))

        self.assertIn("Keine HD-Font-Chars", output)

    def test_diagnose_lists_unique_hits_and_misses(self):
        path = self._write_log(
            "HDDBG room=1 bg=1 objMgr=1/1 costMgr=1/1 fontMgr=1/1 fontChars=10\n"
            "costume HIT: actor=10 costume=123 cel=4 pos=(56,78) surf=32x48\n"
            "costume HIT: actor=10 costume=123 cel=5 pos=(57,79) surf=32x48\n"
            "costume MISS: actor=10 costume=99 cel=2\n"
            "costume MISS: actor=10 costume=99 cel=3\n"
        )
        output = hd_diagnose.diagnose(hd_diagnose.parse_log(path))

        self.assertEqual(output.count("Actor 10: costume 0123"), 1)
        self.assertEqual(output.count("Actor 10: costume 0099"), 1)
        self.assertIn("pos=(56, 78)", output)
        self.assertIn("surf=32x48", output)


if __name__ == "__main__":
    unittest.main()
