#!/usr/bin/env python3
import contextlib
import glob
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARNESS = os.path.join(ROOT, "harness")
if HARNESS not in sys.path:
    sys.path.insert(0, HARNESS)

import sd_video  # noqa: E402

SIZE = (32, 16)


def write_images(folder, names):
    os.makedirs(folder, exist_ok=True)
    for name in names:
        Image.new("RGB", SIZE, (10, 20, 30)).save(os.path.join(folder, name))


class SdVideoTest(unittest.TestCase):
    def setUp(self):
        self._dirs = []

    def tearDown(self):
        for p in self._dirs:
            if os.path.exists(p):
                import shutil
                shutil.rmtree(p, ignore_errors=True)

    def mktemp(self):
        d = tempfile.mkdtemp(prefix="test_sd_video_")
        self._dirs.append(d)
        return d

    def make_dirs(self):
        base = self.mktemp()
        hd = os.path.join(base, "hd")
        sd = os.path.join(base, "sd")
        out = os.path.join(base, "out")
        return hd, sd, out

    def run_main(self, argv, best_shift=None, compare_pair=None):
        buf = io.StringIO()
        if best_shift is None:
            best_shift = lambda a, b: (0, 0, 2.0)
        if compare_pair is None:
            def compare_pair(sd_path, hd_path, outdir, name):
                Image.new("RGB", (80, 40), (10, 20, 30)).save(
                    os.path.join(outdir, f"{name}_sd_ab.png"))
                Image.new("RGB", (40, 20), (40, 50, 60)).save(
                    os.path.join(outdir, f"{name}_sd_mark.png"))
        with mock.patch.object(sd_video.sys, "argv", argv), \
                mock.patch.object(sd_video, "best_shift", side_effect=best_shift), \
                mock.patch.object(sd_video, "compare_pair", side_effect=compare_pair) as cp, \
                contextlib.redirect_stdout(buf):
            rc = sd_video.main()
        return rc, buf.getvalue(), cp

    def test_frame_no_h_praefix(self):
        self.assertEqual(sd_video.frame_no("h00030.ppm"), 30)

    def test_frame_no_mit_pfad(self):
        self.assertEqual(sd_video.frame_no("/tmp/hd/h12.ppm"), 12)

    def test_frame_no_ohne_nummer(self):
        self.assertEqual(sd_video.frame_no("x.ppm"), -1)

    def test_frame_no_name_mit_raum(self):
        self.assertEqual(sd_video.frame_no("raum41_h7.ppm"), 7)

    def test_main_zu_wenige_argumente(self):
        rc, out, _ = self.run_main(["sd_video.py"])
        self.assertEqual(rc, 1)
        self.assertIn("Aufruf: python3 harness/sd_video.py", out)

    def test_main_leerer_hd_ordner(self):
        hd, sd, out = self.make_dirs()
        write_images(sd, ["a.png"])
        os.makedirs(hd)
        rc, text, _ = self.run_main(["sd_video.py", hd, sd, out])
        self.assertEqual(rc, 1)
        self.assertIn("keine Bilder", text)

    def test_main_leerer_sd_ordner(self):
        hd, sd, out = self.make_dirs()
        write_images(hd, ["h00001.ppm"])
        os.makedirs(sd)
        rc, text, _ = self.run_main(["sd_video.py", hd, sd, out])
        self.assertEqual(rc, 1)
        self.assertIn("keine Bilder", text)

    def test_main_schreibt_f00000_mit_breite_1200(self):
        hd, sd, out = self.make_dirs()
        write_images(hd, ["h00001.ppm"])
        write_images(sd, ["s00001.png"])
        rc, text, cp = self.run_main(["sd_video.py", hd, sd, out])
        self.assertEqual(rc, 0)
        self.assertEqual(cp.call_count, 1)
        self.assertIn("1 Videobilder", text)
        f0 = os.path.join(out, "f00000.png")
        self.assertTrue(os.path.isfile(f0))
        with Image.open(f0) as img:
            self.assertEqual(img.size[0], 1200)

    def test_main_bricht_nach_14_bildern_ab(self):
        hd, sd, out = self.make_dirs()
        write_images(hd, [f"h{i:05d}.ppm" for i in range(1, 16)])
        write_images(sd, ["s00001.png"])
        rc, text, cp = self.run_main(["sd_video.py", hd, sd, out])
        self.assertEqual(rc, 0)
        self.assertEqual(cp.call_count, 14)
        self.assertIn("14 Videobilder", text)
        names = sorted(os.path.basename(p) for p in glob.glob(os.path.join(out, "f*.png")))
        self.assertEqual(names, [f"f{i:05d}.png" for i in range(14)])

    def test_main_schwelle_verhindert_compare_pair(self):
        hd, sd, out = self.make_dirs()
        write_images(hd, ["h00001.ppm", "h00002.ppm"])
        write_images(sd, ["s00001.png", "s00002.ppm"])
        rc, text, cp = self.run_main(
            ["sd_video.py", hd, sd, out],
            best_shift=lambda a, b: (0, 0, 1.0),
        )
        self.assertEqual(rc, 0)
        cp.assert_not_called()
        self.assertIn("0 Videobilder", text)
        self.assertEqual(glob.glob(os.path.join(out, "f*.png")), [])

    def test_main_entfernt_alte_f_pngs(self):
        hd, sd, out = self.make_dirs()
        write_images(hd, ["h00001.ppm"])
        write_images(sd, ["s00001.png"])
        os.makedirs(out)
        Image.new("RGB", SIZE).save(os.path.join(out, "f00000.png"))
        Image.new("RGB", SIZE).save(os.path.join(out, "f00001.png"))
        rc, text, cp = self.run_main(
            ["sd_video.py", hd, sd, out],
            best_shift=lambda a, b: (0, 0, 1.0),
        )
        self.assertEqual(rc, 0)
        self.assertIn("0 Videobilder", text)
        self.assertFalse(os.path.exists(os.path.join(out, "f00000.png")))
        self.assertFalse(os.path.exists(os.path.join(out, "f00001.png")))

    def test_main_entfernt_temp_ordner(self):
        hd, sd, out = self.make_dirs()
        write_images(hd, ["h00001.ppm"])
        write_images(sd, ["s00001.png"])
        seen = []

        def compare_pair(sd_path, hd_path, tmpdir, name):
            seen.append(tmpdir)
            Image.new("RGB", (80, 40), (10, 20, 30)).save(
                os.path.join(tmpdir, f"{name}_sd_ab.png"))
            Image.new("RGB", (40, 20), (40, 50, 60)).save(
                os.path.join(tmpdir, f"{name}_sd_mark.png"))

        rc, text, cp = self.run_main(
            ["sd_video.py", hd, sd, out], compare_pair=compare_pair)
        self.assertEqual(rc, 0)
        self.assertEqual(cp.call_count, 1)
        self.assertTrue(seen)
        self.assertFalse(os.path.exists(seen[0]))


if __name__ == "__main__":
    unittest.main()
