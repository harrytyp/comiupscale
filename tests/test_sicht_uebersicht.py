#!/usr/bin/env python3
"""Selbsttest fuer die Ersetzungstabelle, Punkte und HTML-Erzeugung von
tools/sicht_uebersicht.py.

Aufruf: ./venv/bin/python3 tests/test_sicht_uebersicht.py
Braucht nur die Standardbibliothek; alle Dateien liegen in temporaeren
Verzeichnissen.
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import sicht_uebersicht as uebersicht  # noqa: E402

PUNKTE_SCHLUESSEL = {
    "nr",
    "titel",
    "worum",
    "geaendert",
    "gemessen",
    "bild",
    "frage",
    "optionen",
}
ERWARTETE_NUMMERN = {16, 20, 26, 15, 4, 35}


class DeTest(unittest.TestCase):
    def test_de_replaces_known_words(self):
        self.assertEqual(uebersicht.de("Stueck Groesse"), "Stück Größe")

    def test_de_leaves_unknown_word_unchanged(self):
        self.assertEqual(uebersicht.de("unbekannt Wort"), "unbekannt Wort")

    def test_uml_has_24_unique_keys(self):
        self.assertEqual(len(uebersicht.UML), 24)
        self.assertEqual(len(set(uebersicht.UML.keys())), 24)

    def test_uml_values_contain_no_key(self):
        for key, value in uebersicht.UML.items():
            for other in uebersicht.UML:
                self.assertNotIn(other, value, f"{key!r} -> {value!r} enthaelt {other!r}")

    def test_de_applies_every_uml_entry(self):
        for key, value in uebersicht.UML.items():
            self.assertEqual(uebersicht.de(key), value)


class PunkteTest(unittest.TestCase):
    def test_punkte_has_six_entries_with_expected_numbers(self):
        self.assertEqual(len(uebersicht.PUNKTE), 6)
        nummern = [p["nr"] for p in uebersicht.PUNKTE]
        self.assertEqual(len(set(nummern)), 6)
        self.assertEqual(set(nummern), ERWARTETE_NUMMERN)

    def test_every_punkt_has_all_eight_keys(self):
        for punkt in uebersicht.PUNKTE:
            self.assertEqual(set(punkt.keys()), PUNKTE_SCHLUESSEL, punkt.get("nr"))

    def test_every_punkt_has_exactly_three_options(self):
        for punkt in uebersicht.PUNKTE:
            self.assertEqual(len(punkt["optionen"]), 3, punkt["nr"])
            for option in punkt["optionen"]:
                self.assertTrue(isinstance(option, str) and option.strip())


class BildTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.sicht = Path(self.tmp.name)

    def test_bild_returns_relative_path_when_file_exists(self):
        ordner = self.sicht / "16"
        ordner.mkdir(parents=True)
        (ordner / "8bit.png").write_bytes(b"png")
        with mock.patch.object(uebersicht, "SICHT", self.sicht):
            self.assertEqual(uebersicht.bild(16, "8bit.png"), "16/8bit.png")
            self.assertEqual(uebersicht.bild(16, "hd.png"), "")

    def test_bild_returns_empty_without_file(self):
        with mock.patch.object(uebersicht, "SICHT", self.sicht):
            self.assertEqual(uebersicht.bild(16, "8bit.png"), "")


class MainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.sicht = Path(self.tmp.name)
        self.out = self.sicht / "uebersicht.html"

    def run_main(self):
        stdout = io.StringIO()
        with mock.patch.object(uebersicht, "SICHT", self.sicht), \
                mock.patch.object(uebersicht, "OUT", self.out), \
                contextlib.redirect_stdout(stdout):
            rc = uebersicht.main()
        return rc, stdout.getvalue()

    def test_main_writes_html_with_sections_options_and_header(self):
        rc, ausgabe = self.run_main()
        self.assertEqual(rc, 0)
        self.assertTrue(self.out.exists())
        text = self.out.read_text(encoding="utf-8")
        self.assertEqual(text.count("<section>"), 6)
        self.assertEqual(text.count('<li><span class="k">'), 18)
        self.assertIn("#16", text)
        self.assertIn(f"geschrieben: {self.out} ({self.out.stat().st_size} Bytes)", ausgabe)

    def test_main_without_images_has_no_image_pair(self):
        self.run_main()
        text = self.out.read_text(encoding="utf-8")
        self.assertNotIn('class="paar"', text)

    def test_main_with_both_images_includes_pair(self):
        ordner = self.sicht / "16"
        ordner.mkdir(parents=True)
        (ordner / "8bit.png").write_bytes(b"png")
        (ordner / "hd.png").write_bytes(b"png")
        self.run_main()
        text = self.out.read_text(encoding="utf-8")
        self.assertEqual(text.count('class="paar"'), 1)
        self.assertIn('src="16/8bit.png"', text)
        self.assertIn('src="16/hd.png"', text)


if __name__ == "__main__":
    unittest.main()
