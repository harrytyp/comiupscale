#!/usr/bin/env python3
"""Tests for setup_wizard.bridge without touching the real pipeline."""

import contextlib
import io
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import setup_wizard

if "setup_wizard.ui" not in sys.modules:
    ui_stub = types.ModuleType("setup_wizard.ui")
    ui_stub.__doc__ = "Stub so pipeline import does not require pyfiglet."
    sys.modules["setup_wizard.ui"] = ui_stub
    setup_wizard.ui = ui_stub

from setup_wizard import bridge


def parse_events(output):
    return [json.loads(line) for line in output.getvalue().splitlines()]


def fake_config(*_args, **_kwargs):
    return {"mode": "express", "game": {"path": ""}}


class JsonEmitterTests(unittest.TestCase):
    def test_emit_writes_one_compact_line_with_trailing_newline(self):
        stream = io.StringIO()
        emitter = bridge.JsonEmitter(stream)

        emitter.emit({"type": "log", "message": "Bäume & Straße"})

        self.assertEqual(
            stream.getvalue(),
            '{"type":"log","message":"Bäume & Straße"}\n',
        )

    def test_two_emit_calls_write_two_lines(self):
        stream = io.StringIO()
        emitter = bridge.JsonEmitter(stream)

        emitter.emit({"type": "step_start", "index": 0, "name": "Start", "total": 1})
        emitter.emit({"type": "done", "status": "ok", "exit": 0})

        lines = stream.getvalue().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(
            [json.loads(line) for line in lines],
            [
                {"type": "step_start", "index": 0, "name": "Start", "total": 1},
                {"type": "done", "status": "ok", "exit": 0},
            ],
        )


class ParserTests(unittest.TestCase):
    REQUIRED = {
        "--config": "cfg.yaml",
        "--target": "/tmp/ziel",
        "--json-events": None,
    }

    def test_parser_requires_config_target_and_json_events(self):
        for missing in ("--config", "--target", "--json-events"):
            argv = []
            for flag, value in self.REQUIRED.items():
                if flag == missing:
                    continue
                argv.append(flag)
                if value is not None:
                    argv.append(value)
            with self.subTest(missing=missing):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit):
                        bridge.build_parser().parse_args(argv)

    def test_parser_accepts_complete_args_without_abort_file(self):
        args = bridge.build_parser().parse_args(
            ["--config", "cfg.yaml", "--target", "/tmp/ziel", "--json-events"]
        )

        self.assertEqual(args.config, "cfg.yaml")
        self.assertEqual(args.target, "/tmp/ziel")
        self.assertTrue(args.json_events)
        self.assertIsNone(args.abort_file)


class CallbackTests(unittest.TestCase):
    def setUp(self):
        self.stream = io.StringIO()
        self.emitter = bridge.JsonEmitter(self.stream)
        self.callbacks = bridge._make_callbacks(self.emitter, None)

    def test_step_start_emits_expected_event(self):
        self.callbacks["step_start"](2, "Deploy", 13)

        self.assertEqual(
            parse_events(self.stream),
            [{"type": "step_start", "index": 2, "name": "Deploy", "total": 13}],
        )

    def test_progress_emits_expected_event(self):
        self.callbacks["progress"](4, 0.75)

        self.assertEqual(
            parse_events(self.stream),
            [{"type": "progress", "index": 4, "fraction": 0.75}],
        )

    def test_result_emits_expected_event(self):
        self.callbacks["result"](4, "skipped")

        self.assertEqual(
            parse_events(self.stream),
            [{"type": "result", "index": 4, "status": "skipped"}],
        )

    def test_log_emits_expected_event(self):
        self.callbacks["log"]("Hallo Welt")

        self.assertEqual(
            parse_events(self.stream),
            [{"type": "log", "message": "Hallo Welt"}],
        )

    def test_error_emits_expected_event(self):
        self.callbacks["error"]("kaputt", "Deploy")

        self.assertEqual(
            parse_events(self.stream),
            [{"type": "error", "message": "kaputt", "step": "Deploy"}],
        )

    def test_should_abort_without_path_is_false(self):
        self.assertFalse(self.callbacks["should_abort"]())

    def test_should_abort_follows_path_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            abort_path = Path(tmp) / "abort"
            callbacks = bridge._make_callbacks(self.emitter, abort_path)
            self.assertFalse(callbacks["should_abort"]())

            abort_path.write_text("stopp", encoding="utf-8")
            self.assertTrue(callbacks["should_abort"]())


class MainTests(unittest.TestCase):
    ARGV = ["--config", "cfg.yaml", "--target", "/tmp/ziel", "--json-events"]

    def run_main(self, run_side_effect, load_side_effect=fake_config):
        stdout = io.StringIO()
        with mock.patch.object(bridge.config, "load", side_effect=load_side_effect):
            with mock.patch.object(bridge.pipeline, "run", side_effect=run_side_effect) as run_mock:
                rc = bridge.main(self.ARGV, stdout=stdout)
        return rc, parse_events(stdout), run_mock

    def test_main_success_returns_zero_and_emits_done_ok(self):
        rc, events, run_mock = self.run_main(lambda cfg, callbacks=None: None)

        self.assertEqual(rc, 0)
        self.assertEqual(events, [{"type": "done", "status": "ok", "exit": 0}])
        run_mock.assert_called_once()
        cfg = run_mock.call_args.args[0]
        self.assertEqual(cfg["mode"], "express")
        self.assertEqual(cfg["install"]["ziel"], "/tmp/ziel")
        self.assertIn("callbacks", run_mock.call_args.kwargs)

    def test_main_aborted_returns_two_and_emits_aborted(self):
        def raise_aborted(cfg, callbacks=None):
            raise bridge.pipeline.PipelineAborted("stopp")

        rc, events, _ = self.run_main(raise_aborted)

        self.assertEqual(rc, 2)
        self.assertEqual(events, [{"type": "done", "status": "aborted", "exit": 2}])

    def test_main_step_failed_returns_one_and_emits_failed(self):
        def raise_step_failed(cfg, callbacks=None):
            raise bridge.pipeline.PipelineStepFailed("Deploy", RuntimeError("kaputt"))

        rc, events, _ = self.run_main(raise_step_failed)

        self.assertEqual(rc, 1)
        self.assertEqual(events, [{"type": "done", "status": "failed", "exit": 1}])

    def test_main_generic_exception_returns_one_with_pipeline_error(self):
        def raise_generic(cfg, callbacks=None):
            raise ValueError("unerwartet")

        rc, events, _ = self.run_main(raise_generic)

        self.assertEqual(rc, 1)
        self.assertEqual(
            events,
            [
                {"type": "error", "message": "unerwartet", "step": "pipeline"},
                {"type": "done", "status": "failed", "exit": 1},
            ],
        )

    def test_main_config_load_exception_returns_one_with_config_error(self):
        def broken_load(_path):
            raise RuntimeError("config kaputt")

        rc, events, run_mock = self.run_main(
            lambda cfg, callbacks=None: None,
            load_side_effect=broken_load,
        )

        self.assertEqual(rc, 1)
        self.assertEqual(
            events,
            [
                {"type": "error", "message": "config kaputt", "step": "config"},
                {"type": "done", "status": "failed", "exit": 1},
            ],
        )
        run_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
