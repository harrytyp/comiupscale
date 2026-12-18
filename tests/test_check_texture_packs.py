#!/usr/bin/env python3
"""Tests fuer scripts/check_texture_packs.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_check_texture_packs.py
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import check_texture_packs as mod  # noqa: E402

SCRATCH = "/opt/data/cache/scratch"


class CheckTexturePacksTest(unittest.TestCase):
    def setUp(self):
        if os.path.isdir(SCRATCH):
            self._tmp = tempfile.TemporaryDirectory(dir=SCRATCH)
        else:
            self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = self._tmp.name
        self.release = os.path.join(self.tmp, "release")
        os.makedirs(self.release)
        self.hd = os.path.join(self.release, "linux", "hd")
        os.makedirs(self.hd)

        self._root_patch = mock.patch.object(mod, "ROOT", self.tmp)
        self._hd_patch = mock.patch.object(mod, "HD", self.hd)
        self._root_patch.start()
        self._hd_patch.start()
        self.addCleanup(self._root_patch.stop)
        self.addCleanup(self._hd_patch.stop)

    def write_hd(self, relpath, data=b"x"):
        path = os.path.join(self.hd, *relpath.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def write_pack(self, filename, entries=(), directories=()):
        path = os.path.join(self.release, filename)
        with zipfile.ZipFile(path, "w") as z:
            for directory in directories:
                z.writestr(directory, b"")
            for entry in entries:
                z.writestr(entry, b"data")
        return path

    def run_main(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = mod.main()
        return code, out.getvalue()

    def test_complete_case_two_files_once_each_in_two_packs_returns_zero(self):
        self.write_hd("backgrounds/a.png")
        self.write_hd("objects/b.png")
        self.write_pack("hd_assets_part1.zip", ["hd/backgrounds/a.png"])
        self.write_pack("hd_assets_part2.zip", ["objects/b.png"])
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("fehlt: 0, doppelt: 0, fremd: 0", out)

    def test_file_missing_from_all_packs_returns_one(self):
        self.write_hd("backgrounds/a.png")
        self.write_hd("objects/b.png")
        self.write_pack("hd_assets_part1.zip", ["hd/backgrounds/a.png"])
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("fehlt: 1, doppelt: 0, fremd: 0", out)
        self.assertIn("fehlt: objects/b.png", out)

    def test_same_file_in_two_packs_is_duplicate_returns_one(self):
        self.write_hd("backgrounds/a.png")
        self.write_pack("hd_assets_part1.zip", ["hd/backgrounds/a.png"])
        self.write_pack("hd_assets_part2.zip", ["hd/backgrounds/a.png"])
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("fehlt: 0, doppelt: 1, fremd: 0", out)
        self.assertIn("doppelt: backgrounds/a.png", out)

    def test_pack_entry_without_hd_file_is_foreign_returns_one(self):
        self.write_hd("backgrounds/a.png")
        self.write_pack(
            "hd_assets_part1.zip",
            ["hd/backgrounds/a.png", "hd/x/y.png"],
        )
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("fehlt: 0, doppelt: 0, fremd: 1", out)
        self.assertIn("fremd: x/y.png", out)

    def test_hd_prefix_is_normalized_returns_zero(self):
        self.write_hd("backgrounds/a.png")
        self.write_pack("hd_assets_part1.zip", ["hd/backgrounds/a.png"])
        code, _out = self.run_main()
        self.assertEqual(code, 0)

    def test_dot_slash_prefix_is_normalized_returns_zero(self):
        self.write_hd("backgrounds/a.png")
        self.write_pack("hd_assets_part1.zip", ["./backgrounds/a.png"])
        code, _out = self.run_main()
        self.assertEqual(code, 0)

    def test_directory_entry_in_pack_is_ignored_returns_zero(self):
        self.write_hd("backgrounds/a.png")
        self.write_pack(
            "hd_assets_part1.zip",
            ["hd/backgrounds/a.png"],
            directories=["hd/backgrounds/"],
        )
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("fehlt: 0, doppelt: 0, fremd: 0", out)

    def test_empty_hd_folder_with_empty_pack_returns_zero(self):
        self.write_pack("hd_assets_part1.zip")
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("HD-Dateien: 0", out)

    def test_missing_hd_folder_returns_two(self):
        os.rmdir(self.hd)
        code, out = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("kein HD-Ordner", out)

    def test_no_packs_returns_two(self):
        self.write_hd("backgrounds/a.png")
        code, out = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("keine Packs gefunden", out)

    def test_nested_subdirectories_use_forward_slash_names_returns_zero(self):
        self.write_hd("objects/rooms/room1/state.txt")
        self.write_pack(
            "hd_assets_part1.zip",
            ["hd/objects/rooms/room1/state.txt"],
        )
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("HD-Dateien: 1", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
