#!/usr/bin/env python3
import os
import sys
import tempfile
import unittest
import zipfile

import numpy as np

SCRIPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from fix_mask_alpha import _strip_room, dilate, fill_from_neighbours, source_bytes


class StripRoomTests(unittest.TestCase):
    def test_strip_room_removes_four_digit_room_prefix(self):
        self.assertEqual(_strip_room("0001_logo_01.png"), "logo_01.png")

    def test_strip_room_requires_exactly_four_digits(self):
        self.assertEqual(_strip_room("001_logo.png"), "001_logo.png")
        self.assertEqual(_strip_room("12_x.png"), "12_x.png")
        self.assertEqual(_strip_room("logo.png"), "logo.png")

    def test_strip_room_keeps_bare_four_digits(self):
        self.assertEqual(_strip_room("0001"), "0001")


class DilateTests(unittest.TestCase):
    def test_dilate_radius_one_gives_center_plus_orthogonal_neighbours(self):
        mask = np.zeros((5, 5), dtype=bool)
        mask[2, 2] = True
        out = dilate(mask, radius=1)
        coords = set(zip(*np.nonzero(out)))
        self.assertEqual(coords, {(2, 2), (1, 2), (3, 2), (2, 1), (2, 3)})

    def test_dilate_radius_two_grows_further(self):
        mask = np.zeros((5, 5), dtype=bool)
        mask[2, 2] = True
        one = dilate(mask, radius=1)
        two = dilate(mask, radius=2)
        self.assertGreater(int(two.sum()), int(one.sum()))
        self.assertEqual(int(two.sum()), 13)
        self.assertTrue(two[0, 2])
        self.assertTrue(two[4, 2])
        self.assertTrue(two[2, 0])
        self.assertTrue(two[2, 4])
        self.assertFalse(two[0, 0])

    def test_dilate_empty_mask_stays_empty(self):
        mask = np.zeros((5, 5), dtype=bool)
        out = dilate(mask, radius=2)
        self.assertFalse(out.any())

    def test_dilate_radius_zero_leaves_mask_unchanged(self):
        mask = np.zeros((5, 5), dtype=bool)
        mask[1, 3] = True
        out = dilate(mask, radius=0)
        self.assertTrue(np.array_equal(out, mask))
        self.assertIsNot(out, mask)

    def test_dilate_wraps_at_column_and_row_edges(self):
        mask = np.zeros((5, 5), dtype=bool)
        mask[2, 0] = True
        out = dilate(mask, radius=1)
        self.assertTrue(out[2, 4])
        mask2 = np.zeros((5, 5), dtype=bool)
        mask2[0, 2] = True
        out2 = dilate(mask2, radius=1)
        self.assertTrue(out2[4, 2])


class FillFromNeighboursTests(unittest.TestCase):
    def test_fill_from_neighbours_center_takes_surrounding_color(self):
        rgb = np.empty((5, 5, 3), dtype=np.uint8)
        rgb[:, :] = (30, 140, 220)
        rgb[2, 2] = (0, 0, 0)
        hole = np.zeros((5, 5), dtype=bool)
        hole[2, 2] = True
        out = fill_from_neighbours(rgb, hole, radius=1)
        self.assertEqual(tuple(out[2, 2]), (30, 140, 220))
        mask = np.ones((5, 5), dtype=bool)
        mask[2, 2] = False
        self.assertTrue(np.array_equal(out[mask], rgb[mask]))

    def test_fill_from_neighbours_known_excludes_other_colors(self):
        rgb = np.empty((5, 5, 3), dtype=np.uint8)
        rgb[:, :] = (200, 0, 0)
        rgb[2, 2] = (0, 0, 0)
        rgb[2, 1] = (10, 20, 30)
        hole = np.zeros((5, 5), dtype=bool)
        hole[2, 2] = True
        known = np.zeros((5, 5), dtype=bool)
        known[2, 1] = True
        out = fill_from_neighbours(rgb, hole, radius=1, known=known)
        self.assertEqual(tuple(out[2, 2]), (10, 20, 30))

    def test_fill_from_neighbours_empty_hole_returns_input(self):
        rgb = np.arange(4 * 4 * 3, dtype=np.uint8).reshape(4, 4, 3)
        hole = np.zeros((4, 4), dtype=bool)
        out = fill_from_neighbours(rgb, hole, radius=1)
        self.assertIs(out, rgb)
        self.assertTrue(np.array_equal(out, rgb))

    def test_fill_from_neighbours_hole_without_source_stays_unchanged(self):
        rgb = np.empty((5, 5, 3), dtype=np.uint8)
        rgb[:, :] = (80, 90, 100)
        rgb[2, 2] = (5, 6, 7)
        hole = np.zeros((5, 5), dtype=bool)
        hole[2, 2] = True
        known = np.zeros((5, 5), dtype=bool)
        out = fill_from_neighbours(rgb, hole, radius=1, known=known)
        self.assertTrue(np.array_equal(out, rgb))


class SourceBytesTests(unittest.TestCase):
    def test_source_bytes_zip_finds_alternate_room_prefix_under_0000(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "src.zip")
            payload = b"source-with-zero-room"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("objects/0000_logo_01.png", payload)
            self.assertEqual(source_bytes(path, None, "objects", "0022_logo_01.png"), payload)

    def test_source_bytes_zip_finds_unprefixed_name_under_objects(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "src.zip")
            payload = b"source-without-room"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("objects/logo_01.png", payload)
            self.assertEqual(source_bytes(path, None, "objects", "0022_logo_01.png"), payload)

    def test_source_bytes_zip_fallback_word_finds_deviating_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "src.zip")
            payload = b"source-with-other-room"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("objects/0099_logo_01.png", payload)
            self.assertEqual(source_bytes(path, None, "objects", "0022_logo_01.png"), payload)

    def test_source_bytes_zip_missing_entry_returns_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "src.zip")
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("objects/other.png", b"other")
                z.writestr("objects_layers/logo_01.png", b"wrong-prefix")
            self.assertIsNone(source_bytes(path, None, "objects", "0022_logo_01.png"))


if __name__ == "__main__":
    unittest.main()
