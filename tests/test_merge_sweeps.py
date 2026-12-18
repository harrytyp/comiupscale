#!/usr/bin/env python3
"""Selbsttest fuer harness/merge_sweeps.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_merge_sweeps.py
Alle Testdateien liegen unter tempfile.TemporaryDirectory().
"""
import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MERGE_PFAD = os.path.join(ROOT, "harness", "merge_sweeps.py")

_spec = importlib.util.spec_from_file_location("merge_sweeps", MERGE_PFAD)
merge_sweeps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(merge_sweeps)


def write_csv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(";".join(header) + "\r\n")
        for row in rows:
            f.write(";".join(row) + "\r\n")


def run_main(args):
    out = io.StringIO()
    with mock.patch.object(sys, "argv", ["merge_sweeps.py"] + list(args)):
        with contextlib.redirect_stdout(out):
            ergebnis = merge_sweeps.main()
    return ergebnis, out.getvalue()


def read_lines(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read().splitlines()


class MergeSweepsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def quelle(self, name, unterordner="lauf1"):
        d = os.path.join(self.tmp, unterordner)
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, name)

    def test_later_source_wins(self):
        q1 = self.quelle("a.csv", "lauf1")
        q2 = self.quelle("b.csv", "lauf2")
        ziel = os.path.join(self.tmp, "ziel.csv")
        write_csv(q1, ["raum", "abweichung", "ueber40_prozent"], [["25", "a", "1"]])
        write_csv(q2, ["raum", "abweichung", "ueber40_prozent"], [["25", "b", "2"]])
        _, ausgabe = run_main([ziel, q1, q2])
        zeilen = read_lines(ziel)
        treffer = [z for z in zeilen[1:] if z.startswith("25;")]
        self.assertEqual(treffer, ["25;b;2"])
        self.assertEqual(len(treffer), 1)
        self.assertIn("zusammengefuehrt: 1 Raeume -> %s" % ziel, ausgabe)

    def test_missing_source_reported(self):
        q1 = self.quelle("a.csv", "lauf1")
        fehlt = os.path.join(self.tmp, "gibtsnicht.csv")
        ziel = os.path.join(self.tmp, "ziel.csv")
        write_csv(q1, ["raum", "abweichung", "ueber40_prozent"], [["5", "a", "1"]])
        _, ausgabe = run_main([ziel, q1, fehlt])
        self.assertIn("fehlt: %s" % fehlt, ausgabe)
        zeilen = read_lines(ziel)
        self.assertEqual(zeilen[1:], ["5;a;1"])
        self.assertFalse(any(z.startswith("fehlt") for z in zeilen))

    def test_missing_source_missing_room_absent(self):
        q1 = self.quelle("a.csv", "lauf1")
        ziel = os.path.join(self.tmp, "ziel.csv")
        write_csv(q1, ["raum", "abweichung", "ueber40_prozent"],
                  [["1", "a", "1"], ["2", "c", "3"]])
        fehlt = os.path.join(self.tmp, "weg.csv")
        run_main([ziel, fehlt, q1])
        zeilen = read_lines(ziel)
        self.assertEqual(zeilen[1:], ["1;a;1", "2;c;3"])

    def test_blank_and_whitespace_room_skipped(self):
        q1 = self.quelle("a.csv")
        ziel = os.path.join(self.tmp, "ziel.csv")
        write_csv(q1, ["raum", "abweichung", "ueber40_prozent"],
                  [["", "x", "1"], ["   ", "y", "2"], ["7", "z", "3"]])
        _, ausgabe = run_main([ziel, q1])
        zeilen = read_lines(ziel)
        self.assertEqual(zeilen[1:], ["7;z;3"])
        self.assertEqual(len(zeilen), 2)
        self.assertIn("zusammengefuehrt: 1 Raeume -> %s" % ziel, ausgabe)

    def test_header_and_semicolon_delimiter(self):
        q1 = self.quelle("a.csv")
        ziel = os.path.join(self.tmp, "ziel.csv")
        write_csv(q1, ["raum", "abweichung", "ueber40_prozent"], [["9", "1", "2"]])
        run_main([ziel, q1])
        zeilen = read_lines(ziel)
        self.assertEqual(zeilen[0], "raum;abweichung;ueber40_prozent")
        self.assertEqual(zeilen[0].count(";"), 2)
        for umlaut in ("ä", "ö", "ü", "Ä", "Ö", "Ü", "ß"):
            self.assertNotIn(umlaut, zeilen[0])

    def test_values_passed_through_verbatim(self):
        q1 = self.quelle("a.csv")
        ziel = os.path.join(self.tmp, "ziel.csv")
        write_csv(q1, ["raum", "abweichung", "ueber40_prozent"],
                  [["7", "", ""], ["8", "-12.5", "1,5"]])
        run_main([ziel, q1])
        zeilen = read_lines(ziel)
        self.assertIn("7;;", zeilen)
        self.assertIn("8;-12.5;1,5", zeilen)

    def test_sorting_numeric_and_non_numeric(self):
        q1 = self.quelle("a.csv")
        ziel = os.path.join(self.tmp, "ziel.csv")
        write_csv(q1, ["raum", "abweichung", "ueber40_prozent"],
                  [["25", "a", ""], ["9", "b", ""], ["100", "c", ""], ["x", "d", ""]])
        run_main([ziel, q1])
        raeume = [z.split(";")[0] for z in read_lines(ziel)[1:]]
        self.assertEqual(raeume, ["x", "9", "25", "100"])

    def test_sorting_trims_room_whitespace(self):
        q1 = self.quelle("a.csv")
        ziel = os.path.join(self.tmp, "ziel.csv")
        write_csv(q1, ["raum", "abweichung", "ueber40_prozent"],
                  [[" 9 ", "a", ""], ["3", "b", ""], [" 10", "c", ""]])
        run_main([ziel, q1])
        raeume = [z.split(";")[0] for z in read_lines(ziel)[1:]]
        self.assertEqual(raeume, ["3", "9", "10"])

    def test_progress_line_format_and_cumulative_count(self):
        q1 = self.quelle("eins.csv", "ordnerA")
        q2 = self.quelle("zwei.csv", "ordnerB")
        ziel = os.path.join(self.tmp, "ziel.csv")
        write_csv(q1, ["raum", "abweichung", "ueber40_prozent"],
                  [["1", "a", ""], ["2", "b", ""]])
        write_csv(q2, ["raum", "abweichung", "ueber40_prozent"],
                  [["2", "c", ""], ["3", "d", ""]])
        _, ausgabe = run_main([ziel, q1, q2])
        zeilen = ausgabe.splitlines()
        self.assertEqual(zeilen[0], "%-52s %3d Raeume" % ("ordnerA", 2))
        self.assertEqual(zeilen[1], "%-52s %3d Raeume" % ("ordnerB", 3))
        self.assertEqual(zeilen[2], "zusammengefuehrt: 3 Raeume -> %s" % ziel)

    def test_final_line_format(self):
        q1 = self.quelle("a.csv")
        ziel = os.path.join(self.tmp, "ziel.csv")
        write_csv(q1, ["raum", "abweichung", "ueber40_prozent"],
                  [["1", "", ""], ["2", "", ""], ["3", "", ""]])
        _, ausgabe = run_main([ziel, q1])
        self.assertIn("zusammengefuehrt: 3 Raeume -> %s" % ziel, ausgabe)

    def test_no_sources_writes_header_only(self):
        ziel = os.path.join(self.tmp, "ziel.csv")
        _, ausgabe = run_main([ziel])
        self.assertTrue(os.path.exists(ziel))
        zeilen = read_lines(ziel)
        self.assertEqual(len(zeilen), 1)
        self.assertEqual(zeilen[0], "raum;abweichung;ueber40_prozent")
        self.assertIn("zusammengefuehrt: 0 Raeume", ausgabe)
        self.assertIn("-> %s" % ziel, ausgabe)

    def test_target_is_overwritten_not_appended(self):
        q1 = self.quelle("a.csv")
        ziel = os.path.join(self.tmp, "ziel.csv")
        with open(ziel, "w", encoding="utf-8") as f:
            f.write("raum;abweichung;ueber40_prozent\r\nalt;x;y\r\n")
        write_csv(q1, ["raum", "abweichung", "ueber40_prozent"], [["4", "a", "b"]])
        run_main([ziel, q1])
        zeilen = read_lines(ziel)
        self.assertEqual(len(zeilen), 2)
        self.assertEqual(zeilen[1], "4;a;b")
        self.assertFalse(any(z.startswith("alt;") for z in zeilen))

    def test_main_returns_none_without_system_exit(self):
        q1 = self.quelle("a.csv")
        ziel = os.path.join(self.tmp, "ziel.csv")
        write_csv(q1, ["raum", "abweichung", "ueber40_prozent"], [["1", "a", "b"]])
        ergebnis, _ = run_main([ziel, q1])
        self.assertIsNone(ergebnis)

    def test_main_returns_none_without_sources(self):
        ziel = os.path.join(self.tmp, "ziel.csv")
        ergebnis, _ = run_main([ziel])
        self.assertIsNone(ergebnis)

    def test_duplicate_room_within_source_last_row_wins(self):
        q1 = self.quelle("a.csv")
        ziel = os.path.join(self.tmp, "ziel.csv")
        write_csv(q1, ["raum", "abweichung", "ueber40_prozent"],
                  [["5", "erst", "1"], ["5", "spaeter", "2"]])
        run_main([ziel, q1])
        zeilen = read_lines(ziel)
        self.assertEqual(zeilen[1:], ["5;spaeter;2"])

    def test_progress_counts_unique_rooms_after_overwrite(self):
        q1 = self.quelle("a.csv", "dir1")
        q2 = self.quelle("b.csv", "dir2")
        ziel = os.path.join(self.tmp, "ziel.csv")
        write_csv(q1, ["raum", "abweichung", "ueber40_prozent"],
                  [["1", "a", ""], ["2", "b", ""]])
        write_csv(q2, ["raum", "abweichung", "ueber40_prozent"],
                  [["1", "c", ""], ["2", "d", ""]])
        _, ausgabe = run_main([ziel, q1, q2])
        zeilen = ausgabe.splitlines()
        self.assertEqual(zeilen[0], "%-52s %3d Raeume" % ("dir1", 2))
        self.assertEqual(zeilen[1], "%-52s %3d Raeume" % ("dir2", 2))


if __name__ == "__main__":
    unittest.main(verbosity=2)
