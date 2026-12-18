#!/usr/bin/env python3
"""Regeln von scripts/issue_autopilot.py ohne Netz und ohne gh festhalten."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import issue_autopilot  # noqa: E402


class IssueAutopilotTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.base = self.tmp / "autopilot"
        self.state = self.base / "state.json"
        self.done = self.base / "done.json"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_load_done_ohne_datei_leer(self) -> None:
        with mock.patch.object(issue_autopilot, "DONE", self.done):
            self.assertEqual(issue_autopilot.load_done(), {})

    def test_load_done_kanonisches_format(self) -> None:
        self.base.mkdir(parents=True, exist_ok=True)
        self.done.write_text(json.dumps({"65": {}}))
        with mock.patch.object(issue_autopilot, "DONE", self.done):
            self.assertEqual(issue_autopilot.load_done(), {"65": {}})

    def test_load_done_verschachteltes_objekt(self) -> None:
        self.base.mkdir(parents=True, exist_ok=True)
        self.done.write_text(json.dumps({"done": {"65": {}}}))
        with mock.patch.object(issue_autopilot, "DONE", self.done):
            self.assertEqual(issue_autopilot.load_done(), {"65": {}})

    def test_load_done_reine_liste(self) -> None:
        self.base.mkdir(parents=True, exist_ok=True)
        self.done.write_text(json.dumps([65, 5]))
        with mock.patch.object(issue_autopilot, "DONE", self.done):
            self.assertEqual(issue_autopilot.load_done(), {"65": {}, "5": {}})

    def test_load_done_verschachtelte_liste(self) -> None:
        self.base.mkdir(parents=True, exist_ok=True)
        self.done.write_text(json.dumps({"done": [65]}))
        with mock.patch.object(issue_autopilot, "DONE", self.done):
            self.assertEqual(issue_autopilot.load_done(), {"65": {}})

    def test_load_done_kaputtes_json_wirft_runtimeerror(self) -> None:
        self.base.mkdir(parents=True, exist_ok=True)
        self.done.write_text("{kaputt")
        with mock.patch.object(issue_autopilot, "DONE", self.done):
            with self.assertRaises(RuntimeError) as ctx:
                issue_autopilot.load_done()
        self.assertIn(str(self.done), str(ctx.exception))

    def test_load_done_text_wirft_runtimeerror(self) -> None:
        self.base.mkdir(parents=True, exist_ok=True)
        self.done.write_text(json.dumps("text"))
        with mock.patch.object(issue_autopilot, "DONE", self.done):
            with self.assertRaises(RuntimeError):
                issue_autopilot.load_done()

    def test_save_done_und_load_done_umkehrbar(self) -> None:
        with mock.patch.object(issue_autopilot, "BASE", self.base), \
                mock.patch.object(issue_autopilot, "DONE", self.done):
            issue_autopilot.save_done({"65": {"rc": 0, "committed": True}, "5": {}})
            self.assertTrue(self.done.exists())
            self.assertEqual(
                issue_autopilot.load_done(),
                {"65": {"rc": 0, "committed": True}, "5": {}},
            )

    def test_save_done_format_indent_und_neuezeile(self) -> None:
        with mock.patch.object(issue_autopilot, "BASE", self.base), \
                mock.patch.object(issue_autopilot, "DONE", self.done):
            issue_autopilot.save_done({"65": {}})
            raw = self.done.read_text()
        self.assertEqual(raw, json.dumps({"65": {}}, indent=1, ensure_ascii=False) + "\n")

    def test_load_state_ohne_datei_leer(self) -> None:
        with mock.patch.object(issue_autopilot, "STATE", self.state):
            self.assertEqual(issue_autopilot.load_state(), {})

    def test_load_state_liefert_dateiinhalt(self) -> None:
        self.base.mkdir(parents=True, exist_ok=True)
        payload = {"done": {"11": {}}, "phase": "lauf"}
        self.state.write_text(json.dumps(payload))
        with mock.patch.object(issue_autopilot, "STATE", self.state):
            self.assertEqual(issue_autopilot.load_state(), payload)

    def test_build_queue_bekannt_vor_neu_perf_zuletzt(self) -> None:
        issues = [(1, "a"), (9, "b"), (31, "c"), (99, "d"), (2, "e")]
        with mock.patch.object(issue_autopilot, "fetch_open_issues", return_value=issues):
            queue = issue_autopilot.build_queue({})
        self.assertEqual(queue, [31, 1, 99, 2, 9])

    def test_build_queue_erledigte_nummern_fehlen(self) -> None:
        issues = [(1, "a"), (9, "b"), (31, "c"), (99, "d"), (2, "e")]
        with mock.patch.object(issue_autopilot, "fetch_open_issues", return_value=issues):
            queue = issue_autopilot.build_queue({"31": {}})
        self.assertEqual(queue, [1, 99, 2, 9])
        self.assertNotIn(31, queue)

    def test_build_queue_ohne_argument_laedt_done(self) -> None:
        issues = [(1, "a"), (9, "b"), (31, "c"), (99, "d"), (2, "e")]
        with mock.patch.object(issue_autopilot, "load_done", return_value={"31": {}}), \
                mock.patch.object(issue_autopilot, "fetch_open_issues", return_value=issues):
            queue = issue_autopilot.build_queue()
        self.assertEqual(queue, [1, 99, 2, 9])

    def test_priority_24_eindeutig_und_perf_teilmenge(self) -> None:
        self.assertEqual(len(issue_autopilot.PRIORITY), 24)
        self.assertEqual(len(set(issue_autopilot.PRIORITY)), 24)
        self.assertTrue(issue_autopilot.PERF.issubset(set(issue_autopilot.PRIORITY)))

    def test_gh_bin_liefert_string(self) -> None:
        with mock.patch.object(issue_autopilot.shutil, "which", return_value="/usr/bin/gh"):
            self.assertIsInstance(issue_autopilot.gh_bin(), str)
        self.assertIsInstance(issue_autopilot.gh_bin(), str)


if __name__ == "__main__":
    unittest.main()
