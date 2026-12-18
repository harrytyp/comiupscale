#!/usr/bin/env python3
"""Selbsttest fuer scripts/extract_costumes_fixed.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_extract_costumes_fixed.py
Braucht Pillow und numpy.  Es werden keine echten Spieldateien geoeffnet.
"""
import io
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import extract_costumes_fixed as ec  # noqa: E402

PALETTE = bytes(range(256)) * 3  # 768 Bytes = 256 RGB-Eintraege
PALETTE_LIST = list(PALETTE)
CI_2X3 = (2).to_bytes(2, "little") + (3).to_bytes(2, "little")


class Node:
    """Minimaler Ersatz fuer einen NUTcracker-Baumknoten."""

    def __init__(self, data=None, attribs=None, children=None):
        self.data = data
        self.attribs = attribs or {}
        self.children = children or {}


class FakeSputm:
    """Attrappe fuer ec.sputm mit find/findall auf verschachtelten Nodes."""

    def find(self, tag, node):
        if node is None:
            return None
        value = node.children.get(tag)
        return value if isinstance(value, Node) else None

    def findall(self, tag, node):
        value = node.children.get(tag, [])
        if isinstance(value, list):
            return list(value)
        return [value] if value is not None else []


def room_tree(room=True, pals=True, wrap=True, apals=None):
    root = Node()
    if room:
        room_node = Node()
        root.children["ROOM"] = room_node
        if pals:
            pals_node = Node()
            room_node.children["PALS"] = pals_node
            if wrap:
                wrap_node = Node()
                pals_node.children["WRAP"] = wrap_node
                if apals is not None:
                    wrap_node.children["APAL"] = list(apals)
    return root


class RoomPaletteTest(unittest.TestCase):
    def test_full_chain_returns_apal_bytes_as_list(self):
        apal = Node(data=PALETTE)
        with mock.patch.object(ec, "sputm", FakeSputm()):
            result = ec.get_room_palette(room_tree(apals=[apal]))
        self.assertEqual(result, PALETTE_LIST)
        self.assertEqual(len(result), 768)

    def test_missing_room_returns_none(self):
        with mock.patch.object(ec, "sputm", FakeSputm()):
            self.assertIsNone(ec.get_room_palette(room_tree(room=False)))

    def test_missing_pals_returns_none(self):
        with mock.patch.object(ec, "sputm", FakeSputm()):
            self.assertIsNone(ec.get_room_palette(room_tree(pals=False)))

    def test_missing_wrap_returns_none(self):
        with mock.patch.object(ec, "sputm", FakeSputm()):
            self.assertIsNone(ec.get_room_palette(room_tree(wrap=False)))

    def test_empty_apal_list_returns_none(self):
        with mock.patch.object(ec, "sputm", FakeSputm()):
            self.assertIsNone(ec.get_room_palette(room_tree(apals=[])))


class BuildPaletteTest(unittest.TestCase):
    def test_codec5_room_palette_raw(self):
        palette, source = ec.build_palette(list(range(16)), None, PALETTE_LIST, codec=5)
        self.assertEqual(palette, bytearray(PALETTE[:768]))
        self.assertEqual(source, "room_palette_raw")
        self.assertEqual(len(palette), 768)

    def test_codec16_room_palette_raw(self):
        palette, source = ec.build_palette(list(range(16)), None, PALETTE_LIST, codec=16)
        self.assertEqual(palette, bytearray(PALETTE[:768]))
        self.assertEqual(source, "room_palette_raw")

    def test_codec5_without_room_palette_is_empty(self):
        palette, source = ec.build_palette(list(range(16)), None, None, codec=5)
        self.assertEqual(palette, bytearray(768))
        self.assertEqual(source, "empty")

    def test_codec1_rgbs_uses_construct_palette(self):
        akpl = list(range(16))
        rgbs = bytes(range(48))
        palette, source = ec.build_palette(akpl, rgbs, None, codec=1)
        self.assertEqual(source, "rgbs")
        self.assertEqual(palette, ec.construct_palette(akpl, rgbs))
        self.assertEqual(len(palette), 768)

    def test_codec1_dense_akpl_maps_into_room_palette(self):
        akpl = [0, 17, 255, 3]
        palette, source = ec.build_palette(akpl, None, PALETTE_LIST, codec=1)
        expected = bytearray(768)
        for i, idx in enumerate(akpl):
            expected[i * 3:i * 3 + 3] = PALETTE[idx * 3:idx * 3 + 3]
        self.assertEqual(source, "room")
        self.assertEqual(palette, expected)

    def test_codec1_without_rgbs_and_room_is_empty(self):
        palette, source = ec.build_palette([1, 2, 3], None, None, codec=1)
        self.assertEqual(source, "empty")
        self.assertEqual(palette, bytearray(768))

    def test_codec1_sparse_akpl_room_direct_fallback(self):
        palette, source = ec.build_palette(list(range(16)), None, PALETTE_LIST, codec=1)
        self.assertEqual(source, "room_direct")
        self.assertEqual(palette, bytearray(PALETTE[:768]))


class DecodeFrameTest(unittest.TestCase):
    def test_unknown_codec_returns_none_without_decoder(self):
        akhd = SimpleNamespace(codec=99)
        with mock.patch.object(ec.bpp_cost, "decode1") as decode1:
            result = ec.decode_frame(akhd, CI_2X3, b"", PALETTE_LIST, 32)
        self.assertEqual(result, (None, 0, 0, None))
        decode1.assert_not_called()

    def test_codec1_passes_size_stream_and_colors_to_decoder(self):
        akhd = SimpleNamespace(codec=1)
        cd_data = b"\x11\x22\x33"
        fake_arr = np.full((3, 2), 5, dtype=np.uint8)
        with mock.patch.object(ec.bpp_cost, "decode1", return_value=fake_arr) as decode1:
            im, width, height, arr = ec.decode_frame(akhd, CI_2X3, cd_data, PALETTE_LIST, 32)
        self.assertEqual((width, height), (2, 3))
        self.assertIs(im.mode, "P")
        self.assertEqual(im.size, (2, 3))
        self.assertIs(arr, fake_arr)
        decode1.assert_called_once()
        args, kwargs = decode1.call_args
        self.assertEqual(args[:3], (2, 3, 32))
        self.assertIsInstance(args[3], io.BytesIO)
        self.assertEqual(args[3].getvalue(), cd_data)
        self.assertEqual(kwargs.get("strict"), False)

    def test_codec16_reads_bpp_and_calls_smap_with_pixel_count(self):
        akhd = SimpleNamespace(codec=16)
        cd_data = bytes([64, 1, 2, 3])
        with mock.patch(
            "nutcracker.codex.smap.decode_run_majmin", return_value=bytes([7] * 6)
        ) as decode_run:
            im, width, height, arr = ec.decode_frame(akhd, CI_2X3, cd_data, PALETTE_LIST, 16)
        self.assertEqual((width, height), (2, 3))
        self.assertEqual(im.mode, "P")
        self.assertEqual(im.size, (2, 3))
        self.assertEqual(im.getpalette()[:768], PALETTE_LIST)
        self.assertTrue((arr == 7).all())
        decode_run.assert_called_once()
        args = decode_run.call_args.args
        self.assertEqual(args[0].getvalue(), cd_data)
        self.assertEqual(args[0].tell(), 1)
        self.assertEqual(args[1], 6)
        self.assertEqual(args[2], 64)

    def test_codec5_calls_bomp_with_fill_and_builds_p_image(self):
        akhd = SimpleNamespace(codec=5)
        cd_data = b"\xde\xad\xbe\xef"
        with mock.patch(
            "nutcracker.codex.bomp.decode_image", return_value=bytes([9] * 6)
        ) as decode_image:
            im, width, height, arr = ec.decode_frame(akhd, CI_2X3, cd_data, PALETTE_LIST, 16)
        self.assertEqual((width, height), (2, 3))
        self.assertEqual(im.mode, "P")
        self.assertEqual(im.size, (2, 3))
        self.assertEqual(im.getpalette()[:768], PALETTE_LIST)
        self.assertEqual(arr.shape, (3, 2))
        self.assertTrue((arr == 9).all())
        decode_image.assert_called_once_with(cd_data, 2, 3, fill_value=b"\xff")


class AlphaRuleTest(unittest.TestCase):
    def test_extract_marks_fill_255_and_index0_transparent(self):
        raw = np.array(
            [
                [0, 1, 2, 3, 4],
                [5, 6, 7, 8, 9],
                [10, 11, 255, 255, 255],
                [255, 255, 255, 255, 255],
            ],
            dtype=np.uint8,
        )
        im = Image.fromarray(raw, mode="P")
        im.putpalette(PALETTE_LIST)

        akpl = Node(data=list(range(16)))
        akhd = Node(data=b"header")
        akof = Node(data=b"\x00" * 16)
        akci = Node(data=CI_2X3 + b"\x00" * 4)
        akcd = Node(data=b"\x01\x02\x03\x04")
        akos = Node(
            attribs={"path": "AKOS_0002"},
            children={
                "AKHD": akhd,
                "AKPL": akpl,
                "AKOF": akof,
                "AKCI": akci,
                "AKCD": akcd,
            },
        )
        lflf = Node(attribs={"path": "ROOM/LFLF_0001"}, children={"AKOS": [akos]})
        room = Node(children=[])

        class FakeTree:
            def children(self):
                return []

        class FakeGameRes:
            def read_resources(self):
                return [FakeTree()]

        with tempfile.TemporaryDirectory() as tmpdir:
            with mock.patch.object(ec, "open_game_resource", return_value=FakeGameRes()), \
                    mock.patch.object(ec, "get_rooms", return_value=[lflf]), \
                    mock.patch.object(ec, "get_room_palette", return_value=PALETTE_LIST), \
                    mock.patch.object(ec, "sputm", FakeSputm()), \
                    mock.patch.object(
                        ec, "akos_header_from_bytes", return_value=SimpleNamespace(codec=5)
                    ), \
                    mock.patch.object(ec, "akof_from_bytes", return_value=[(0, 0)]), \
                    mock.patch.object(ec, "decode_frame", return_value=(im, 5, 4, raw)):
                stats = ec.extract_all_costumes("dummy.la0", tmpdir)

            out_path = os.path.join(tmpdir, "LFLF_0001_AKOS_0002_aframe_0.png")
            self.assertTrue(os.path.isfile(out_path))
            self.assertEqual(stats["rooms"], 1)
            self.assertEqual(stats["costumes"], 1)
            self.assertEqual(stats["frames"], 1)
            self.assertEqual(stats["fill_fixed"], 8)
            self.assertEqual(stats["palette_modes"]["room_palette_raw"], 1)

            with Image.open(out_path) as saved:
                rgba = np.array(saved.convert("RGBA"))
        alpha = rgba[:, :, 3]
        expected_clear = (raw == 255) | (raw == 0)
        self.assertTrue((alpha[expected_clear] == 0).all())
        self.assertTrue((alpha[~expected_clear] == 255).all())


if __name__ == "__main__":
    unittest.main()
