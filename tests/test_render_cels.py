#!/usr/bin/env python3
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

sys.dont_write_bytecode = True

SCRIPTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import render_cels


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def make_chunk(ctype, data):
    crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)


def png_bytes(w, h, ct, rows, idat_split=None):
    raw = b"".join(rows)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, ct, 0, 0, 0)
    compressed = zlib.compress(raw)
    if idat_split is None:
        parts = [compressed]
    else:
        parts = [compressed[:idat_split], compressed[idat_split:]]
    idat = b"".join(make_chunk(b"IDAT", part) for part in parts)
    return (
        PNG_SIGNATURE
        + make_chunk(b"IHDR", ihdr)
        + idat
        + make_chunk(b"IEND", b"")
    )


def write_png(path, w, h, ct, rows, idat_split=None):
    with open(path, "wb") as handle:
        handle.write(png_bytes(w, h, ct, rows, idat_split=idat_split))


class TestReadPng(unittest.TestCase):
    def test_2x2_rgba_returns_dimensions_ct_and_raw_bytes(self):
        rows = [
            b"\x00" + bytes([1, 2, 3, 255, 4, 5, 6, 255]),
            b"\x00" + bytes([7, 8, 9, 255, 10, 11, 12, 128]),
        ]
        raw = b"".join(rows)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "rgba.png")
            write_png(path, 2, 2, 6, rows)
            w, h, ct, result_raw = render_cels.read_png(path)
        self.assertEqual((w, h, ct), (2, 2, 6))
        self.assertEqual(result_raw, raw)

    def test_rgb_ct_2_is_passed_through(self):
        rows = [b"\x00" + bytes([10, 20, 30])]
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "rgb.png")
            write_png(path, 1, 1, 2, rows)
            w, h, ct, raw = render_cels.read_png(path)
        self.assertEqual((w, h, ct), (1, 1, 2))
        self.assertEqual(raw, rows[0])

    def test_two_idat_chunks_are_concatenated(self):
        rows = [
            b"\x00" + bytes([1, 2, 3, 255, 4, 5, 6, 255]),
            b"\x00" + bytes([7, 8, 9, 128, 10, 11, 12, 0]),
        ]
        compressed_size = len(zlib.compress(b"".join(rows)))
        with tempfile.TemporaryDirectory() as tmp:
            single_path = os.path.join(tmp, "single.png")
            split_path = os.path.join(tmp, "split.png")
            write_png(single_path, 2, 2, 6, rows)
            write_png(split_path, 2, 2, 6, rows, idat_split=compressed_size // 2)
            single = render_cels.read_png(single_path)
            split = render_cels.read_png(split_path)
        self.assertEqual(split, single)
        self.assertEqual(split[3], b"".join(rows))


class TestRenderWithBg(unittest.TestCase):
    def render(self, w, h, ct, rows, bg_color=(64, 64, 64)):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "image.png")
            write_png(path, w, h, ct, rows)
            if bg_color is None:
                return render_cels.render_with_bg(path)
            return render_cels.render_with_bg(path, bg_color=bg_color)

    def test_opaque_rgba_pixel_returns_exact_rgb(self):
        rows = [b"\x00" + bytes([12, 34, 56, 255])]
        w, h, pixels = self.render(1, 1, 6, rows)
        self.assertEqual((w, h), (1, 1))
        self.assertEqual(pixels, [(12, 34, 56)])

    def test_zero_alpha_uses_default_bg_color(self):
        rows = [b"\x00" + bytes([255, 255, 255, 0])]
        _, _, pixels = self.render(1, 1, 6, rows)
        self.assertEqual(pixels, [(64, 64, 64)])

    def test_alpha_128_white_blends_with_default_bg(self):
        rows = [b"\x00" + bytes([255, 255, 255, 128])]
        alpha = 128 / 255.0
        expected = int(255 * alpha + 64 * (1 - alpha))
        _, _, pixels = self.render(1, 1, 6, rows)
        self.assertEqual(pixels, [(expected, expected, expected)])

    def test_rgb_ct_2_returns_values_without_blending(self):
        rows = [b"\x00" + bytes([10, 20, 30])]
        _, _, pixels = self.render(1, 1, 2, rows, bg_color=(1, 2, 3))
        self.assertEqual(pixels, [(10, 20, 30)])

    def test_custom_bg_used_for_transparent_pixel(self):
        rows = [b"\x00" + bytes([255, 255, 255, 0])]
        _, _, pixels = self.render(1, 1, 6, rows, bg_color=(1, 2, 3))
        self.assertEqual(pixels, [(1, 2, 3)])

    def test_pixel_past_raw_data_end_uses_bg_color(self):
        rows = [b"\x00" + bytes([10, 20, 30, 255])]
        _, _, pixels = self.render(2, 1, 6, rows)
        self.assertEqual(pixels, [(10, 20, 30), (64, 64, 64)])

    def test_missing_row_pixels_use_bg_and_length_matches_w_times_h(self):
        rows = [b"\x00" + bytes([10, 20, 30, 255, 40, 50, 60, 255])]
        w, h, pixels = self.render(2, 2, 6, rows)
        self.assertEqual((w, h), (2, 2))
        self.assertEqual(len(pixels), w * h)
        self.assertEqual(pixels, [(10, 20, 30), (40, 50, 60), (64, 64, 64), (64, 64, 64)])


class TestWritePpm(unittest.TestCase):
    def test_write_ppm_header_pixel_bytes_and_return_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "out.ppm")
            result = render_cels.write_ppm(path, 2, 1, [(1, 2, 3), (4, 5, 6)])
            with open(path, "rb") as handle:
                content = handle.read()
        self.assertIsNone(result)
        self.assertEqual(content, b"P6\n2 1\n255\n" + bytes([1, 2, 3, 4, 5, 6]))


class TestImportSideEffect(unittest.TestCase):
    def test_import_does_not_crash_or_create_files(self):
        out_dir = "/opt/data/local/scummvm-build/hd"
        output_paths = [
            os.path.join(out_dir, f"cel{frame}_on_gray.ppm")
            for frame in (22, 105, 188)
        ]
        existed_before = {path: os.path.exists(path) for path in output_paths}
        code = (
            "import sys; "
            f"sys.path.insert(0, {SCRIPTS_DIR!r}); "
            "import render_cels"
        )
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-B", "-c", code],
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(os.listdir(tmp), [])
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = [line for line in result.stdout.splitlines() if line.strip()]
        for line in lines:
            self.assertTrue(line.startswith("cel"), line)
            self.assertTrue(
                "NOT FOUND" in line or "sprite pixels:" in line, line
            )
        for path in output_paths:
            if not existed_before[path]:
                self.assertFalse(os.path.exists(path), path)


if __name__ == "__main__":
    unittest.main()
