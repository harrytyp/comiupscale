#!/usr/bin/env python3
"""Tests fuer tools/music_map/convert_ost.py::find_flac (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_convert_ost.py
Oder:     python3 tests/test_convert_ost.py

Legt nur leere synthetische Dateien in einem TemporaryDirectory an und prueft die
Suchreihenfolge von find_flac. main() und ffmpeg werden nicht aufgerufen.
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "music_map"))

import convert_ost  # noqa: E402

SPACED = "04 Ye Pining of a Rotten Heart"
OST_WAV = "ost_04_Ye_Pining_of_a_Rotten_Heart.wav"


class FindFlacTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.ost_dir = self._tmp.name

    def touch(self, name):
        path = os.path.join(self.ost_dir, name)
        open(path, "wb").close()
        return path

    def test_ost_prefix_finds_underscore_flac(self):
        path = self.touch("04_Ye_Pining_of_a_Rotten_Heart.flac")
        found, spaced = convert_ost.find_flac(self.ost_dir, OST_WAV)
        self.assertEqual(found, path)
        self.assertEqual(spaced, SPACED)

    def test_ost_prefix_finds_spaced_flac(self):
        path = self.touch(SPACED + ".flac")
        found, spaced = convert_ost.find_flac(self.ost_dir, OST_WAV)
        self.assertEqual(found, path)
        self.assertEqual(spaced, SPACED)

    def test_flac_wins_over_mp3(self):
        flac = self.touch("04_Ye_Pining_of_a_Rotten_Heart.flac")
        self.touch("04_Ye_Pining_of_a_Rotten_Heart.mp3")
        found, spaced = convert_ost.find_flac(self.ost_dir, OST_WAV)
        self.assertEqual(found, flac)
        self.assertEqual(spaced, SPACED)

    def test_uppercase_flac_is_accepted(self):
        path = self.touch("04_Ye_Pining_of_a_Rotten_Heart.FLAC")
        found, spaced = convert_ost.find_flac(self.ost_dir, OST_WAV)
        self.assertEqual(found, path)
        self.assertEqual(spaced, SPACED)

    def test_lowercase_mp3_used_when_no_flac(self):
        path = self.touch("04_Ye_Pining_of_a_Rotten_Heart.mp3")
        found, spaced = convert_ost.find_flac(self.ost_dir, OST_WAV)
        self.assertEqual(found, path)
        self.assertEqual(spaced, SPACED)

    def test_uppercase_mp3_used_when_no_flac(self):
        path = self.touch("04_Ye_Pining_of_a_Rotten_Heart.MP3")
        found, spaced = convert_ost.find_flac(self.ost_dir, OST_WAV)
        self.assertEqual(found, path)
        self.assertEqual(spaced, SPACED)

    def test_underscore_file_beats_spaced_file(self):
        underscore = self.touch("04_Ye_Pining_of_a_Rotten_Heart.flac")
        self.touch(SPACED + ".flac")
        found, spaced = convert_ost.find_flac(self.ost_dir, OST_WAV)
        self.assertEqual(found, underscore)
        self.assertEqual(spaced, SPACED)

    def test_wav_alone_is_not_accepted(self):
        self.touch("04_Ye_Pining_of_a_Rotten_Heart.wav")
        self.assertEqual(convert_ost.find_flac(self.ost_dir, OST_WAV), (None, None))

    def test_name_without_ost_prefix_is_handled_the_same(self):
        path = self.touch("foo.flac")
        found, spaced = convert_ost.find_flac(self.ost_dir, "foo.wav")
        self.assertEqual(found, path)
        self.assertEqual(spaced, "foo")

    def test_name_without_ost_prefix_converts_underscores_to_spaces(self):
        path = self.touch("foo_bar.flac")
        found, spaced = convert_ost.find_flac(self.ost_dir, "foo_bar.wav")
        self.assertEqual(found, path)
        self.assertEqual(spaced, "foo bar")

    def test_empty_dir_returns_none_without_error(self):
        found, spaced = convert_ost.find_flac(self.ost_dir, OST_WAV)
        self.assertEqual((found, spaced), (None, None))

    def test_missing_dir_returns_none(self):
        missing = os.path.join(self.ost_dir, "does-not-exist")
        found, spaced = convert_ost.find_flac(missing, OST_WAV)
        self.assertEqual((found, spaced), (None, None))


if __name__ == "__main__":
    unittest.main()
