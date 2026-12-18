#!/usr/bin/env python3
"""Selbsttest fuer scripts/add_costume_alpha.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_add_costume_alpha.py
Braucht Pillow und numpy; torch wird in den Phase-2-Tests gemockt.  Alle
Testdateien liegen unter tempfile.TemporaryDirectory().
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

import add_costume_alpha as aca  # noqa: E402

PALETTE = list(bytes(range(256)) * 3)


def write_indexed_png(path, rows):
    height = len(rows)
    width = len(rows[0])
    image = Image.new("P", (width, height))
    image.putpalette(PALETTE)
    image.putdata([value for row in rows for value in row])
    image.save(path)


def write_rgb_png(path, pixels):
    Image.fromarray(np.asarray(pixels, dtype=np.uint8), mode="RGB").save(path)


def make_fake_torch():
    calls = {"pad": [], "interpolate": [], "to": []}

    class FakeTensor:
        def __init__(self, array, device="cpu"):
            self.arr = np.asarray(array)
            self.device = device

        @property
        def shape(self):
            return self.arr.shape

        def unsqueeze(self, dim):
            return FakeTensor(np.expand_dims(self.arr, axis=dim), self.device)

        def to(self, device):
            calls["to"].append(device)
            return FakeTensor(self.arr, device)

        def cpu(self):
            return FakeTensor(self.arr, "cpu")

        def numpy(self):
            return self.arr

        def __getitem__(self, key):
            return FakeTensor(self.arr[key], self.device)

    def from_numpy(array):
        return FakeTensor(np.array(array, copy=True))

    def cat(tensors, dim=0):
        device = tensors[0].device if tensors else "cpu"
        return FakeTensor(
            np.concatenate([tensor.arr for tensor in tensors], axis=dim), device
        )

    class Functional:
        @staticmethod
        def pad(tensor, pad, mode="constant", value=0):
            calls["pad"].append((tuple(pad), mode, value, tensor.shape))
            if mode != "constant":
                raise AssertionError(f"unexpected pad mode: {mode}")
            left, right, top, bottom = pad
            padded = np.pad(
                tensor.arr,
                ((0, 0), (0, 0), (top, bottom), (left, right)),
                mode="constant",
                constant_values=value,
            )
            return FakeTensor(padded, tensor.device)

        @staticmethod
        def interpolate(tensor, size=None, mode=None, align_corners=None):
            calls["interpolate"].append(
                {
                    "input_shape": tensor.shape,
                    "size": tuple(size),
                    "mode": mode,
                    "align_corners": align_corners,
                }
            )
            target_h, target_w = size
            src_h, src_w = tensor.shape[-2:]
            if target_h % src_h or target_w % src_w:
                raise AssertionError("fake interpolate only supports integer upscales")
            resized = np.repeat(
                np.repeat(tensor.arr, target_h // src_h, axis=-2),
                target_w // src_w,
                axis=-1,
            )
            return FakeTensor(resized, tensor.device)

    fake_torch = types.ModuleType("torch")
    fake_torch.__path__ = []
    fake_torch.float32 = np.float32
    fake_torch.from_numpy = from_numpy
    fake_torch.cat = cat
    fake_torch.Tensor = FakeTensor

    fake_nn = types.ModuleType("torch.nn")
    fake_nn.__path__ = []
    fake_functional = types.ModuleType("torch.nn.functional")
    fake_functional.pad = Functional.pad
    fake_functional.interpolate = Functional.interpolate
    fake_nn.functional = fake_functional
    fake_torch.nn = fake_nn

    modules = {
        "torch": fake_torch,
        "torch.nn": fake_nn,
        "torch.nn.functional": fake_functional,
    }
    return modules, calls


def fake_batch_resize(mask_records, device="cpu"):
    results = {}
    hd_sizes = {}
    for fname, mask_bytes, orig_size, bg_idx in mask_records:
        w, h = orig_size
        mask = np.frombuffer(mask_bytes, dtype=np.uint8).reshape(h, w)
        upscaled = np.repeat(np.repeat(mask, 4, axis=0), 4, axis=1) * 255
        results[fname] = upscaled.astype(np.uint8)
        hd_sizes[fname] = (w * 4, h * 4)
    return results, hd_sizes


class ScanMaskTest(unittest.TestCase):
    def test_border_zero_and_interior_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "maske.png")
            write_indexed_png(
                path,
                [
                    [0, 0, 0, 0],
                    [0, 1, 1, 0],
                    [0, 1, 1, 0],
                    [0, 0, 0, 0],
                ],
            )
            result = aca.scan_mask("maske.png", tmp)
            self.assertIsNotNone(result)
            fname, mask_bytes, orig_size, bg_idx = result
            self.assertEqual(fname, "maske.png")
            self.assertEqual(bg_idx, 0)
            self.assertEqual(orig_size, (4, 4))
            self.assertEqual(len(mask_bytes), 4 * 4)
            mask = np.frombuffer(mask_bytes, dtype=np.uint8).reshape(4, 4)
            self.assertTrue(np.all(mask[0, :] == 0))
            self.assertTrue(np.all(mask[-1, :] == 0))
            self.assertTrue(np.all(mask[:, 0] == 0))
            self.assertTrue(np.all(mask[:, -1] == 0))
            self.assertTrue(np.all(mask[1:3, 1:3] == 1))

    def test_border_majority_nonzero_is_background(self):
        with tempfile.TemporaryDirectory() as tmp:
            writing = [
                [255, 255, 255, 255],
                [255, 7, 7, 255],
                [255, 7, 7, 255],
                [255, 255, 255, 255],
            ]
            write_indexed_png(os.path.join(tmp, "b.png"), writing)
            result = aca.scan_mask("b.png", tmp)
            self.assertIsNotNone(result)
            _, mask_bytes, orig_size, bg_idx = result
            self.assertEqual(bg_idx, 255)
            self.assertEqual(orig_size, (4, 4))
            mask = np.frombuffer(mask_bytes, dtype=np.uint8).reshape(4, 4)
            self.assertTrue(np.all(mask[0, :] == 0))
            self.assertTrue(np.all(mask[-1, :] == 0))
            self.assertTrue(np.all(mask[:, 0] == 0))
            self.assertTrue(np.all(mask[:, -1] == 0))
            self.assertTrue(np.all(mask[1:3, 1:3] == 1))

    def test_rgb_image_returns_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            Image.new("RGB", (3, 3), (1, 2, 3)).save(os.path.join(tmp, "rgb.png"))
            self.assertIsNone(aca.scan_mask("rgb.png", tmp))

    def test_missing_file_returns_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(aca.scan_mask("fehlt.png", tmp))

    def test_orig_size_is_image_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            image = Image.new("P", (5, 3))
            image.putpalette(PALETTE)
            image.save(os.path.join(tmp, "breit.png"))
            result = aca.scan_mask("breit.png", tmp)
            self.assertIsNotNone(result)
            _, mask_bytes, orig_size, _ = result
            self.assertEqual(orig_size, (5, 3))
            self.assertEqual(len(mask_bytes), 5 * 3)


class CompositeSingleTest(unittest.TestCase):
    def test_same_size_writes_rgba_alpha_matches_and_rgb_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            pixels = np.arange(2 * 2 * 3, dtype=np.uint8).reshape(2, 2, 3)
            write_rgb_png(os.path.join(tmp, "hd.png"), pixels)
            mask = np.array([[0, 255], [128, 255]], dtype=np.uint8)
            result = aca.composite_single(("hd.png", mask, tmp))
            self.assertTrue(result)
            with Image.open(os.path.join(tmp, "hd.png")) as image:
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.size, (2, 2))
                rgba = np.array(image)
            np.testing.assert_array_equal(rgba[:, :, 3], mask)
            np.testing.assert_array_equal(rgba[:, :, :3], pixels)

    def test_mismatched_mask_is_scaled_to_hd_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            pixels = np.full((4, 4, 3), (10, 20, 30), dtype=np.uint8)
            write_rgb_png(os.path.join(tmp, "hd.png"), pixels)
            mask = np.array([[255, 0], [0, 0]], dtype=np.uint8)
            result = aca.composite_single(("hd.png", mask, tmp))
            self.assertTrue(result)
            with Image.open(os.path.join(tmp, "hd.png")) as image:
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.size, (4, 4))
                rgba = np.array(image)
            self.assertEqual(rgba.shape, (4, 4, 4))
            self.assertEqual(rgba[:, :, 3].shape, (4, 4))
            self.assertGreater(np.array(rgba)[0, 0, 3], 0)
            self.assertEqual(rgba[3, 3, 3], 0)
            np.testing.assert_array_equal(rgba[:, :, :3], pixels)

    def test_missing_hd_file_returns_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            mask = np.zeros((2, 2), dtype=np.uint8)
            self.assertFalse(aca.composite_single(("fehlt.png", mask, tmp)))
            self.assertFalse(os.path.exists(os.path.join(tmp, "fehlt.png")))

    def test_corrupt_hd_file_returns_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            hd_path = os.path.join(tmp, "kaputt.png")
            with open(hd_path, "wb") as handle:
                handle.write(b"das ist kein bild")
            mask = np.zeros((2, 2), dtype=np.uint8)
            self.assertFalse(aca.composite_single(("kaputt.png", mask, tmp)))
            with open(hd_path, "rb") as handle:
                self.assertEqual(handle.read(), b"das ist kein bild")


class BatchResizeMasksTest(unittest.TestCase):
    def test_empty_records_return_two_empty_dicts(self):
        modules, calls = make_fake_torch()
        with mock.patch.dict(sys.modules, modules):
            results, hd_sizes = aca.batch_resize_masks([], device="cpu")
        self.assertEqual(results, {})
        self.assertEqual(hd_sizes, {})
        self.assertEqual(calls["pad"], [])
        self.assertEqual(calls["interpolate"], [])

    def test_pads_to_max_size_and_returns_4x_sizes(self):
        modules, calls = make_fake_torch()
        small_mask = np.ones((3, 2), dtype=np.uint8)
        wide_mask = np.array(
            [[0, 0, 0, 0], [0, 1, 1, 0]], dtype=np.uint8
        )
        records = [
            ("klein.png", small_mask.tobytes(), (2, 3), 0),
            ("breit.png", wide_mask.tobytes(), (4, 2), 0),
        ]
        with mock.patch.dict(sys.modules, modules):
            results, hd_sizes = aca.batch_resize_masks(records, device="cpu")

        self.assertEqual(set(results), {"klein.png", "breit.png"})
        self.assertEqual(hd_sizes["klein.png"], (8, 12))
        self.assertEqual(hd_sizes["breit.png"], (16, 8))
        self.assertEqual(results["klein.png"].shape, (12, 8))
        self.assertEqual(results["breit.png"].shape, (8, 16))
        self.assertTrue(np.all(results["klein.png"] == 255))
        self.assertEqual(int(results["breit.png"][4, 4]), 255)
        self.assertEqual(int(results["breit.png"][4, 11]), 255)
        self.assertEqual(int(results["breit.png"][4, 0]), 0)
        self.assertEqual(int(results["breit.png"][7, 15]), 0)

        self.assertEqual(len(calls["pad"]), 2)
        self.assertEqual(calls["pad"][0][0], (0, 2, 0, 0))
        self.assertEqual(calls["pad"][1][0], (0, 0, 0, 1))
        self.assertEqual(len(calls["interpolate"]), 1)
        self.assertEqual(calls["interpolate"][0]["input_shape"], (2, 1, 3, 4))
        self.assertEqual(calls["interpolate"][0]["size"], (12, 16))
        self.assertEqual(calls["interpolate"][0]["mode"], "bilinear")
        self.assertIs(calls["interpolate"][0]["align_corners"], False)
        self.assertEqual(calls["to"], ["cpu"])

    def test_forwards_device_to_batched_tensor(self):
        modules, calls = make_fake_torch()
        mask = np.zeros((2, 2), dtype=np.uint8)
        records = [("a.png", mask.tobytes(), (2, 2), 0)]
        with mock.patch.dict(sys.modules, modules):
            _, hd_sizes = aca.batch_resize_masks(records, device="cuda")
        self.assertEqual(hd_sizes, {"a.png": (8, 8)})
        self.assertEqual(calls["to"], ["cuda"])


class MainTest(unittest.TestCase):
    def test_composites_png_and_prints_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "src")
            hd_dir = os.path.join(tmp, "hd")
            os.makedirs(src_dir)
            os.makedirs(hd_dir)
            write_indexed_png(
                os.path.join(src_dir, "kostuem.png"),
                [
                    [0, 0, 0, 0, 0],
                    [0, 0, 0, 0, 0],
                    [0, 0, 1, 0, 0],
                    [0, 0, 0, 0, 0],
                    [0, 0, 0, 0, 0],
                ],
            )
            hd_pixels = np.full((20, 20, 3), (7, 8, 9), dtype=np.uint8)
            write_rgb_png(os.path.join(hd_dir, "kostuem.png"), hd_pixels)
            out = io.StringIO()
            err = io.StringIO()
            with mock.patch.object(aca, "SRC", src_dir), \
                    mock.patch.object(aca, "HD", hd_dir), \
                    mock.patch.object(
                        aca, "batch_resize_masks", side_effect=fake_batch_resize
                    ), \
                    mock.patch.object(
                        sys,
                        "argv",
                        ["add_costume_alpha.py", "--workers", "1", "--no-gpu"],
                    ), \
                    contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(err):
                aca.main()
            text = out.getvalue()
            self.assertIn("Device: cpu", text)
            self.assertIn("Costumes: 1/1 alpha masks applied", text)
            with Image.open(os.path.join(hd_dir, "kostuem.png")) as image:
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.size, (20, 20))
                rgba = np.array(image)
            self.assertEqual(int(rgba[0, 0, 3]), 0)
            self.assertEqual(int(rgba[10, 10, 3]), 255)
            self.assertEqual(int(rgba[8, 8, 3]), 255)
            np.testing.assert_array_equal(rgba[:, :, :3], hd_pixels)

    def test_missing_source_prints_message_without_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "kein_src")
            hd_dir = os.path.join(tmp, "hd")
            out = io.StringIO()
            with mock.patch.object(aca, "SRC", missing), \
                    mock.patch.object(aca, "HD", hd_dir), \
                    mock.patch.object(sys, "argv", ["add_costume_alpha.py"]), \
                    contextlib.redirect_stdout(out):
                result = aca.main()
            self.assertIsNone(result)
            self.assertIn(f"Source not found: {missing}", out.getvalue())
            self.assertNotIn("Traceback", out.getvalue())
            self.assertFalse(os.path.exists(hd_dir))

    def test_no_gpu_forces_cpu_device(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "src")
            hd_dir = os.path.join(tmp, "hd")
            os.makedirs(src_dir)
            out = io.StringIO()
            err = io.StringIO()
            with mock.patch.object(aca, "SRC", src_dir), \
                    mock.patch.object(aca, "HD", hd_dir), \
                    mock.patch.object(
                        aca, "batch_resize_masks", return_value=({}, {})
                    ) as resize, \
                    mock.patch.object(
                        sys,
                        "argv",
                        [
                            "add_costume_alpha.py",
                            "--device",
                            "cuda",
                            "--no-gpu",
                            "--workers",
                            "1",
                        ],
                    ), \
                    contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(err):
                aca.main()
            text = out.getvalue()
            self.assertIn("Device: cpu", text)
            self.assertNotIn("Device: cuda", text)
            self.assertIn("Costumes: 0/0 alpha masks applied", text)
            resize.assert_called_once_with([], device="cpu")


if __name__ == "__main__":
    unittest.main()
