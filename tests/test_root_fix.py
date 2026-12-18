#!/usr/bin/env python3
import contextlib
import io
import os
import sys
import tempfile
import unittest
import zipfile

import numpy as np
from PIL import Image as PILImage

SCRIPTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import test_root_fix as root_fix


def make_png_bytes(size=(4, 4), colour=(10, 20, 30)):
    image = PILImage.new("RGB", size, colour)
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def make_room_png_bytes(index=1, holdout=4):
    """16x16-P-Bild, dessen Rand index traegt (Maske)."""
    image = PILImage.new("P", (16, 16))
    image.putpalette([0, 0, 0, 227, 0, 195] + [0] * 762)
    arr = np.full((16, 16), index, dtype=np.uint8)
    arr[holdout:16 - holdout, holdout:16 - holdout] = 0
    image.putdata(arr.ravel().tolist())
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def write_zip(path, entries):
    with zipfile.ZipFile(path, "w") as z:
        for name, blob in entries.items():
            z.writestr(name, blob)


class TestLoadRaws(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._old_raw = root_fix.RAW
        self.addCleanup(setattr, root_fix, "RAW", self._old_raw)

    def patch_zip(self, entries):
        path = os.path.join(self._tmp.name, "raws.zip")
        write_zip(path, entries)
        root_fix.RAW = path
        return path

    def test_groups_by_room_and_returns_basename_bytes(self):
        b1 = make_png_bytes(colour=(1, 2, 3))
        b2 = make_png_bytes(colour=(4, 5, 6))
        b3 = make_png_bytes(colour=(7, 8, 9))
        self.patch_zip({
            "objects/0003_a_0000.png": b1,
            "objects/0003_b_0000.png": b2,
            "objects/0009_c_0000.png": b3,
        })
        rooms = root_fix.load_raws()
        self.assertEqual(set(rooms), {"0003", "0009"})
        self.assertEqual(len(rooms["0003"]), 2)
        self.assertEqual(len(rooms["0009"]), 1)
        self.assertEqual(rooms["0003"][0], ("0003_a_0000.png", b1))
        self.assertEqual(rooms["0003"][1], ("0003_b_0000.png", b2))
        self.assertEqual(rooms["0009"][0], ("0009_c_0000.png", b3))

    def test_ignores_entries_outside_objects(self):
        self.patch_zip({
            "costumes/x.png": make_png_bytes(),
            "objects/0003_a_0000.png": make_png_bytes(),
        })
        rooms = root_fix.load_raws()
        self.assertEqual(set(rooms), {"0003"})
        self.assertEqual(len(rooms["0003"]), 1)

    def test_ignores_non_png_under_objects(self):
        self.patch_zip({
            "objects/readme.txt": b"not an image",
            "objects/a.txt": b"also not png",
            "objects/0003_a_0000.png": make_png_bytes(),
        })
        rooms = root_fix.load_raws()
        self.assertEqual(set(rooms), {"0003"})
        self.assertEqual(len(rooms["0003"]), 1)

    def test_direct_file_under_objects_is_included(self):
        blob = make_png_bytes()
        self.patch_zip({"objects/0007_direct.png": blob})
        rooms = root_fix.load_raws()
        self.assertEqual(rooms, {"0007": [("0007_direct.png", blob)]})

    def test_empty_zip_returns_empty_dict(self):
        self.patch_zip({})
        self.assertEqual(root_fix.load_raws(), {})

    def test_room_key_is_part_before_first_underscore(self):
        self.patch_zip({
            "objects/abc.png": make_png_bytes(),
            "objects/0012_part_x.png": make_png_bytes(),
        })
        rooms = root_fix.load_raws()
        self.assertEqual(set(rooms), {"abc.png", "0012"})
        self.assertEqual(rooms["abc.png"][0][0], "abc.png")

    def test_limit_per_room_is_not_applied_in_load_raws(self):
        entries = {}
        for i in range(5):
            entries["objects/0003_%04d.png" % i] = make_png_bytes(colour=(i, i, i))
        self.patch_zip(entries)
        rooms = root_fix.load_raws(limit_per_room=2)
        self.assertEqual(len(rooms["0003"]), 5)


class TestTrnsRoundtrip(unittest.TestCase):
    def make_base(self):
        base = PILImage.new("P", (16, 16))
        base.putpalette([0, 0, 0, 227, 0, 195] + [0] * 762)
        arr = np.zeros((16, 16), dtype=np.uint8)
        arr[4:12, 4:12] = 1
        base.putdata(arr.ravel().tolist())
        return base

    def test_save_with_mask_writes_transparency_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "trns.png")
            base = self.make_base()
            self.assertTrue(root_fix.save_with_mask(base, path, 0))
            with PILImage.open(path) as back:
                self.assertEqual(back.info.get("transparency"), 0)

    def test_mask_from_transparency_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "trns.png")
            base = self.make_base()
            root_fix.save_with_mask(base, path, 0)
            with PILImage.open(path) as back:
                m = root_fix.mask_from_transparency(back)
            self.assertIsNotNone(m)
            self.assertEqual(int(m[8, 8]), 0)
            self.assertEqual(int(m[0, 0]), 255)


class _ImageProxy:
    def __init__(self, redirects):
        self._redirects = redirects

    def __getattr__(self, name):
        return getattr(PILImage, name)

    def open(self, fp, *args, **kwargs):
        if fp in self._redirects:
            fp = self._redirects[fp]
        return PILImage.open(fp, *args, **kwargs)


class TestMainSmallRun(unittest.TestCase):
    def run_main(self):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        zip_path = os.path.join(tmpdir.name, "raws.zip")
        hd_dir = os.path.join(tmpdir.name, "hd")
        os.makedirs(hd_dir)
        sheet_path = os.path.join(tmpdir.name, "blatt.png")
        blob = make_room_png_bytes(index=1)
        write_zip(zip_path, {
            "objects/0003_a_0000.png": blob,
            "objects/0003_b_0000.png": blob,
        })
        trns_path = os.path.join(tmpdir.name, "trns.png")

        old_raw, old_hd = root_fix.RAW, root_fix.HD
        old_image, old_save = root_fix.Image, root_fix.save_with_mask
        old_argv = sys.argv
        self.addCleanup(setattr, root_fix, "RAW", old_raw)
        self.addCleanup(setattr, root_fix, "HD", old_hd)
        self.addCleanup(setattr, root_fix, "Image", old_image)
        self.addCleanup(setattr, root_fix, "save_with_mask", old_save)
        self.addCleanup(setattr, sys, "argv", old_argv)

        root_fix.RAW = zip_path
        root_fix.HD = hd_dir
        root_fix.Image = _ImageProxy({"/tmp/rootfix_trns.png": trns_path})

        def redirected_save(im, path, mask_index, palette=None):
            if str(path) == "/tmp/rootfix_trns.png":
                path = trns_path
            return old_save(im, path, mask_index, palette)

        root_fix.save_with_mask = redirected_save
        sys.argv = ["test_root_fix.py", "--sheet", sheet_path]

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            result = root_fix.main()
        return result, buf.getvalue(), sheet_path

    def test_small_run_without_hd_returns_and_prints_sections(self):
        result, output, _sheet = self.run_main()
        self.assertIsNone(result)
        self.assertIn("tRNS-Rundlauf", output)
        self.assertIn("keine Abweichung", output)

    def test_small_run_without_samples_does_not_write_sheet(self):
        _result, _output, sheet = self.run_main()
        self.assertFalse(os.path.exists(sheet))


if __name__ == "__main__":
    unittest.main()
