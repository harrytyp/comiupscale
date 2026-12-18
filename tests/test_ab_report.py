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

import ab_report


BEFUND_FIELDS = [
    "raum",
    "befund",
    "schwere",
    "versatz_x",
    "versatz_y",
    "verdeckt",
    "ohne_hd",
    "flaeche1",
    "flaeche2",
    "flaeche3",
]
SCROLL_FIELDS = ["raum", "drift_x", "drift_y", "versatz_max"]


def write_csv(path, fieldnames, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=";")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def run_main(folder, minimum=None):
    argv = ["ab_report.py", folder]
    if minimum is not None:
        argv.append(str(minimum))
    buf = io.StringIO()
    with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(buf):
        rc = ab_report.main()
    return rc, buf.getvalue().splitlines()


class AbReportLoadTests(unittest.TestCase):
    def test_load_missing_path_returns_empty_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "gibt-es-nicht.csv")
            self.assertEqual(ab_report.load(missing), [])

    def test_load_reads_semicolon_csv_as_dicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "befunde.csv")
            write_csv(
                path,
                BEFUND_FIELDS,
                [
                    {
                        "raum": "R1",
                        "befund": "ausrichtung",
                        "schwere": "3.0",
                        "versatz_x": "2",
                        "versatz_y": "1",
                        "verdeckt": "-",
                        "ohne_hd": "-",
                        "flaeche1": "-",
                        "flaeche2": "-",
                        "flaeche3": "-",
                    }
                ],
            )
            rows = ab_report.load(path)
            self.assertEqual(len(rows), 1)
            self.assertIsInstance(rows[0], dict)
            self.assertEqual(rows[0]["raum"], "R1")
            self.assertEqual(rows[0]["schwere"], "3.0")
            self.assertEqual(rows[0]["versatz_x"], "2")


class AbReportMainTests(unittest.TestCase):
    def _folder_with_rows(self, tmp, rows, scroll_rows=None):
        folder = os.path.join(tmp, "ab")
        os.makedirs(folder)
        write_csv(os.path.join(folder, "befunde.csv"), BEFUND_FIELDS, rows)
        if scroll_rows is not None:
            write_csv(os.path.join(folder, "scroll.csv"), SCROLL_FIELDS, scroll_rows)
        return folder

    def _row(self, **overrides):
        row = {
            "raum": "R1",
            "befund": "ausrichtung",
            "schwere": "3.0",
            "versatz_x": "0",
            "versatz_y": "0",
            "verdeckt": "-",
            "ohne_hd": "-",
            "flaeche1": "-",
            "flaeche2": "-",
            "flaeche3": "-",
        }
        row.update(overrides)
        return row

    def test_main_reports_alignment_offsets(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self._folder_with_rows(
                tmp,
                [
                    self._row(
                        raum="R7",
                        befund="ausrichtung",
                        schwere="3.0",
                        versatz_x="2",
                        versatz_y="1",
                    )
                ],
            )
            rc, lines = run_main(folder)
            self.assertEqual(rc, 0)
            self.assertIn("Raum R7", lines[1])
            self.assertIn("Ausrichtung 2,1 px gegen das Original", lines[1])

    def test_main_reports_covered_area_percentage(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self._folder_with_rows(
                tmp,
                [self._row(raum="R2", befund="verdeckt", schwere="2.0", verdeckt="37")],
            )
            rc, lines = run_main(folder)
            self.assertEqual(rc, 0)
            self.assertIn(
                "37% der Flaeche ist im HD-Bild leer, das Original hat dort Struktur",
                lines[1],
            )

    def test_main_reports_missing_hd_asset_percentage(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self._folder_with_rows(
                tmp,
                [self._row(raum="R3", befund="ohne_hd", schwere="2.0", ohne_hd="55")],
            )
            rc, lines = run_main(folder)
            self.assertEqual(rc, 0)
            self.assertIn(
                "55% ohne HD-Asset (hochskaliertes Original)",
                lines[1],
            )

    def test_main_lists_largest_areas_ignoring_dash(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self._folder_with_rows(
                tmp,
                [
                    self._row(
                        raum="R4",
                        schwere="3.0",
                        flaeche1="120x80",
                        flaeche2="-",
                        flaeche3="",
                    )
                ],
            )
            rc, lines = run_main(folder)
            self.assertEqual(rc, 0)
            self.assertIn("groesste Stellen: 120x80", lines[1])
            self.assertNotIn("120x80,", lines[1])

    def test_main_appends_scroll_camera_fahrt(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self._folder_with_rows(
                tmp,
                [self._row(raum="R5", befund="verdeckt", schwere="3.0", verdeckt="10")],
                scroll_rows=[
                    {
                        "raum": "R5",
                        "drift_x": "1",
                        "drift_y": "2",
                        "versatz_max": "3",
                    }
                ],
            )
            rc, lines = run_main(folder)
            self.assertEqual(rc, 0)
            self.assertIn(
                "Kamerafahrt: Drift x 1 y 2, Versatz max 3",
                lines[1],
            )

    def test_main_skips_unauffaellig_and_below_minimum(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self._folder_with_rows(
                tmp,
                [
                    self._row(raum="R6", befund="unauffaellig", schwere="9.0"),
                    self._row(raum="R7", befund="verdeckt", schwere="1.0", verdeckt="20"),
                    self._row(raum="R8", befund="verdeckt", schwere="5.0", verdeckt="30"),
                ],
            )
            rc, lines = run_main(folder, minimum=2.5)
            self.assertEqual(rc, 0)
            body = "\n".join(lines)
            self.assertNotIn("R6", body)
            self.assertNotIn("R7", body)
            self.assertIn("Raum R8", body)
            self.assertTrue(lines[0].startswith("1 Raeume"))

    def test_main_skips_unparseable_schwere(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self._folder_with_rows(
                tmp,
                [
                    self._row(raum="R9", befund="verdeckt", schwere="gut", verdeckt="40"),
                    self._row(raum="R10", befund="verdeckt", schwere="4.0", verdeckt="50"),
                ],
            )
            rc, lines = run_main(folder)
            self.assertEqual(rc, 0)
            body = "\n".join(lines)
            self.assertNotIn("R9", body)
            self.assertIn("Raum R10", body)

    def test_main_header_and_indented_room_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self._folder_with_rows(
                tmp,
                [
                    self._row(raum="R11", schwere="1.0"),
                    self._row(raum="R12", schwere="2.0"),
                ],
            )
            rc, lines = run_main(folder)
            self.assertEqual(rc, 0)
            self.assertEqual(lines[0], "2 Raeume ueber der Schwelle 0.0")
            self.assertEqual(len(lines), 3)
            for line in lines[1:]:
                self.assertTrue(line.startswith("  "))
                self.assertTrue(line.startswith("  Raum "))

    def test_main_without_befunde_csv_prints_zero_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "leer")
            os.makedirs(folder)
            rc, lines = run_main(folder)
            self.assertEqual(rc, 0)
            self.assertEqual(lines, ["0 Raeume ueber der Schwelle 0.0"])


if __name__ == "__main__":
    unittest.main()
