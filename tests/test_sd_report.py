#!/usr/bin/env python3
import contextlib
import csv
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

HARNESS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "harness")
if HARNESS_DIR not in sys.path:
    sys.path.insert(0, HARNESS_DIR)

import sd_report


FORK_FIELDS = ["raum", "versatz_x", "versatz_y"]
SD_FIELDS = ["name", "fehlt%", "verrutscht%", "abweichend%"]
OUT_HEADER = "raum;schwere;versatz_x;versatz_y;fehlt%;verrutscht%;abweichend%"


def write_csv(path, fieldnames, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=";")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def write_fork(folder, rows):
    write_csv(os.path.join(folder, "ab", "befunde.csv"), FORK_FIELDS, rows)


def write_sd(folder, rows):
    write_csv(os.path.join(folder, "sd", "sd_befunde.csv"), SD_FIELDS, rows)


def run_main(folder):
    buf = io.StringIO()
    with mock.patch.object(sys, "argv", ["sd_report.py", folder]), contextlib.redirect_stdout(buf):
        rc = sd_report.main()
    return rc, buf.getvalue().splitlines()


def out_lines(folder):
    with open(os.path.join(folder, "gesamtiliste.csv"), encoding="utf-8") as f:
        return f.read().splitlines()


class LoadTests(unittest.TestCase):
    def test_load_missing_file_returns_empty_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(sd_report.load(os.path.join(tmp, "fehlt.csv")), [])

    def test_load_reads_semicolon_csv_with_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "befunde.csv")
            write_csv(
                path,
                ["raum", "name"],
                [
                    {"raum": "Küche", "name": "Größe"},
                    {"raum": "Wohnzimmer", "name": "Übung"},
                ],
            )
            rows = sd_report.load(path)
            self.assertEqual(len(rows), 2)
            self.assertIsInstance(rows[0], dict)
            self.assertEqual(rows[0]["raum"], "Küche")
            self.assertEqual(rows[0]["name"], "Größe")
            self.assertEqual(rows[1]["raum"], "Wohnzimmer")
            self.assertEqual(rows[1]["name"], "Übung")


class NumTests(unittest.TestCase):
    def test_num_parses_decimal_point_and_trims(self):
        self.assertEqual(sd_report.num("2.75"), 2.75)
        self.assertEqual(sd_report.num(" 3 "), 3.0)

    def test_num_strips_parentheses_and_comma_uses_first_part(self):
        self.assertEqual(sd_report.num("(2.5)"), 2.5)
        self.assertEqual(sd_report.num("(1,5)"), 1.0)
        self.assertEqual(sd_report.num("2,75"), 2.0)

    def test_num_invalid_values_return_zero_default(self):
        self.assertEqual(sd_report.num(None), 0.0)
        self.assertEqual(sd_report.num("abc"), 0.0)
        self.assertEqual(sd_report.num(""), 0.0)

    def test_num_invalid_values_return_custom_default(self):
        self.assertEqual(sd_report.num(None, 7.0), 7.0)
        self.assertEqual(sd_report.num("abc", 7.0), 7.0)
        self.assertEqual(sd_report.num("", 7.0), 7.0)


class MainTests(unittest.TestCase):
    def test_main_missing_inputs_creates_empty_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, lines = run_main(tmp)
            self.assertEqual(rc, 0)
            self.assertEqual(out_lines(tmp), [OUT_HEADER])
            self.assertEqual(lines[0], f"0 Raeume -> {os.path.join(tmp, 'gesamtiliste.csv')}")
            self.assertEqual(lines[1], "raum schwere versatz      fehlt% verr% abw%")
            self.assertEqual(len(lines), 2)

    def test_main_points_formula_for_single_room(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_fork(tmp, [{"raum": "5", "versatz_x": "3", "versatz_y": "-2"}])
            write_sd(
                tmp,
                [
                    {
                        "name": "5_a.png",
                        "fehlt%": "4",
                        "verrutscht%": "2",
                        "abweichend%": "1",
                    }
                ],
            )
            rc, lines = run_main(tmp)
            self.assertEqual(rc, 0)
            self.assertEqual(out_lines(tmp)[1], "5;43.4;3;-2;4.0;2.0;1.0")
            self.assertIn("5", lines[-1])
            self.assertIn("43.4", lines[-1])

    def test_main_sd_severity_keeps_highest_score_per_room(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_sd(
                tmp,
                [
                    {"name": "9_a.png", "fehlt%": "1", "verrutscht%": "0", "abweichend%": "0"},
                    {"name": "9_b.png", "fehlt%": "2", "verrutscht%": "0", "abweichend%": "0"},
                    {"name": "9_c.png", "fehlt%": "0", "verrutscht%": "0", "abweichend%": "0"},
                ],
            )
            rc, _ = run_main(tmp)
            self.assertEqual(rc, 0)
            self.assertEqual(out_lines(tmp)[1], "9;5.0;0;0;2.0;0.0;0.0")

    def test_main_sd_only_room_has_zero_versatz(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_sd(
                tmp,
                [{"name": "3_a.png", "fehlt%": "1", "verrutscht%": "2", "abweichend%": "3"}],
            )
            rc, _ = run_main(tmp)
            self.assertEqual(rc, 0)
            self.assertEqual(out_lines(tmp)[1], "3;7.9;0;0;1.0;2.0;3.0")

    def test_main_fork_only_room_has_zero_percentages(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_fork(tmp, [{"raum": "4", "versatz_x": "2.0", "versatz_y": ""}])
            rc, _ = run_main(tmp)
            self.assertEqual(rc, 0)
            self.assertEqual(out_lines(tmp)[1], "4;20.0;2;0;0.0;0.0;0.0")

    def test_main_sorts_numeric_rooms_numerically_on_tie(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_fork(
                tmp,
                [
                    {"raum": "10", "versatz_x": "1", "versatz_y": "0"},
                    {"raum": "2", "versatz_x": "1", "versatz_y": "0"},
                ],
            )
            rc, _ = run_main(tmp)
            self.assertEqual(rc, 0)
            rooms = [line.split(";")[0] for line in out_lines(tmp)[1:]]
            self.assertEqual(rooms, ["2", "10"])

    def test_main_non_numeric_room_sorts_as_zero_first_on_tie(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_fork(
                tmp,
                [
                    {"raum": "2", "versatz_x": "1", "versatz_y": "0"},
                    {"raum": "x", "versatz_x": "1", "versatz_y": "0"},
                ],
            )
            rc, _ = run_main(tmp)
            self.assertEqual(rc, 0)
            rooms = [line.split(";")[0] for line in out_lines(tmp)[1:]]
            self.assertEqual(rooms, ["x", "2"])

    def test_main_sorts_rows_by_severity_descending(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_fork(
                tmp,
                [
                    {"raum": "1", "versatz_x": "1", "versatz_y": "0"},
                    {"raum": "2", "versatz_x": "5", "versatz_y": "0"},
                    {"raum": "3", "versatz_x": "3", "versatz_y": "0"},
                ],
            )
            rc, _ = run_main(tmp)
            self.assertEqual(rc, 0)
            rows = out_lines(tmp)[1:]
            self.assertEqual([row.split(";")[0] for row in rows], ["2", "3", "1"])
            self.assertEqual([float(row.split(";")[1]) for row in rows], [50.0, 30.0, 10.0])

    def test_main_prints_only_first_25_rows_but_writes_all(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_fork(
                tmp,
                [
                    {"raum": str(room), "versatz_x": str(room), "versatz_y": "0"}
                    for room in range(1, 31)
                ],
            )
            rc, lines = run_main(tmp)
            self.assertEqual(rc, 0)
            self.assertEqual(lines[0], f"30 Raeume -> {os.path.join(tmp, 'gesamtiliste.csv')}")
            self.assertEqual(len(out_lines(tmp)), 31)
            file_rooms = [line.split(";")[0] for line in out_lines(tmp)[1:]]
            self.assertEqual(len(file_rooms), 30)
            printed_rooms = [line.split()[0] for line in lines[2:]]
            self.assertEqual(len(printed_rooms), 25)
            self.assertEqual(printed_rooms, [str(room) for room in range(30, 5, -1)])
            for missing in ("1", "2", "3", "4", "5"):
                self.assertNotIn(missing, printed_rooms)
                self.assertIn(missing, file_rooms)


if __name__ == "__main__":
    unittest.main()
