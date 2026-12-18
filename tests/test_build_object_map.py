#!/usr/bin/env python3
import contextlib
import io
import json
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

SCRIPTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import build_object_map as bom
import paths


class FakeElement:
    def __init__(self, tag, data=None, children=()):
        self.tag = tag
        self.data = data
        self._children = list(children)

    def children(self):
        return self._children


class TestFindDobjInElements(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(bom, "Element", FakeElement)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_flat_list_with_dobj_element_returns_data(self):
        elements = [
            FakeElement("ROOM", data=b"room"),
            FakeElement("DOBJ", data=b"dobj-bytes"),
        ]
        self.assertEqual(bom.find_dobj_in_elements(elements), b"dobj-bytes")

    def test_nested_child_in_children_is_found(self):
        nested = FakeElement("INDEX", children=[FakeElement("DOBJ", data=b"nested")])
        outer = FakeElement("ROOT", children=[FakeElement("ROOM"), nested])
        self.assertEqual(bom.find_dobj_in_elements([outer]), b"nested")

    def test_list_returns_first_dobj_hit(self):
        elements = [
            FakeElement("DOBJ", data=b"first"),
            FakeElement("DOBJ", data=b"second"),
        ]
        self.assertEqual(bom.find_dobj_in_elements(elements), b"first")

    def test_tuple_returns_first_dobj_hit(self):
        elements = (
            FakeElement("OTHER", children=[FakeElement("DOBJ", data=b"first")]),
            FakeElement("DOBJ", data=b"second"),
        )
        self.assertEqual(bom.find_dobj_in_elements(elements), b"first")

    def test_none_and_scalars_return_none(self):
        self.assertIsNone(bom.find_dobj_in_elements(None))
        self.assertIsNone(bom.find_dobj_in_elements(42))
        self.assertIsNone(bom.find_dobj_in_elements("DOBJ"))

    def test_empty_list_and_empty_tuple_return_none(self):
        self.assertIsNone(bom.find_dobj_in_elements([]))
        self.assertIsNone(bom.find_dobj_in_elements(()))

    def test_other_tag_without_children_returns_none(self):
        self.assertIsNone(
            bom.find_dobj_in_elements(FakeElement("ROOM", data=b"x", children=[]))
        )


class TestBuildMaps(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = self._tmp.name
        self.game_dir = os.path.join(self.root, "game")
        self.assets_dir = os.path.join(self.root, "assets")
        self.config_dir = os.path.join(self.root, "config")
        self.objects_dir = os.path.join(self.assets_dir, "IMAGES", "objects")
        self.layers_dir = os.path.join(self.assets_dir, "IMAGES", "objects_layers")
        for directory in (
            self.game_dir,
            self.objects_dir,
            self.layers_dir,
            self.config_dir,
        ):
            os.makedirs(directory)
        self.game_file = os.path.join(self.game_dir, "COMI.LA0")

        for attr, value in (
            ("GAME_DIR", self.game_dir),
            ("ASSETS_EXTRACTED", self.assets_dir),
            ("CONFIG_DIR", self.config_dir),
            ("NUTCRACKER_SRC", os.path.join(self.root, "nutcracker")),
        ):
            patcher = mock.patch.object(paths, attr, value)
            patcher.start()
            self.addCleanup(patcher.stop)

        self._old_sys_path = list(sys.path)
        self.addCleanup(lambda: sys.path.__setitem__(slice(None), self._old_sys_path))

    @staticmethod
    def entry(name, obj_id, state=0, room=3, obj_class=0):
        return (name, (obj_id, state, room, obj_class))

    def create_game_file(self):
        with open(self.game_file, "w"):
            pass

    def write_file(self, directory, filename):
        with open(os.path.join(directory, filename), "w"):
            pass

    def read_map(self):
        with open(os.path.join(self.config_dir, "object_map.json")) as f:
            return json.load(f)

    def run_build(self, entries):
        self.create_game_file()
        fake_game = types.SimpleNamespace(version=1, index=[])
        stdout = io.StringIO()
        with mock.patch.object(bom, "load_resource", return_value=fake_game), \
                mock.patch.object(bom, "find_dobj_in_elements", return_value=b"DOBJ"), \
                mock.patch.object(bom, "read_dobj_v8", return_value=list(entries)), \
                contextlib.redirect_stdout(stdout):
            bom.build_maps()
        return stdout.getvalue()

    def test_missing_game_file_exits_1_with_error(self):
        stdout = io.StringIO()
        with mock.patch.object(bom, "load_resource") as load, \
                contextlib.redirect_stdout(stdout):
            with self.assertRaises(SystemExit) as cm:
                bom.build_maps()
        self.assertEqual(cm.exception.code, 1)
        self.assertIn("ERROR: Game file not found", stdout.getvalue())
        load.assert_not_called()

    def test_missing_dobj_exits_1_with_error(self):
        self.create_game_file()
        fake_game = types.SimpleNamespace(version=1, index=[])
        stdout = io.StringIO()
        with mock.patch.object(bom, "load_resource", return_value=fake_game), \
                mock.patch.object(bom, "find_dobj_in_elements", return_value=None), \
                mock.patch.object(bom, "read_dobj_v8") as read_dobj, \
                contextlib.redirect_stdout(stdout):
            with self.assertRaises(SystemExit) as cm:
                bom.build_maps()
        self.assertEqual(cm.exception.code, 1)
        self.assertIn("ERROR: DOBJ not found in game index", stdout.getvalue())
        read_dobj.assert_not_called()

    def test_objects_png_lands_in_room_state_files(self):
        filename = "0003_soggy-paper-cone-icon_0000.png"
        self.write_file(self.objects_dir, filename)
        self.run_build([self.entry("soggy-paper-cone-icon", 1339)])
        data = self.read_map()
        self.assertEqual(list(data.keys()), ["1339"])
        entry = data["1339"]
        self.assertEqual(entry["name"], "soggy-paper-cone-icon")
        self.assertEqual(list(entry["rooms"].keys()), ["3"])
        room = entry["rooms"]["3"]
        self.assertEqual(room["states"], [0])
        self.assertEqual(room["state_files"], {"0": [filename]})
        self.assertEqual(room["layer_files"], {})

    def test_objects_layers_png_lands_in_layer_files(self):
        filename = "0003_soggy-paper-cone-icon_0000.png"
        self.write_file(self.layers_dir, filename)
        self.run_build([self.entry("soggy-paper-cone-icon", 1339)])
        room = self.read_map()["1339"]["rooms"]["3"]
        self.assertEqual(room["state_files"], {})
        self.assertEqual(room["layer_files"], {"0": [filename]})

    def test_unknown_name_is_counted_and_omitted(self):
        self.write_file(self.objects_dir, "0003_ghost-object_0000.png")
        monkeypatch_stdout = self.run_build([])
        data = self.read_map()
        self.assertEqual(data, {})
        self.assertNotIn("ghost-object", json.dumps(data))
        self.assertIn("Skipped 1 entries not in DOBJ (1 unique names)", monkeypatch_stdout)

    def test_dobj_entry_without_png_is_present_without_files(self):
        filename = "0003_soggy-paper-cone-icon_0000.png"
        self.write_file(self.objects_dir, filename)
        self.run_build([
            self.entry("soggy-paper-cone-icon", 1339),
            self.entry("nur-name", 42, state=1, room=7),
        ])
        data = self.read_map()
        self.assertIn("42", data)
        self.assertEqual(data["42"]["name"], "nur-name")
        self.assertEqual(list(data["42"]["rooms"].keys()), ["7"])
        room = data["42"]["rooms"]["7"]
        self.assertEqual(room["states"], [1])
        self.assertEqual(room["state_files"], {})
        self.assertEqual(room["layer_files"], {})

    def test_txt_file_is_ignored(self):
        self.write_file(self.objects_dir, "0003_ghost-object_0000.txt")
        stdout = self.run_build([])
        self.assertEqual(self.read_map(), {})
        self.assertIn("Extracted objects: 0", stdout)
        self.assertNotIn("Skipped", stdout)

    def test_object_map_json_uses_string_keys(self):
        self.write_file(self.objects_dir, "0001_alpha_0000.png")
        self.write_file(self.objects_dir, "0005_beta_0002.png")
        self.run_build([
            self.entry("alpha", 7, state=0, room=1),
            self.entry("beta", 42, state=2, room=5),
        ])
        data = self.read_map()
        self.assertEqual(set(data.keys()), {"7", "42"})
        for key, entry in data.items():
            self.assertIsInstance(key, str)
            for room_key, room in entry["rooms"].items():
                self.assertIsInstance(room_key, str)
                self.assertTrue(all(isinstance(k, str) for k in room["state_files"]))
                self.assertTrue(all(isinstance(k, str) for k in room["layer_files"]))

    def test_invalid_png_name_parts_are_ignored(self):
        for filename in (
            "0003_foo_abc.png",
            "abc_foo_0000.png",
            "noseparator.png",
        ):
            self.write_file(self.objects_dir, filename)
        stdout = self.run_build([self.entry("foo", 99, state=1, room=2)])
        data = self.read_map()
        self.assertIn("Extracted objects: 0", stdout)
        self.assertNotIn("Skipped", stdout)
        room = data["99"]["rooms"]["2"]
        self.assertEqual(room["state_files"], {})
        self.assertEqual(room["layer_files"], {})


if __name__ == "__main__":
    unittest.main()
