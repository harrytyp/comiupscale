#!/usr/bin/env python3
"""Selbsttest fuer scripts/upscale_fonts_esrgan.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_upscale_fonts_esrgan.py

torch, spandrel und das Modell werden als Attrappen in sys.modules
eingesetzt; es wird kein echtes torch und kein Modell geladen.  PIL und numpy
arbeiten echt, alle Dateien liegen unter tempfile.TemporaryDirectory().
"""
import contextlib
import io
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import upscale_fonts_esrgan as ufe  # noqa: E402


class FakeTensor:
    def __init__(self, array):
        self.arr = np.asarray(array)

    @property
    def shape(self):
        return self.arr.shape

    def unsqueeze(self, dim):
        return FakeTensor(np.expand_dims(self.arr, axis=dim))

    def float(self):
        return FakeTensor(self.arr.astype(np.float32))

    def __truediv__(self, other):
        return FakeTensor(self.arr / other)

    def squeeze(self, dim):
        return FakeTensor(np.squeeze(self.arr, axis=dim))

    def clamp(self, low, high):
        return FakeTensor(np.clip(self.arr, low, high))

    def permute(self, *dims):
        return FakeTensor(np.transpose(self.arr, dims))

    def numpy(self):
        return self.arr


def make_fake_modules(records, constant=0.25):
    torch_mod = types.ModuleType("torch")

    def set_num_threads(count):
        records["set_num_threads"].append(count)

    @contextlib.contextmanager
    def no_grad():
        records["no_grad"].append(True)
        yield

    torch_mod.set_num_threads = set_num_threads
    torch_mod.from_numpy = lambda array: FakeTensor(np.array(array, copy=True))
    torch_mod.no_grad = no_grad

    class FakeModel:
        def cpu(self):
            records["cpu"] += 1
            return self

        def eval(self):
            records["eval"] += 1
            return self

        def __call__(self, tensor):
            records["call_shapes"].append(tuple(tensor.arr.shape))
            _, channels, height, width = tensor.arr.shape
            out = np.full(
                (1, channels, height * 4, width * 4),
                constant,
                dtype=np.float32,
            )
            return FakeTensor(out)

    spandrel_mod = types.ModuleType("spandrel")

    class ModelLoader:
        def load_from_file(self, path):
            records["load_from_file"].append(path)
            return FakeModel()

    spandrel_mod.ModelLoader = ModelLoader
    return torch_mod, spandrel_mod


def blank_records():
    return {
        "set_num_threads": [],
        "load_from_file": [],
        "cpu": 0,
        "eval": 0,
        "call_shapes": [],
        "no_grad": [],
    }


def write_chars(path, size=(16, 16), constant_alpha=None):
    width, height = size
    arr = np.zeros((height, width, 4), dtype=np.uint8)
    arr[..., 0] = 10
    arr[..., 1] = 40
    arr[..., 2] = 90
    if constant_alpha is not None:
        arr[..., 3] = constant_alpha
    else:
        arr[..., 3] = (
            np.arange(width * height, dtype=np.uint8).reshape(height, width) % 251
        )
    os.makedirs(os.path.dirname(str(path)), exist_ok=True)
    Image.fromarray(arr, mode="RGBA").save(path)
    return arr[..., 3]


class UpscaleFontsEsrganTest(unittest.TestCase):
    def run_main(self, src, dst, model, records, constant=0.25, cpu_count=8):
        torch_mod, spandrel_mod = make_fake_modules(records, constant=constant)
        argv = ["upscale_fonts_esrgan.py", str(src), str(dst), str(model)]
        out = io.StringIO()
        old_argv = sys.argv
        try:
            with mock.patch.dict(
                sys.modules, {"torch": torch_mod, "spandrel": spandrel_mod}
            ):
                with mock.patch.object(os, "cpu_count", return_value=cpu_count):
                    sys.argv = argv
                    with contextlib.redirect_stdout(out):
                        result = ufe.main()
        finally:
            sys.argv = old_argv
        return result, out.getvalue()

    def test_output_filename_mode_and_4x_size_16x16(self):
        records = blank_records()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = os.path.join(tmp)
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            model = os.path.join(tmp, "model.pth")
            write_chars(path=os.path.join(src, "FONT1", "chars.png"))
            result, output = self.run_main(src, dst, model, records)

            self.assertIsNone(result)
            out_path = os.path.join(dst, "FONT1.NUT_chars.png")
            self.assertTrue(os.path.isfile(out_path))
            with Image.open(out_path) as image:
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.size, (64, 64))
            self.assertIn("Upscaling FONT1 (16x16) ...", output)
            self.assertIn("FONT1.NUT_chars.png (64x64)", output)

    def test_second_size_32x24_scales_to_128x96(self):
        records = blank_records()
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            model = os.path.join(tmp, "model.pth")
            write_chars(path=os.path.join(src, "FONT1", "chars.png"), size=(32, 24))
            self.run_main(src, dst, model, records)

            out_path = os.path.join(dst, "FONT1.NUT_chars.png")
            with Image.open(out_path) as image:
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.size, (128, 96))
            self.assertEqual(records["call_shapes"], [(1, 3, 24, 32)])

    def test_constant_rgb_output_has_equal_channels(self):
        records = blank_records()
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            model = os.path.join(tmp, "model.pth")
            write_chars(path=os.path.join(src, "FONT1", "chars.png"))
            self.run_main(src, dst, model, records, constant=0.25)

            with Image.open(os.path.join(dst, "FONT1.NUT_chars.png")) as image:
                arr = np.asarray(image.convert("RGBA"))
            self.assertEqual(arr[..., 0].shape, (64, 64))
            self.assertTrue(np.all(arr[..., 0] == arr[..., 1]))
            self.assertTrue(np.all(arr[..., 1] == arr[..., 2]))
            self.assertTrue(np.all(arr[..., 0] == 63))

    def test_alpha_comes_from_source_mask_with_4x_size(self):
        records = blank_records()
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            model = os.path.join(tmp, "model.pth")
            alpha = write_chars(path=os.path.join(src, "FONT1", "chars.png"))
            self.run_main(src, dst, model, records, constant=0.5)

            expected_alpha = Image.fromarray(alpha, mode="L").resize(
                (64, 64), Image.LANCZOS
            )
            with Image.open(os.path.join(dst, "FONT1.NUT_chars.png")) as image:
                out_alpha = image.getchannel("A")
                self.assertEqual(out_alpha.size, (64, 64))
                self.assertTrue(
                    np.array_equal(np.asarray(out_alpha), np.asarray(expected_alpha))
                )

    def test_dst_created_including_missing_parent(self):
        records = blank_records()
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "missing_parent", "deep", "dst")
            model = os.path.join(tmp, "model.pth")
            write_chars(path=os.path.join(src, "FONT1", "chars.png"))
            self.assertFalse(os.path.isdir(os.path.dirname(dst)))
            self.run_main(src, dst, model, records)

            self.assertTrue(os.path.isdir(dst))
            self.assertTrue(os.path.isfile(os.path.join(dst, "FONT1.NUT_chars.png")))

    def test_skip_folder_without_chars_png(self):
        records = blank_records()
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            model = os.path.join(tmp, "model.pth")
            write_chars(path=os.path.join(src, "FONT1", "chars.png"))
            os.makedirs(os.path.join(src, "FONT2"))
            _, output = self.run_main(src, dst, model, records)

            self.assertIn("skip FONT2 (no chars.png)", output)
            self.assertFalse(os.path.exists(os.path.join(dst, "FONT2.NUT_chars.png")))
            self.assertTrue(os.path.isfile(os.path.join(dst, "FONT1.NUT_chars.png")))
            self.assertEqual(len(records["call_shapes"]), 1)

    def test_non_matching_folders_ignored_and_literal_sorted_order(self):
        records = blank_records()
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            model = os.path.join(tmp, "model.pth")
            write_chars(path=os.path.join(src, "FONT10", "chars.png"), size=(8, 8))
            write_chars(path=os.path.join(src, "FONT9", "chars.png"), size=(16, 16))
            write_chars(path=os.path.join(src, "XFONT3", "chars.png"))
            write_chars(path=os.path.join(src, "MYFONT4", "chars.png"))
            _, output = self.run_main(src, dst, model, records)

            self.assertEqual(records["call_shapes"], [(1, 3, 8, 8), (1, 3, 16, 16)])
            self.assertTrue(os.path.isfile(os.path.join(dst, "FONT10.NUT_chars.png")))
            self.assertTrue(os.path.isfile(os.path.join(dst, "FONT9.NUT_chars.png")))
            self.assertFalse(os.path.exists(os.path.join(dst, "XFONT3.NUT_chars.png")))
            self.assertFalse(os.path.exists(os.path.join(dst, "MYFONT4.NUT_chars.png")))
            self.assertNotIn("XFONT3", output)
            self.assertNotIn("MYFONT4", output)
            self.assertLess(
                output.index("Upscaling FONT10"), output.index("Upscaling FONT9")
            )

    def test_model_loader_and_model_lifecycle(self):
        records = blank_records()
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            model = os.path.join(tmp, "the-model.pth")
            write_chars(path=os.path.join(src, "FONT1", "chars.png"))
            self.run_main(src, dst, model, records)

            self.assertEqual(records["load_from_file"], [model])
            self.assertEqual(records["cpu"], 1)
            self.assertEqual(records["eval"], 1)
            self.assertEqual(records["no_grad"], [True])

    def test_set_num_threads_uses_cpu_count(self):
        records = blank_records()
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            model = os.path.join(tmp, "model.pth")
            write_chars(path=os.path.join(src, "FONT1", "chars.png"))
            self.run_main(src, dst, model, records, cpu_count=12)

            self.assertEqual(records["set_num_threads"], [12])

    def test_set_num_threads_falls_back_to_4_when_cpu_count_none(self):
        records = blank_records()
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            model = os.path.join(tmp, "model.pth")
            write_chars(path=os.path.join(src, "FONT1", "chars.png"))
            self.run_main(src, dst, model, records, cpu_count=None)

            self.assertEqual(records["set_num_threads"], [4])

    def test_main_returns_none(self):
        records = blank_records()
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            model = os.path.join(tmp, "model.pth")
            write_chars(path=os.path.join(src, "FONT1", "chars.png"))
            result, _ = self.run_main(src, dst, model, records)

            self.assertIsNone(result)

    def test_fewer_than_three_args_raises_index_error(self):
        old_argv = sys.argv
        try:
            sys.argv = ["upscale_fonts_esrgan.py", "/tmp/only-src"]
            with self.assertRaises(IndexError):
                ufe.main()
        finally:
            sys.argv = old_argv


if __name__ == "__main__":
    unittest.main()
