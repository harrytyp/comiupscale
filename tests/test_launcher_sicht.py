#!/usr/bin/env python3
"""Sichtpruefung Task 3.7: HTML, Tabellen, Delta und PNG-Belege.

Aufruf: python3 tests/test_launcher_sicht.py
"""
import glob
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHASE_DIR = os.path.join(ROOT, "reports", "launcher", "phase37")
HTML_PATH = os.path.join(PHASE_DIR, "index.html")
BILDER_DIR = os.path.join(PHASE_DIR, "bilder")

VERSIONS = [
    ("1.0.3", "2026-07-18", "120000"),
    ("1.0.4", "2026-08-02", "130000"),
    ("1.0.5", "2026-08-20", "160000"),
    ("1.0.6", "2026-09-05", "170000"),
    ("1.0.7", "2026-09-19", "190000"),
    ("1.0.8", "2026-10-07", "9244"),
    ("1.0.9", "2026-10-28", "31416497"),
    ("1.0.10", "2026-11-18", "10696"),
    ("1.0.11", "2026-12-10", "4822034"),
]

ENGINES = [
    ("v0.0.75", "2026-11-25"),
    ("v0.0.74", "2026-11-24"),
    ("v0.0.73", "2026-11-20"),
    ("v0.0.70", "2026-11-02"),
    ("v0.0.50", "2026-07-14"),
]

EXPECTED_PNGS = [
    "versions-success-640x400.png",
    "versions-success-1280x800.png",
    "versions-disabled-640x400.png",
    "engine-success-640x400.png",
    "engine-success-1280x800.png",
]

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def strip_tags(fragment):
    text = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", text).strip()


def table_rows(html):
    return [strip_tags(row) for row in re.findall(r"<tr>(.*?)</tr>", html, re.S)]


class LauncherSichtTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(HTML_PATH, encoding="utf-8") as fh:
            cls.html = fh.read()
        cls.rows = table_rows(cls.html)

    def row_with(self, needle):
        pattern = re.compile(rf"(?<!\S){re.escape(needle)}(?!\S)")
        matches = [row for row in self.rows if pattern.search(row)]
        self.assertTrue(matches, f"no table row contains {needle!r}")
        return matches[0]

    def test_html_lists_all_hd_versions_with_date_size_and_delta(self):
        for version, date, size in VERSIONS:
            row = self.row_with(version)
            self.assertIn(date, row, version)
            self.assertIn(size, row, version)
            self.assertIn("Delta:", row, version)

    def test_unavailable_marker_for_1_0_6(self):
        row = self.row_with("1.0.6")
        self.assertIn("nicht auswählbar", row)
        self.assertIn("gesperrt", row)

    def test_delta_packages_from_delta_packages_result(self):
        row = self.row_with("1.0.11")
        self.assertIn("hd_assets_v1.0.11.zip", row)
        self.assertIn("hd_patch_v1.0.11.zip", row)
        row10 = self.row_with("1.0.10")
        self.assertIn("keine", row10)
        row6 = self.row_with("1.0.6")
        self.assertIn("not selectable", row6)

    def test_html_lists_all_engine_builds_with_date_and_notes_url(self):
        for version, date in ENGINES:
            row = self.row_with(version)
            self.assertIn(date, row, version)
            self.assertIn(
                f"https://github.com/harrytyp/comiupscale/releases/tag/{version}", row
            )
            self.assertIn(version, self.html)

    def test_unavailable_marker_for_v0_0_70(self):
        row = self.row_with("v0.0.70")
        self.assertIn("nicht auswählbar", row)
        self.assertIn("kein Asset fuer linux", row)

    def test_pngs_have_signature_and_content(self):
        for name in EXPECTED_PNGS:
            path = os.path.join(BILDER_DIR, name)
            self.assertTrue(os.path.isfile(path), f"missing PNG {name}")
            with open(path, "rb") as fh:
                data = fh.read()
            self.assertGreater(len(data), 0, name)
            self.assertEqual(data[:8], PNG_SIGNATURE, name)
            self.assertGreater(len(data), 8, name)
        all_pngs = glob.glob(os.path.join(BILDER_DIR, "*.png"))
        self.assertGreaterEqual(len(all_pngs), 5)
        for path in all_pngs:
            with open(path, "rb") as fh:
                data = fh.read()
            self.assertGreater(len(data), 0, path)
            self.assertEqual(data[:8], PNG_SIGNATURE, path)


if __name__ == "__main__":
    unittest.main()
