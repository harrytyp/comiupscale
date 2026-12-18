#!/usr/bin/env python3
import contextlib
import io
import os
import sys
import unittest
from unittest import mock

sys.dont_write_bytecode = True

SCRIPTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import raum_ebenen


class FakeElement:
    def __init__(self, tag, attribs=None, children=None):
        self.tag = tag
        self.attribs = dict(attribs or {})
        self._children = list(children or [])

    def children(self):
        return list(self._children)


class FakeResource:
    def __init__(self, children):
        self._children = list(children)

    def children(self):
        return list(self._children)


class FakeGame:
    def __init__(self, resources):
        self._resources = list(resources)

    def read_resources(self):
        return list(self._resources)


def make_element(size=None, child_tags=None):
    attribs = {}
    if size is not None:
        attribs["size"] = size
    children = [FakeElement(tag) for tag in (child_tags or [])]
    return FakeElement("X", attribs, children)


def make_elements(count, sizes=None, child_tags=None):
    elements = []
    for index in range(count):
        size = None
        if sizes is not None and index < len(sizes):
            size = sizes[index]
        tags = None
        if child_tags is not None and index < len(child_tags):
            tags = child_tags[index]
        elements.append(make_element(size=size, child_tags=tags))
    return elements


def make_lflf(gid, elements_by_tag=None, room_present=True, rmda_present=False):
    attribs = {} if gid is None else {"gid": gid}
    lflf = FakeElement("LFLF", attribs)
    lflf.room_el = (
        FakeElement("ROOM", {"id": gid}) if room_present else None
    )
    lflf.rmda_el = (
        FakeElement("RMDA", {"id": gid}) if rmda_present else None
    )
    for element in (lflf.room_el, lflf.rmda_el):
        if element is not None:
            element.elements_by_tag = dict(elements_by_tag or {})
    return lflf


def make_room_elements(rmim=None, smap=None, obim=None):
    return {
        "RMIM": list(rmim or []),
        "SMAP": list(smap or []),
        "OBIM": list(obim or []),
    }


def run_main(rooms, argv=("9",), resources=None):
    lflfs = list(rooms)
    if resources is None:
        resources = [FakeResource(lflfs)]
    game = FakeGame(resources)

    fake_sputm = mock.Mock()

    def find(tag, parent):
        if tag == "ROOM":
            return getattr(parent, "room_el", None)
        if tag == "RMDA":
            return getattr(parent, "rmda_el", None)
        return None

    def findall(tag, parent):
        if parent is None:
            return []
        return list(getattr(parent, "elements_by_tag", {}).get(tag, []))

    fake_sputm.find.side_effect = find
    fake_sputm.findall.side_effect = findall

    fake_paths = mock.Mock()
    fake_paths.GAME_DIR = "/fake/game"
    open_mock = mock.Mock(return_value=game)

    with mock.patch.object(raum_ebenen, "paths", fake_paths):
        with mock.patch.object(raum_ebenen, "open_game_resource", open_mock):
            with mock.patch.object(
                raum_ebenen, "get_rooms", side_effect=lambda children: list(children)
            ):
                with mock.patch.object(raum_ebenen, "sputm", fake_sputm):
                    with mock.patch.object(
                        sys, "argv", ["raum_ebenen.py"] + list(argv)
                    ):
                        out = io.StringIO()
                        with contextlib.redirect_stdout(out):
                            rc = raum_ebenen.main()
    return rc, out.getvalue(), fake_sputm, open_mock, fake_paths


class TestRaumEbenen(unittest.TestCase):
    def test_raum_9_zaehlt_rmim_smap_obim_und_gibt_0(self):
        elements = make_room_elements(
            rmim=make_elements(2),
            smap=make_elements(1),
            obim=make_elements(3),
        )
        room = make_lflf(9, elements)
        rc, out, sputm, open_mock, paths_mock = run_main([room])

        self.assertEqual(rc, 0)
        self.assertIn("%-5s %2d" % ("RMIM", 2), out)
        self.assertIn("%-5s %2d" % ("SMAP", 1), out)
        self.assertIn("%-5s %2d" % ("OBIM", 3), out)
        open_mock.assert_called_once_with("/fake/game/COMI.LA0")

    def test_mehr_als_drei_elemente_nur_erste_drei_mit_details(self):
        rmim = make_elements(5, sizes=["10", "20", "30", "40", "50"])
        smap = make_elements(4, sizes=["11", "21", "31", "41"])
        obim = make_elements(5, sizes=["12", "22", "32", "42", "52"])
        room = make_lflf(9, make_room_elements(rmim, smap, obim))
        rc, out, *_ = run_main([room])

        self.assertEqual(rc, 0)
        detail_lines = [
            line for line in out.splitlines() if line.lstrip().startswith("size=")
        ]
        self.assertEqual(len(detail_lines), 9)
        self.assertIn("size=10", out)
        self.assertIn("size=30", out)
        self.assertNotIn("size=40", out)
        self.assertNotIn("size=50", out)
        self.assertNotIn("size=41", out)
        self.assertNotIn("size=52", out)

    def test_element_ohne_size_ergibt_size_none(self):
        room = make_lflf(9, make_room_elements(rmim=[make_element()]))
        rc, out, *_ = run_main([room])

        self.assertEqual(rc, 0)
        self.assertIn("size=None", out)

    def test_element_ohne_kinder_ergibt_leere_tags(self):
        room = make_lflf(
            9, make_room_elements(rmim=[make_element(size="123", child_tags=[])])
        )
        rc, out, *_ = run_main([room])

        self.assertEqual(rc, 0)
        self.assertIn("size=123  tags=[]", out)

    def test_tags_werden_sortiert_und_dedupliziert(self):
        element = make_element(size="99", child_tags=["B", "A", "B", "C"])
        room = make_lflf(9, make_room_elements(rmim=[element]))
        rc, out, *_ = run_main([room])

        self.assertEqual(rc, 0)
        self.assertIn("tags=['A', 'B', 'C']", out)

    def test_filter_raum_30_vor_raum_9_druckt_nur_raum_9(self):
        room30 = make_lflf(
            30,
            make_room_elements(
                rmim=make_elements(1, sizes=["300"]),
                smap=make_elements(1, sizes=["301"]),
            ),
        )
        room9 = make_lflf(
            9,
            make_room_elements(
                rmim=make_elements(1, sizes=["900"]),
                obim=make_elements(1, sizes=["902"]),
            ),
        )
        rc, out, *_ = run_main([room30, room9], argv=("9",))

        self.assertEqual(rc, 0)
        self.assertIn("size=900", out)
        self.assertIn("size=902", out)
        self.assertNotIn("size=300", out)
        self.assertNotIn("size=301", out)
        self.assertIn("%-5s %2d" % ("OBIM", 1), out)
        self.assertIn("%-5s %2d" % ("SMAP", 0), out)

    def test_erster_passender_raum_endet_ausgabe(self):
        room9_first = make_lflf(
            9, make_room_elements(rmim=make_elements(1, sizes=["first"]))
        )
        room9_second = make_lflf(
            9, make_room_elements(rmim=make_elements(1, sizes=["second"]))
        )
        rc, out, *_ = run_main([room9_first, room9_second], argv=("9",))

        self.assertEqual(rc, 0)
        self.assertIn("size=first", out)
        self.assertNotIn("size=second", out)

    def test_room_fehlt_rmda_fallback_wird_genutzt(self):
        elements = make_room_elements(rmim=make_elements(2, sizes=["1", "2"]))
        room = make_lflf(9, elements, room_present=False, rmda_present=True)
        rc, out, sputm, *_ = run_main([room])

        self.assertEqual(rc, 0)
        self.assertIn("%-5s %2d" % ("RMIM", 2), out)
        sputm.find.assert_any_call("ROOM", room)
        sputm.find.assert_any_call("RMDA", room)
        self.assertTrue(
            any(call.args[1] is room.rmda_el for call in sputm.findall.call_args_list)
        )

    def test_room_und_rmda_fehlen_kein_absturz(self):
        room = make_lflf(9, make_room_elements(), room_present=False)
        rc, out, sputm, *_ = run_main([room])

        self.assertEqual(rc, 0)
        self.assertIn("%-5s %2d" % ("RMIM", 0), out)
        self.assertTrue(
            all(call.args[1] is None for call in sputm.findall.call_args_list)
        )

    def test_nicht_vorhandener_raum_meldet_nicht_gefunden(self):
        room30 = make_lflf(30, make_room_elements(rmim=make_elements(1)))
        rc, out, *_ = run_main([room30], argv=("9",))

        self.assertEqual(rc, 1)
        self.assertIn("Raum nicht gefunden", out)
        self.assertNotIn("%-5s" % "RMIM", out)

    def test_fehlendes_gid_gilt_als_null(self):
        room = make_lflf(None, make_room_elements(rmim=make_elements(2)))
        rc, out, *_ = run_main([room], argv=("0",))

        self.assertEqual(rc, 0)
        self.assertIn("%-5s %2d" % ("RMIM", 2), out)

    def test_gid_none_gilt_als_null(self):
        room = make_lflf(None, make_room_elements(obim=make_elements(1)))
        room.attribs["gid"] = None
        rc, out, *_ = run_main([room], argv=("0",))

        self.assertEqual(rc, 0)
        self.assertIn("%-5s %2d" % ("OBIM", 1), out)

    def test_argv_ohne_raum_ergibt_index_error(self):
        room = make_lflf(9, make_room_elements(rmim=make_elements(1)))
        with self.assertRaises(IndexError):
            run_main([room], argv=())


if __name__ == "__main__":
    unittest.main()
