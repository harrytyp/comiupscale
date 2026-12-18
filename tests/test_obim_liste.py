#!/usr/bin/env python3
"""Tests fuer scripts/obim_liste.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_obim_liste.py
"""
import contextlib
import io
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import obim_liste  # noqa: E402


class FakeElement:
    def __init__(self, tag, attribs=None, data=b"", kids=None):
        self.tag = tag
        self.attribs = dict(attribs or {})
        self.data = data
        self._kids = list(kids or [])

    def children(self):
        return self._kids


class FakeSputm:
    def find(self, tag, parent):
        if parent is None:
            return None
        for child in parent.children():
            if child.tag == tag:
                return child
        return None

    def findall(self, tag, parent):
        if parent is None:
            return []
        return [child for child in parent.children() if child.tag == tag]


class FakeGame:
    def __init__(self, resources):
        self._resources = resources

    def read_resources(self):
        return iter(self._resources)


def make_obim(name_data, tags, size=None):
    kids = []
    for tag in tags:
        attrs = {}
        if tag == "IMHD":
            attrs = {"data": name_data}
        kids.append(FakeElement(tag, attribs=attrs, data=b"imhd-bytes"))
    attribs = {}
    if size is not None:
        attribs["size"] = size
    return FakeElement("OBIM", attribs=attribs, kids=kids)


def make_lflf(room_tag, gid, obims):
    room_kids = [FakeElement(room_tag, kids=obims)]
    attribs = {}
    if gid is not None:
        attribs["gid"] = gid
    return FakeElement("LFLF", attribs=attribs, kids=room_kids)


class ObimListeTest(unittest.TestCase):
    def run_main(self, rooms, argv, read_mock=None, game_dir="/fake/game"):
        if read_mock is None:
            read_mock = mock.Mock(return_value=("Guybrush", 28, 12, 3, 4))
        resource = FakeElement("RES", kids=rooms)
        game = FakeGame([resource])
        out = io.StringIO()
        with mock.patch.object(
            obim_liste, "open_game_resource", return_value=game
        ) as open_mock, mock.patch.object(
            obim_liste, "get_rooms", side_effect=lambda children: list(children)
        ), mock.patch.object(
            obim_liste, "sputm", FakeSputm()
        ), mock.patch.object(
            obim_liste, "read_imhd_v8", read_mock
        ), mock.patch.object(
            obim_liste.paths, "GAME_DIR", game_dir
        ), mock.patch.object(
            sys, "argv", argv
        ), contextlib.redirect_stdout(out):
            rc = obim_liste.main()
        return rc, out.getvalue(), open_mock, read_mock

    def test_raum9_mit_zwei_obims_gibt_beide_zeilen_und_return0(self):
        read_mock = mock.Mock(
            side_effect=[
                ("Guybrush", 28, 12, 3, 4),
                ("LeChuck", 40, 20, 5, 6),
            ]
        )
        obim0 = make_obim(b"eins", ["IMHD", "IMAG", "IMAG"], size=1234)
        obim1 = make_obim(b"zwei", ["IMHT", "IMHD"], size=99)
        rooms = [make_lflf("ROOM", 9, [obim0, obim1])]
        rc, out, _, read_mock = self.run_main(
            rooms, ["obim_liste.py", "9"], read_mock=read_mock
        )
        lines = out.splitlines()
        self.assertEqual(rc, 0)
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith(" 0  "))
        self.assertTrue(lines[1].startswith(" 1  "))
        self.assertIn("Guybrush", lines[0])
        self.assertIn("IMAG,IMHD", lines[0])
        self.assertIn("size=1234", lines[0])
        self.assertIn("LeChuck", lines[1])
        self.assertIn("IMHD,IMHT", lines[1])
        self.assertIn("size=99", lines[1])
        self.assertEqual(read_mock.call_count, 2)

    def test_name_breite_und_imhd_data_wird_an_read_imhd_v8_gegeben(self):
        obim = make_obim(b"original-imhd", ["IMHD", "IMAG"], size=7)
        room = make_lflf("ROOM", 9, [obim])
        rc, out, _, read_mock = self.run_main(
            [room], ["obim_liste.py", "9"]
        )
        line = out.strip("\n")
        self.assertEqual(rc, 0)
        self.assertIn(" 0  " + "Guybrush".ljust(34) + " ", line)
        imhd = obim.children()[0]
        self.assertEqual(read_mock.call_args_list[0].args, (imhd.data,))

    def test_read_imhd_valueerror_druckt_fehlerzeile_und_return0(self):
        read_mock = mock.Mock(side_effect=ValueError("kurz"))
        obim = make_obim(b"x", ["IMHD", "IMAG"], size=12)
        room = make_lflf("ROOM", 9, [obim])
        rc, out, _, _ = self.run_main(
            [room], ["obim_liste.py", "9"], read_mock=read_mock
        )
        self.assertEqual(rc, 0)
        self.assertIn(" 0  ", out)
        self.assertIn("Fehler: kurz", out)
        self.assertIn("size=12", out)

    def test_fehlendes_imhd_faengt_attributeerror_und_druckt_trotzdem(self):
        read_mock = mock.Mock(return_value=("Nie", 1, 1, 1, 1))
        obim = FakeElement("OBIM", attribs={"size": 5}, kids=[FakeElement("IMAG")])
        room = make_lflf("ROOM", 9, [obim])
        rc, out, _, read_mock = self.run_main(
            [room], ["obim_liste.py", "9"], read_mock=read_mock
        )
        self.assertEqual(rc, 0)
        self.assertIn("Fehler:", out)
        self.assertIn("size=5", out)
        read_mock.assert_not_called()

    def test_obim_ohne_kinder_hat_leere_tags_und_gibt_size_aus(self):
        obim = FakeElement("OBIM", attribs={"size": 77}, kids=[])
        room = make_lflf("ROOM", 9, [obim])
        rc, out, _, read_mock = self.run_main([room], ["obim_liste.py", "9"])
        line = out.strip("\n")
        self.assertEqual(rc, 0)
        self.assertTrue(line.startswith(" 0  "))
        self.assertTrue(line.endswith("size=77"))
        self.assertRegex(line, r"\s{20,}size=77$")
        self.assertNotIn(",", line)
        read_mock.assert_not_called()

    def test_obim_ohne_size_zeigt_size_none(self):
        obim = make_obim(b"x", ["IMHD"], size=None)
        room = make_lflf("ROOM", 9, [obim])
        rc, out, _, _ = self.run_main([room], ["obim_liste.py", "9"])
        self.assertEqual(rc, 0)
        self.assertTrue(out.strip("\n").endswith("size=None"))

    def test_filter_argv_30_druckt_nur_raum_30(self):
        room9 = make_lflf("ROOM", 9, [make_obim(b"neun", ["IMHD"], size=9)])
        room30 = make_lflf("ROOM", 30, [make_obim(b"dreissig", ["IMHD"], size=30)])
        read_mock = mock.Mock(return_value=("Dreisig", 1, 1, 1, 1))
        rc, out, _, _ = self.run_main(
            [room9, room30], ["obim_liste.py", "30"], read_mock=read_mock
        )
        self.assertEqual(rc, 0)
        self.assertIn("Dreisig", out)
        self.assertIn("size=30", out)
        self.assertNotIn("size=9", out)
        self.assertEqual(read_mock.call_count, 1)

    def test_nicht_gefundener_raum_meldung_und_return1(self):
        room9 = make_lflf("ROOM", 9, [make_obim(b"x", ["IMHD"], size=9)])
        rc, out, _, read_mock = self.run_main(
            [room9], ["obim_liste.py", "30"]
        )
        self.assertEqual(rc, 1)
        self.assertIn("Raum nicht gefunden", out)
        read_mock.assert_not_called()

    def test_gid_fehlt_zaehlt_als_raum_0(self):
        room = make_lflf("ROOM", None, [make_obim(b"x", ["IMHD"], size=3)])
        rc, out, _, _ = self.run_main([room], ["obim_liste.py", "0"])
        self.assertEqual(rc, 0)
        self.assertIn("Guybrush", out)
        self.assertIn("size=3", out)

    def test_room_fehlt_rmda_als_fallback(self):
        room = make_lflf("RMDA", 9, [make_obim(b"x", ["IMHD"], size=4)])
        read_mock = mock.Mock(return_value=("Fallback", 1, 1, 1, 1))
        rc, out, _, _ = self.run_main(
            [room], ["obim_liste.py", "9"], read_mock=read_mock
        )
        self.assertEqual(rc, 0)
        self.assertIn("Fallback", out)
        self.assertIn("size=4", out)

    def test_argv_ohne_raum_loest_indexerror(self):
        with mock.patch.object(sys, "argv", ["obim_liste.py"]):
            with self.assertRaises(IndexError):
                obim_liste.main()

    def test_argv_mit_abc_loest_valueerror(self):
        with mock.patch.object(sys, "argv", ["obim_liste.py", "abc"]):
            with self.assertRaises(ValueError):
                obim_liste.main()

    def test_open_game_resource_nutzt_game_dir_und_comi_la0(self):
        room = make_lflf("ROOM", 9, [make_obim(b"x", ["IMHD"], size=5)])
        rc, _, open_mock, _ = self.run_main(
            [room], ["obim_liste.py", "9"], game_dir="/tmp/synthetisch"
        )
        self.assertEqual(rc, 0)
        open_mock.assert_called_once_with(
            os.path.join("/tmp/synthetisch", "COMI.LA0")
        )

    def test_erster_passender_raum_beendet_suche(self):
        first = make_lflf("ROOM", 9, [make_obim(b"erst", ["IMHD"], size=1)])
        second = make_lflf("ROOM", 9, [make_obim(b"zweit", ["IMHD"], size=2)])
        read_mock = mock.Mock(return_value=("Erster", 1, 1, 1, 1))
        rc, out, _, _ = self.run_main(
            [first, second], ["obim_liste.py", "9"], read_mock=read_mock
        )
        self.assertEqual(rc, 0)
        self.assertIn("Erster", out)
        self.assertNotIn("size=2", out)
        self.assertEqual(read_mock.call_count, 1)


if __name__ == "__main__":
    unittest.main()
