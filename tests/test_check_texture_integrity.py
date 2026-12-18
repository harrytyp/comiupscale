#!/usr/bin/env python3
"""Tests fuer scripts/check_texture_integrity.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_check_texture_integrity.py
"""
import contextlib
import io
import os
import struct
import sys
import tempfile
import unittest
import zlib
from unittest import mock

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import check_texture_integrity as mod  # noqa: E402

SCRATCH = "/opt/data/cache/scratch"


class CheckTextureIntegrityTest(unittest.TestCase):
    def setUp(self):
        if os.path.isdir(SCRATCH):
            self._tmp = tempfile.TemporaryDirectory(dir=SCRATCH)
        else:
            self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = self._tmp.name

    def make_dir(self, name="ordner"):
        path = os.path.join(self.tmp, name)
        os.makedirs(path, exist_ok=True)
        return path

    def write_png(self, directory, name, size=(2, 2), color=(1, 2, 3)):
        path = os.path.join(directory, name)
        Image.new("RGB", size, color).save(path, "PNG")
        return path

    def write_bytes(self, directory, name, data):
        path = os.path.join(directory, name)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def make_png_with_truncated_idat(self):
        buf = io.BytesIO()
        Image.new("RGB", (16, 16), (1, 2, 3)).save(buf, "PNG")
        data = buf.getvalue()
        sig = data[:8]
        rest = data[8:]
        chunks = []
        i = 0
        while i < len(rest):
            length = struct.unpack(">I", rest[i : i + 4])[0]
            ctype = rest[i + 4 : i + 8]
            payload = rest[i + 8 : i + 8 + length]
            i += 12 + length
            chunks.append((ctype, payload))
        out = [sig]
        for ctype, payload in chunks:
            if ctype == b"IDAT":
                payload = payload[: max(1, len(payload) // 3)]
            out.append(struct.pack(">I", len(payload)))
            out.append(ctype)
            out.append(payload)
            out.append(struct.pack(">I", zlib.crc32(ctype + payload) & 0xFFFFFFFF))
        return b"".join(out)

    def run_main(self, args):
        out = io.StringIO()
        with mock.patch.object(
            sys, "argv", ["check_texture_integrity.py"] + list(args)
        ):
            with contextlib.redirect_stdout(out):
                with self.assertRaises(SystemExit) as cm:
                    mod.main()
        return cm.exception.code, out.getvalue()

    def test_two_valid_pngs_exit_zero(self):
        d = self.make_dir()
        self.write_png(d, "a.png")
        self.write_png(d, "b.png")
        code, out = self.run_main([d])
        self.assertEqual(code, 0)
        self.assertIn("geprueft: 2 Dateien | kaputt: 0", out)

    def test_corrupt_png_exit_one_and_kaputt(self):
        d = self.make_dir()
        self.write_bytes(d, "x.png", b"not a png")
        code, out = self.run_main([d])
        self.assertEqual(code, 1)
        self.assertIn("geprueft: 1 Dateien | kaputt: 1", out)
        self.assertIn("KAPUTT", out)
        self.assertIn("x.png", out)

    def test_truncated_idat_passes_verify_but_fails_load_exit_one(self):
        d = self.make_dir()
        data = self.make_png_with_truncated_idat()
        path = self.write_bytes(d, "cut.png", data)
        with Image.open(path) as im:
            im.verify()
        with self.assertRaises(Exception):
            with Image.open(path) as im:
                im.load()
        code, out = self.run_main([d])
        self.assertEqual(code, 1)
        self.assertIn("geprueft: 1 Dateien | kaputt: 1", out)
        self.assertIn("KAPUTT", out)
        self.assertIn("cut.png", out)

    def test_non_png_files_not_counted(self):
        d = self.make_dir()
        self.write_png(d, "a.png")
        self.write_bytes(d, "a.txt", b"text")
        self.write_bytes(d, "a.json", b"{}")
        code, out = self.run_main([d])
        self.assertEqual(code, 0)
        self.assertIn("geprueft: 1 Dateien | kaputt: 0", out)

    def test_uppercase_PNG_not_counted(self):
        d = self.make_dir()
        self.write_png(d, "A.PNG")
        code, out = self.run_main([d])
        self.assertEqual(code, 0)
        self.assertIn("geprueft: 0 Dateien | kaputt: 0", out)

    def test_subdirectory_named_sub_png_counted_as_broken(self):
        d = self.make_dir()
        os.mkdir(os.path.join(d, "sub.png"))
        code, out = self.run_main([d])
        self.assertEqual(code, 1)
        self.assertIn("geprueft: 1 Dateien | kaputt: 1", out)
        self.assertIn("KAPUTT", out)
        self.assertIn("sub.png", out)

    def test_missing_folder_reports_fehlt_exit_zero(self):
        missing = os.path.join(self.tmp, "gibt_es_nicht")
        code, out = self.run_main([missing])
        self.assertEqual(code, 0)
        self.assertIn("fehlt:", out)
        self.assertIn(missing, out)
        self.assertIn("geprueft: 0 Dateien | kaputt: 0", out)

    def test_two_folders_sum_and_bad_in_one_exit_one(self):
        d1 = self.make_dir("eins")
        d2 = self.make_dir("zwei")
        self.write_png(d1, "a.png")
        self.write_png(d1, "b.png")
        self.write_png(d2, "c.png")
        self.write_bytes(d2, "bad.png", b"kaputt")
        code, out = self.run_main([d1, d2])
        self.assertEqual(code, 1)
        self.assertIn("geprueft: 4 Dateien | kaputt: 1", out)
        self.assertIn("bad.png", out)

    def test_no_args_zero_exit_zero(self):
        code, out = self.run_main([])
        self.assertEqual(code, 0)
        self.assertIn("geprueft: 0 Dateien | kaputt: 0", out)

    def test_nested_subfolder_png_not_recursed(self):
        d = self.make_dir()
        nested = os.path.join(d, "unter")
        os.mkdir(nested)
        self.write_png(nested, "tief.png")
        code, out = self.run_main([d])
        self.assertEqual(code, 0)
        self.assertIn("geprueft: 0 Dateien | kaputt: 0", out)

    def test_missing_and_valid_folder_combine_exit_zero(self):
        d = self.make_dir()
        self.write_png(d, "a.png")
        missing = os.path.join(self.tmp, "fehlt_ordner")
        code, out = self.run_main([missing, d])
        self.assertEqual(code, 0)
        self.assertIn("fehlt:", out)
        self.assertIn("geprueft: 1 Dateien | kaputt: 0", out)

    def test_mixed_valid_and_bad_png_counts_both(self):
        d = self.make_dir()
        self.write_png(d, "ok.png")
        self.write_bytes(d, "bad1.png", b"x")
        self.write_bytes(d, "bad2.png", b"y")
        code, out = self.run_main([d])
        self.assertEqual(code, 1)
        self.assertIn("geprueft: 3 Dateien | kaputt: 2", out)
        self.assertIn("bad1.png", out)
        self.assertIn("bad2.png", out)


if __name__ == "__main__":
    unittest.main()
