#!/usr/bin/env python3
"""Selbsttest fuer harness/make_steps_image.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_make_steps_image.py
Alle Testdaten liegen selbst gebaut in tempfile.TemporaryDirectory(); unter
/opt/data/projects/comi-hd/work/dumps wird nie gelesen.
"""
import contextlib
import importlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARNESS_DIR = os.path.join(ROOT, "harness")
if HARNESS_DIR not in sys.path:
    sys.path.insert(0, HARNESS_DIR)

import dumps  # noqa: E402
import make_steps_image as mod  # noqa: E402

DEFAULT_DUMPS = "/opt/data/projects/comi-hd/work/dumps"
COLOR_A = (255, 0, 0)
COLOR_B = (0, 255, 0)
COLOR_C = (0, 0, 255)
BG = (20, 20, 20)


def write_ppm(path, width, height, color):
    pixel = bytes(color) * (width * height)
    header = ("P6\n%d %d\n255\n" % (width, height)).encode("ascii")
    with open(path, "wb") as handle:
        handle.write(header + pixel)


def make_default_dumps(tmp):
    write_ppm(os.path.join(tmp, "hd_ref.ppm"), 2, 2, COLOR_A)
    write_ppm(os.path.join(tmp, "hd_step_2_vordergrund.ppm"), 4, 4, COLOR_B)
    write_ppm(os.path.join(tmp, "hd_step_3_objekte.ppm"), 4, 4, COLOR_C)


def run_main(tmp, argv):
    out = io.StringIO()
    with mock.patch.object(mod, "DUMPS", tmp), \
            mock.patch.object(sys, "argv", argv), \
            contextlib.redirect_stdout(out):
        result = mod.main()
    return result, out.getvalue()


class MakeStepsImageTest(unittest.TestCase):
    def test_default_argv_uses_room25_and_default_steps(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_default_dumps(tmp)
            result, _ = run_main(tmp, ["make_steps_image.py"])
            self.assertIsNone(result)
            path = os.path.join(tmp, "raum25_stufen.png")
            self.assertTrue(os.path.isfile(path))
            with Image.open(path) as image:
                self.assertEqual(image.size, (18, 2))

    def test_room_argument_overrides_output_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_default_dumps(tmp)
            _, _ = run_main(tmp, ["make_steps_image.py", "9"])
            self.assertFalse(os.path.exists(os.path.join(tmp, "raum25_stufen.png")))
            path = os.path.join(tmp, "raum9_stufen.png")
            self.assertTrue(os.path.isfile(path))
            with Image.open(path) as image:
                self.assertEqual(image.size, (18, 2))

    def test_pixel_layout_of_canvas(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_default_dumps(tmp)
            run_main(tmp, ["make_steps_image.py"])
            with Image.open(os.path.join(tmp, "raum25_stufen.png")) as image:
                pixels = np.array(image)
            self.assertEqual(pixels.shape, (2, 18, 3))
            for y in range(2):
                for x in list(range(0, 2)) + list(range(8, 10)) + list(range(16, 18)):
                    self.assertNotEqual(tuple(pixels[y, x]), BG)
                for x in range(0, 2):
                    self.assertEqual(tuple(pixels[y, x]), COLOR_A)
                for x in range(8, 10):
                    self.assertEqual(tuple(pixels[y, x]), COLOR_B)
                for x in range(16, 18):
                    self.assertEqual(tuple(pixels[y, x]), COLOR_C)
                for x in list(range(2, 8)) + list(range(10, 16)):
                    self.assertEqual(tuple(pixels[y, x]), BG)

    def test_stdout_line_format_path_and_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_default_dumps(tmp)
            _, text = run_main(tmp, ["make_steps_image.py"])
            expected_path = os.path.join(tmp, "raum25_stufen.png")
            self.assertEqual(text, "%s (18, 2)\n" % expected_path)
            line = text.strip()
            self.assertTrue(line.startswith(tmp))
            self.assertTrue(line.split(" ")[0].endswith("raum25_stufen.png"))

    def test_step_names_override_reads_given_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_ppm(os.path.join(tmp, "hd_ref.ppm"), 2, 2, COLOR_A)
            write_ppm(os.path.join(tmp, "hd_step_1_hintergrund.ppm"), 4, 4, COLOR_B)
            write_ppm(os.path.join(tmp, "hd_step_4_kostueme.ppm"), 4, 4, COLOR_C)
            result, _ = run_main(
                tmp,
                ["make_steps_image.py", "25", "1_hintergrund", "4_kostueme"],
            )
            self.assertIsNone(result)
            with Image.open(os.path.join(tmp, "raum25_stufen.png")) as image:
                self.assertEqual(image.size, (18, 2))
                pixels = np.array(image)
            self.assertEqual(tuple(pixels[0, 8]), COLOR_B)
            self.assertEqual(tuple(pixels[0, 16]), COLOR_C)

    def test_scale_to_downscales_4x4_steps_to_2x2(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_ppm(os.path.join(tmp, "ref.ppm"), 2, 2, COLOR_A)
            write_ppm(os.path.join(tmp, "step.ppm"), 4, 4, COLOR_B)
            ref = dumps.load_ppm(os.path.join(tmp, "ref.ppm"))
            step = dumps.load_ppm(os.path.join(tmp, "step.ppm"))
            scaled = dumps.scale_to(step, ref.shape[1], ref.shape[0])
            self.assertEqual(scaled.shape, (2, 2, 3))
            self.assertTrue(np.all(scaled == np.array(COLOR_B, dtype=np.uint8)))

    def test_2x2_and_4x4_steps_produce_same_canvas(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_default_dumps(tmp)
            run_main(tmp, ["make_steps_image.py", "25", "2_vordergrund", "3_objekte"])
            with Image.open(os.path.join(tmp, "raum25_stufen.png")) as image:
                from_4x4 = np.array(image)

        with tempfile.TemporaryDirectory() as tmp:
            write_ppm(os.path.join(tmp, "hd_ref.ppm"), 2, 2, COLOR_A)
            write_ppm(os.path.join(tmp, "hd_step_2_vordergrund.ppm"), 2, 2, COLOR_B)
            write_ppm(os.path.join(tmp, "hd_step_3_objekte.ppm"), 2, 2, COLOR_C)
            run_main(tmp, ["make_steps_image.py", "25", "2_vordergrund", "3_objekte"])
            with Image.open(os.path.join(tmp, "raum25_stufen.png")) as image:
                from_2x2 = np.array(image)

        np.testing.assert_array_equal(from_4x4, from_2x2)

    def test_missing_ref_raises_filenotfounderror(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_ppm(os.path.join(tmp, "hd_step_2_vordergrund.ppm"), 4, 4, COLOR_B)
            write_ppm(os.path.join(tmp, "hd_step_3_objekte.ppm"), 4, 4, COLOR_C)
            with self.assertRaises(FileNotFoundError):
                run_main(tmp, ["make_steps_image.py"])

    def test_missing_step_file_raises_filenotfounderror(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_ppm(os.path.join(tmp, "hd_ref.ppm"), 2, 2, COLOR_A)
            write_ppm(os.path.join(tmp, "hd_step_2_vordergrund.ppm"), 4, 4, COLOR_B)
            with self.assertRaises(FileNotFoundError):
                run_main(tmp, ["make_steps_image.py"])

    def test_hd_dump_dir_env_override_on_reload(self):
        try:
            with mock.patch.dict(os.environ, {"HD_DUMP_DIR": "/x"}):
                importlib.reload(mod)
                self.assertEqual(mod.DUMPS, "/x")
            importlib.reload(mod)
        finally:
            importlib.reload(mod)

    def test_default_dumps_path_when_env_unset(self):
        try:
            with mock.patch.dict(os.environ, {}, clear=True):
                importlib.reload(mod)
                self.assertEqual(mod.DUMPS, DEFAULT_DUMPS)
        finally:
            importlib.reload(mod)


if __name__ == "__main__":
    unittest.main()
