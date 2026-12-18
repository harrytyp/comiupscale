#!/usr/bin/env python3
"""Selbsttest fuer scripts/extract_all_raw.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_extract_all_raw.py
Braucht Pillow und numpy.  Es werden keine echten Spieldateien geoeffnet; alle
Bestaende entstehen synthetisch in TemporaryDirectory.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import extract_all_raw as raw  # noqa: E402

PALETTE = bytes(range(256)) * 3  # 768 Bytes = 256 RGB-Eintraege


class FakeGameResource:
    def __init__(self, roots):
        self.roots = roots

    def read_resources(self):
        return self.roots


def make_game(tmp):
    game = os.path.join(tmp, "game")
    os.makedirs(os.path.join(game, "RESOURCE"))
    Path(game, "COMI.LA0").write_bytes(b"")
    return game


def make_root():
    return SimpleNamespace(children=lambda: [])


def make_lflf(gid=9, path="/rooms/room9.lflf"):
    return SimpleNamespace(
        attribs={"gid": gid, "path": path} if gid is not ... else {"path": path},
        children=lambda: [],
    )


class TestMissingGame(unittest.TestCase):
    def test_missing_comi_la0_exits_one_and_prints_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            game = os.path.join(tmp, "game")
            os.makedirs(os.path.join(game, "RESOURCE"))
            out = os.path.join(tmp, "out")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    raw.extract_all(game, out)
            self.assertEqual(ctx.exception.code, 1)
            text = buf.getvalue()
            self.assertIn("ERROR:", text)
            self.assertIn("COMI.LA0", text)
            self.assertIn("not found", text)
            self.assertFalse(os.path.exists(out))


class TestEmptyExtraction(unittest.TestCase):
    def run_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            game = make_game(tmp)
            out = os.path.join(tmp, "out")
            buf = io.StringIO()
            with mock.patch.object(raw, "open_game_resource", return_value=FakeGameResource([])), \
                    mock.patch.object(raw, "sputm", SimpleNamespace(findall=lambda tag, node: [])):
                with contextlib.redirect_stdout(buf):
                    raw.extract_all(game, out)
            files = sorted(
                str(path.relative_to(out))
                for path in Path(out).rglob("*")
                if path.is_file()
            )
            mask_text = Path(out, "mask_indices.json").read_text()
            subdirs = sorted(
                path.name for path in Path(out).iterdir() if path.is_dir()
            )
            pngs = sorted(str(path.relative_to(out)) for path in Path(out).rglob("*.png"))
            return {
                "stdout": buf.getvalue(),
                "files": files,
                "mask_text": mask_text,
                "subdirs": subdirs,
                "pngs": pngs,
            }

    def test_empty_inventory_creates_subdirs_and_empty_mask_json(self):
        result = self.run_empty()
        self.assertIn("backgrounds", result["subdirs"])
        self.assertIn("objects", result["subdirs"])
        self.assertIn("objects_layers", result["subdirs"])
        self.assertIn("fonts", result["subdirs"])
        self.assertIn("costumes", result["subdirs"])
        self.assertIn("mask_indices.json", result["files"])
        self.assertEqual(result["mask_text"], "{}")
        self.assertEqual(json.loads(result["mask_text"]), {})

    def test_empty_inventory_summary_lists_zero_counts(self):
        text = self.run_empty()["stdout"]
        self.assertIn("Backgrounds: 0 | Objects: 0 | Layers: 0", text)
        self.assertIn("Font PNGs: 0", text)
        self.assertIn("Costume frames: 0", text)
        self.assertIn("TOTAL: 0 files", text)

    def test_empty_inventory_writes_no_png_anywhere(self):
        result = self.run_empty()
        self.assertEqual(result["pngs"], [])
        self.assertEqual(result["files"], ["mask_indices.json"])


class TestSyntheticRoom(unittest.TestCase):
    def run_room(self, gid=9, room_items=None, object_items=None,
                 mask_result=(39, 2, 2), read_room_error=None,
                 read_objects_error=None):
        with tempfile.TemporaryDirectory() as tmp:
            game = make_game(tmp)
            out = os.path.join(tmp, "out")
            lflf = make_lflf(gid=gid)
            game_res = FakeGameResource([make_root()])
            bg = Image.new("P", (4, 4))
            obj = Image.new("P", (4, 4))
            if room_items is None:
                room_items = [("bg", bg, None)]
            if object_items is None:
                object_items = [("obj", "obj1", obj, 10, 20)]
            saved = []

            def fake_save(im, path, mask_index, palette=None):
                Path(path).parent.mkdir(parents=True, exist_ok=True)
                Path(path).write_bytes(b"PNG")
                saved.append((Path(path), mask_index, palette))

            patches = [
                mock.patch.object(raw, "open_game_resource", return_value=game_res),
                mock.patch.object(raw, "get_rooms", return_value=[lflf]),
                mock.patch.object(
                    raw, "read_room_settings",
                    return_value=(object(), PALETTE, object(), object()),
                ),
                mock.patch.object(
                    raw, "read_room",
                    side_effect=read_room_error if read_room_error else None,
                    return_value=room_items,
                ),
                mock.patch.object(
                    raw, "read_objects",
                    side_effect=read_objects_error if read_objects_error else None,
                    return_value=object_items,
                ),
                mock.patch.object(raw, "sputm", SimpleNamespace(findall=lambda tag, node: [])),
            ]
            error = None
            buf = io.StringIO()
            with contextlib.ExitStack() as stack:
                for patch in patches:
                    stack.enter_context(patch)
                mask_mock = stack.enter_context(
                    mock.patch.object(raw, "room_mask_index",
                                      return_value=mask_result)
                )
                save_mock = stack.enter_context(
                    mock.patch.object(raw, "save_with_mask", side_effect=fake_save)
                )
                resize_mock = stack.enter_context(
                    mock.patch("nutcracker.graphics.frame.resize_pil_image",
                               return_value=Image.new("P", (4, 4)))
                )
                try:
                    with contextlib.redirect_stdout(buf):
                        raw.extract_all(game, out)
                except Exception as exc:
                    error = exc
            result = SimpleNamespace(
                error=error,
                stdout=buf.getvalue(),
                files=sorted(
                    str(path.relative_to(out))
                    for path in Path(out).rglob("*")
                    if path.is_file()
                ),
                out=out,
                obj=obj,
                bg=bg,
                saved=saved,
                mask_mock=mask_mock,
                save_mock=save_mock,
                resize_mock=resize_mock,
            )
            if os.path.exists(os.path.join(out, "mask_indices.json")):
                result.manifest = json.loads(
                    Path(out, "mask_indices.json").read_text()
                )
            else:
                result.manifest = None
            return result

    def test_synthetic_room_writes_background_png(self):
        result = self.run_room()
        self.assertIsNone(result.error)
        self.assertIn("backgrounds/0009_bg.png", result.files)

    def test_synthetic_room_mask_manifest_entry(self):
        result = self.run_room()
        self.assertEqual(
            result.manifest["9"],
            {"index": 39, "votes": 2, "objects": 2},
        )

    def test_synthetic_room_calls_room_mask_index_with_images_and_palette(self):
        result = self.run_room()
        result.mask_mock.assert_called_once()
        args, kwargs = result.mask_mock.call_args
        self.assertEqual(args[0], [result.obj])
        self.assertIs(kwargs.get("palette"), PALETTE)

    def test_synthetic_room_calls_save_with_mask_for_object_and_layer(self):
        result = self.run_room()
        result.save_mock.assert_called()
        by_parent = {}
        for call in result.save_mock.call_args_list:
            im, path, mask_index, palette = call.args
            by_parent[Path(path).parent.name] = (Path(path).name, mask_index, palette)
        self.assertEqual(
            by_parent["objects"], ("0009_obj1.png", 39, PALETTE)
        )
        self.assertEqual(
            by_parent["objects_layers"], ("0009_obj1.png", 39, PALETTE)
        )
        self.assertEqual(result.save_mock.call_count, 2)
        result.resize_mock.assert_called_once()

    def test_synthetic_room_summary_counts_one_background(self):
        result = self.run_room()
        self.assertIn(
            "Backgrounds: 1 | Objects: 1 | Layers: 1", result.stdout
        )
        self.assertIn("TOTAL: 3 files", result.stdout)
        self.assertIn("backgrounds/0009_bg.png", result.files)
        self.assertIn("objects/0009_obj1.png", result.files)
        self.assertIn("objects_layers/0009_obj1.png", result.files)

    def test_synthetic_room_prints_mask_vote_line(self):
        result = self.run_room()
        self.assertIn(
            "Room 9: mask index 39 (2/2 objects agree)", result.stdout
        )
        self.assertIn("Room 9: bg + 1 objects saved", result.stdout)

    def test_missing_gid_falls_back_to_room_zero(self):
        result = self.run_room(gid=None)
        self.assertIsNone(result.error)
        self.assertIn("backgrounds/0000_bg.png", result.files)
        self.assertIn("0", result.manifest)


class TestRobustness(unittest.TestCase):
    def test_empty_read_room_and_read_objects_reaches_summary(self):
        result = TestSyntheticRoom().run_room(
            room_items=[], object_items=[], mask_result=(None, 0, 0)
        )
        self.assertIsNone(result.error)
        self.assertEqual(result.manifest["9"], {"index": None, "votes": 0, "objects": 0})
        self.assertIn("Backgrounds: 0 | Objects: 0 | Layers: 0", result.stdout)
        self.assertIn("TOTAL: 0 files", result.stdout)
        result.save_mock.assert_not_called()

    def test_read_room_error_is_not_caught_by_extract_all(self):
        result = TestSyntheticRoom().run_room(
            read_room_error=RuntimeError("room kaputt")
        )
        self.assertIsInstance(result.error, RuntimeError)
        self.assertIn("room kaputt", str(result.error))
        self.assertIsNone(result.manifest)

    def test_read_objects_error_is_not_caught_by_extract_all(self):
        result = TestSyntheticRoom().run_room(
            read_objects_error=RuntimeError("objects kaputt")
        )
        self.assertIsInstance(result.error, RuntimeError)
        self.assertIn("objects kaputt", str(result.error))
        self.assertIsNone(result.manifest)

    def test_font_decode_error_is_caught_and_summary_continues(self):
        with tempfile.TemporaryDirectory() as tmp:
            game = make_game(tmp)
            Path(game, "RESOURCE", "FONT0.NUT").write_bytes(b"")
            out = os.path.join(tmp, "out")
            buf = io.StringIO()
            with mock.patch.object(raw, "open_game_resource",
                                   return_value=FakeGameResource([])), \
                    mock.patch.object(raw, "sputm", SimpleNamespace(findall=lambda tag, node: [])), \
                    mock.patch.object(raw.anim, "from_path",
                                      side_effect=RuntimeError("font kaputt")):
                with contextlib.redirect_stdout(buf):
                    raw.extract_all(game, out)
            text = buf.getvalue()
            self.assertIn("error: font kaputt", text)
            self.assertIn("Font PNGs: 0", text)
            self.assertIn("TOTAL: 0 files", text)

    def test_costume_akos_error_is_caught_and_summary_continues(self):
        with tempfile.TemporaryDirectory() as tmp:
            game = make_game(tmp)
            out = os.path.join(tmp, "out")
            lflf = make_lflf(gid=9)
            buf = io.StringIO()
            with mock.patch.object(raw, "open_game_resource",
                                   return_value=FakeGameResource([make_root()])), \
                    mock.patch.object(raw, "get_rooms", return_value=[lflf]), \
                    mock.patch.object(
                        raw, "read_room_settings",
                        return_value=(object(), PALETTE, object(), object()),
                    ), \
                    mock.patch.object(raw, "read_room", return_value=[]), \
                    mock.patch.object(raw, "read_objects", return_value=[]), \
                    mock.patch.object(raw, "room_mask_index",
                                       return_value=(None, 0, 0)), \
                    mock.patch.object(raw, "sputm", SimpleNamespace(findall=lambda tag, node: [object()])), \
                    mock.patch(
                        "nutcracker.sputm.costume.akos.read_akos_resource",
                        side_effect=RuntimeError("akos kaputt"),
                    ):
                with contextlib.redirect_stdout(buf):
                    raw.extract_all(game, out)
            text = buf.getvalue()
            self.assertIn("Error: akos kaputt", text)
            self.assertIn("Costume frames: 0", text)
            self.assertIn("TOTAL: 0 files", text)


class TestMain(unittest.TestCase):
    def test_main_with_argv_writes_output_only_under_temp(self):
        with tempfile.TemporaryDirectory() as tmp:
            game = make_game(tmp)
            out = os.path.join(tmp, "out")
            workdir = os.path.join(tmp, "work")
            os.makedirs(workdir)
            old_cwd = os.getcwd()
            buf = io.StringIO()
            os.chdir(workdir)
            try:
                with mock.patch.object(
                    sys, "argv", ["extract_all_raw.py", game, "-o", out]
                ), mock.patch.object(
                    raw, "open_game_resource", return_value=FakeGameResource([])
                ), mock.patch.object(raw, "sputm", SimpleNamespace(findall=lambda tag, node: [])):
                    with contextlib.redirect_stdout(buf):
                        raw.main()
            finally:
                os.chdir(old_cwd)
            self.assertEqual(os.listdir(workdir), [])
            self.assertEqual(
                sorted(os.listdir(game)), ["COMI.LA0", "RESOURCE"]
            )
            self.assertTrue(os.path.isfile(os.path.join(out, "mask_indices.json")))
            self.assertTrue(os.path.isdir(os.path.join(out, "backgrounds")))
            self.assertIn("TOTAL: 0 files", buf.getvalue())

    def test_main_missing_arguments_raises_system_exit(self):
        stderr = io.StringIO()
        with mock.patch.object(sys, "argv", ["extract_all_raw.py"]):
            with contextlib.redirect_stderr(stderr):
                with self.assertRaises(SystemExit) as ctx:
                    raw.main()
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("usage:", stderr.getvalue().lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
