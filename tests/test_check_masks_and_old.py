#!/usr/bin/env python3
"""Selbsttests fuer harness/check_masks_and_old.py.

Aufruf:  ./venv/bin/python3 tests/test_check_masks_and_old.py
Braucht PIL und numpy aus dem Repo-venv. Die echten HD-Ordner und /tmp werden nie gelesen.
"""
import contextlib
import glob as glob_module
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
HARNESS = ROOT / "harness" / "check_masks_and_old.py"


def load_module():
    spec = importlib.util.spec_from_file_location("check_masks_and_old", HARNESS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mod = load_module()


def save_rgb(path, pixels):
    width = len(pixels[0])
    height = len(pixels)
    image = Image.new("RGB", (width, height))
    for y, row in enumerate(pixels):
        for x, pixel in enumerate(row):
            image.putpixel((x, y), pixel)
    image.save(path)
    return path


def save_with_one_pixel(tmp, color, name):
    pixels = [[(0, 0, 0) for _ in range(4)] for _ in range(2)]
    pixels[0][0] = color
    return save_rgb(tmp / name, pixels)


def save_half_magenta(tmp, name):
    pixels = [[(255, 0, 255) if x < 2 else (0, 0, 0) for x in range(4)]
              for _ in range(2)]
    return save_rgb(tmp / name, pixels)


def save_magenta_png(path, size=(4, 2)):
    Image.new("RGB", size, (255, 0, 255)).save(path)
    return path


def save_black_png(path, size=(4, 2)):
    Image.new("RGB", size, (0, 0, 0)).save(path)
    return path


class MagentaShareTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_all_magenta_4x2_returns_100_and_size(self):
        share, size = mod.magenta_share(save_magenta_png(self.tmp / "voll.png"))
        self.assertEqual(share, 100.0)
        self.assertEqual(size, (4, 2))

    def test_all_black_returns_0(self):
        share, size = mod.magenta_share(save_black_png(self.tmp / "schwarz.png"))
        self.assertEqual(share, 0.0)
        self.assertEqual(size, (4, 2))

    def test_pixel_201_79_201_counts(self):
        path = save_with_one_pixel(self.tmp, (201, 79, 201), "grenze_oben.png")
        share, size = mod.magenta_share(path)
        self.assertAlmostEqual(share, 12.5)
        self.assertEqual(size, (4, 2))

    def test_pixel_200_0_255_does_not_count(self):
        path = save_with_one_pixel(self.tmp, (200, 0, 255), "rot_200.png")
        share, _ = mod.magenta_share(path)
        self.assertEqual(share, 0.0)

    def test_pixel_255_0_200_does_not_count(self):
        path = save_with_one_pixel(self.tmp, (255, 0, 200), "blau_200.png")
        share, _ = mod.magenta_share(path)
        self.assertEqual(share, 0.0)

    def test_pixel_255_0_201_counts(self):
        path = save_with_one_pixel(self.tmp, (255, 0, 201), "blau_201.png")
        share, _ = mod.magenta_share(path)
        self.assertAlmostEqual(share, 12.5)

    def test_pixel_255_80_255_does_not_count(self):
        path = save_with_one_pixel(self.tmp, (255, 80, 255), "gruen_80.png")
        share, _ = mod.magenta_share(path)
        self.assertEqual(share, 0.0)

    def test_pixel_255_0_255_counts(self):
        path = save_with_one_pixel(self.tmp, (255, 0, 255), "genau.png")
        share, _ = mod.magenta_share(path)
        self.assertAlmostEqual(share, 12.5)

    def test_rgba_alpha_does_not_change_share(self):
        rgb_path = save_half_magenta(self.tmp, "rgb.png")
        rgba_path = self.tmp / "rgba.png"
        image = Image.new("RGBA", (4, 2), (0, 0, 0, 255))
        for x in range(2):
            image.putpixel((x, 0), (255, 0, 255, 0))
            image.putpixel((x, 1), (255, 0, 255, 200))
        image.save(rgba_path)
        rgb_share, rgb_size = mod.magenta_share(rgb_path)
        rgba_share, rgba_size = mod.magenta_share(rgba_path)
        self.assertEqual(rgb_share, 50.0)
        self.assertEqual(rgba_share, rgb_share)
        self.assertEqual(rgba_size, rgb_size)

    def test_palette_mode_matches_rgb_share(self):
        rgb_path = save_half_magenta(self.tmp, "rgb_vorlage.png")
        palette_path = self.tmp / "palette.png"
        palette = [0, 0, 0, 255, 0, 255] + [0] * 762
        image = Image.new("P", (4, 2))
        image.putpalette(palette)
        for y in range(2):
            for x in range(4):
                image.putpixel((x, y), 1 if x < 2 else 0)
        image.save(palette_path)
        rgb_share, _ = mod.magenta_share(rgb_path)
        pal_share, pal_size = mod.magenta_share(palette_path)
        self.assertEqual(pal_share, rgb_share)
        self.assertEqual(pal_size, (4, 2))


class MainTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        (self.tmp / "objects_layers").mkdir()
        (self.tmp / "objects").mkdir()
        self._hd_patch = mock.patch.object(mod, "HD", str(self.tmp))
        self._hd_patch.start()

    def tearDown(self):
        self._hd_patch.stop()
        self._tmp.cleanup()

    def run_main(self, fake_glob=None):
        real_glob = glob_module.glob
        if fake_glob is None:
            def fake_glob(pattern, *args, **kwargs):
                if pattern.startswith("/tmp/hd_fg/") or pattern.startswith("/tmp/hd_scan/"):
                    return []
                return real_glob(pattern, *args, **kwargs)
        stdout = io.StringIO()
        with mock.patch.object(mod.glob, "glob", side_effect=fake_glob):
            with contextlib.redirect_stdout(stdout):
                rc = mod.main()
        return rc, stdout.getvalue()

    def test_two_folders_with_50_percent_magenta_each(self):
        save_half_magenta(self.tmp / "objects_layers", "zwei.png")
        save_half_magenta(self.tmp / "objects", "eins.png")
        rc, out = self.run_main()
        self.assertIsNone(rc)
        line = "1 von 1 geprueft, 1 mit ueber 2% Magenta"
        self.assertEqual(out.count(line), 2)
        self.assertIn("schlimmster Fall: eins.png 50.0% 4x2", out)
        self.assertIn("schlimmster Fall: zwei.png 50.0% 4x2", out)

    def test_2x2_all_magenta_is_100_percent(self):
        save_magenta_png(self.tmp / "objects" / "klein.png", size=(2, 2))
        _, out = self.run_main()
        self.assertIn(
            "objects         1 von 1 geprueft, 1 mit ueber 2% Magenta", out
        )
        self.assertIn("schlimmster Fall: klein.png 100.0% 2x2", out)

    def test_threshold_not_exceeded_gives_no_worst_line(self):
        pixels = [[(0, 0, 0) for _ in range(10)] for _ in range(10)]
        pixels[0][0] = (255, 0, 255)
        save_rgb(self.tmp / "objects" / "sparse.png", pixels)
        _, out = self.run_main()
        self.assertIn("1 von 1 geprueft, 0 mit ueber 2% Magenta", out)
        self.assertNotIn("schlimmster Fall", out)

    def test_missing_folders_print_keine_dateien_twice(self):
        rc, out = self.run_main()
        self.assertIsNone(rc)
        self.assertEqual(out.count("keine Dateien"), 2)
        self.assertIn("objects_layers  keine Dateien", out)
        self.assertIn("objects         keine Dateien", out)

    def test_corrupt_png_prints_error_and_continues(self):
        (self.tmp / "objects" / "x.png").write_bytes(b"kein png")
        rc, out = self.run_main()
        self.assertIsNone(rc)
        self.assertIn("  Fehler bei x.png:", out)
        self.assertIn("1 von 1 geprueft, 0 mit ueber 2% Magenta", out)
        self.assertNotIn("schlimmster Fall", out)

    def test_240_files_sample_every_second_120_of_240(self):
        for i in range(240):
            save_black_png(self.tmp / "objects" / ("f%03d.png" % i))
        _, out = self.run_main()
        self.assertIn("120 von 240 geprueft, 0 mit ueber 2% Magenta", out)

    def test_121_files_step_one_checks_all_121(self):
        for i in range(121):
            save_black_png(self.tmp / "objects" / ("f%03d.png" % i))
        _, out = self.run_main()
        self.assertIn("121 von 121 geprueft, 0 mit ueber 2% Magenta", out)

    def test_120_files_checks_all_120(self):
        for i in range(120):
            save_black_png(self.tmp / "objects" / ("f%03d.png" % i))
        _, out = self.run_main()
        self.assertIn("120 von 120 geprueft, 0 mit ueber 2% Magenta", out)

    def test_point6_prints_zero_for_rooms_16_and_20(self):
        rc, out = self.run_main()
        self.assertIsNone(rc)
        self.assertIn("Raum 16: 0 Bilder gefunden", out)
        self.assertIn("Raum 20: 0 Bilder gefunden", out)

    def test_point6_prints_middle_picture_of_fake_found_list(self):
        found = [
            "/tmp/hd_fg/raum16_a.ppm",
            "/tmp/hd_fg/raum16_b.ppm",
            "/tmp/hd_fg/raum16_c.ppm",
            "/tmp/hd_fg/raum16_d.ppm",
            "/tmp/hd_fg/raum16_e.ppm",
        ]
        real_glob = glob_module.glob

        def fake_glob(pattern, *args, **kwargs):
            if pattern == "/tmp/hd_fg/raum16_*.ppm":
                return list(found)
            if pattern == "/tmp/hd_fg/raum20_*.ppm":
                return []
            if pattern.startswith("/tmp/hd_scan/"):
                return []
            return real_glob(pattern, *args, **kwargs)

        _, out = self.run_main(fake_glob)
        self.assertIn("Raum 16: 5 Bilder gefunden", out)
        self.assertIn("Raum 20: 0 Bilder gefunden", out)
        self.assertIn("      /tmp/hd_fg/raum16_c.ppm", out)


if __name__ == "__main__":
    unittest.main()
