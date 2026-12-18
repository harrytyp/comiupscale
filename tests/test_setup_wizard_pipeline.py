#!/usr/bin/env python3
"""Selbsttests fuer setup_wizard/pipeline.py ohne echten Schritt- oder UI-Lauf.

Aufruf:  ./venv/bin/python3 tests/test_setup_wizard_pipeline.py
"""
import copy
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import setup_wizard  # noqa: E402

fake_ui = SimpleNamespace(
    info=lambda message, *a, **k: None,
    success=lambda message, *a, **k: None,
    warn=lambda message, *a, **k: None,
    error=lambda message, *a, **k: None,
    title_screen=lambda *a, **k: None,
    panel=lambda *a, **k: None,
    ask=lambda *a, **k: "",
    progress_bar=lambda *a, **k: None,
    done_message=lambda *a, **k: None,
    show_monkey=lambda *a, **k: None,
    insult=lambda *a, **k: None,
    confirm=lambda *a, **k: True,
    WOOD="#8B5E3C",
)
sys.modules["setup_wizard.ui"] = fake_ui
setup_wizard.ui = fake_ui

from setup_wizard import pipeline  # noqa: E402


class FakeInner:
    def __init__(self):
        self.tasks = {}
        self._next_id = 0
        self.updates = []
        self.advances = []

    def add_task(self, description, total=100, **kwargs):
        task_id = self._next_id
        self._next_id += 1
        self.tasks[task_id] = {
            "description": description,
            "total": total,
            **kwargs,
        }
        return task_id

    def update(self, task_id, *args, **kwargs):
        self.updates.append((task_id, args, kwargs))

    def advance(self, task_id, advance=1):
        self.advances.append((task_id, advance))


class FakeProgress(FakeInner):
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class ProgressProxyTest(unittest.TestCase):
    def test_add_task_returns_id_and_registers_task(self):
        inner = FakeInner()
        proxy = pipeline._ProgressProxy(inner, 3, lambda i, f: None)

        task_id = proxy.add_task("Arbeit", total=10)

        self.assertEqual(task_id, 0)
        self.assertIn(task_id, inner.tasks)
        self.assertEqual(inner.tasks[task_id]["description"], "Arbeit")
        self.assertEqual(proxy._tasks[task_id], {"total": 10, "completed": 0})

    def test_update_reports_fraction_and_clamps(self):
        inner = FakeInner()
        seen = []
        proxy = pipeline._ProgressProxy(
            inner, 2, lambda index, fraction: seen.append((index, fraction))
        )
        task_id = proxy.add_task("Arbeit", total=10)

        proxy.update(task_id, completed=5)
        proxy.update(task_id, completed=20)
        proxy.update(task_id, completed=-3)

        self.assertEqual(seen, [(2, 0.5), (2, 1.0), (2, 0.0)])
        self.assertEqual(len(inner.updates), 3)

    def test_advance_accumulates_and_reports_fraction(self):
        inner = FakeInner()
        seen = []
        proxy = pipeline._ProgressProxy(
            inner, 4, lambda index, fraction: seen.append((index, fraction))
        )
        task_id = proxy.add_task("Arbeit", total=10)

        proxy.advance(task_id, advance=2)
        proxy.advance(task_id, advance=4)
        proxy.advance(task_id, advance=100)

        self.assertEqual(seen, [(4, 0.2), (4, 0.6), (4, 1.0)])
        self.assertEqual(
            inner.advances, [(task_id, 2), (task_id, 4), (task_id, 100)]
        )

    def test_total_zero_emits_no_callback(self):
        inner = FakeInner()
        seen = []
        proxy = pipeline._ProgressProxy(
            inner, 0, lambda index, fraction: seen.append((index, fraction))
        )
        task_id = proxy.add_task("Ohne Total", total=0)

        proxy.update(task_id, completed=5)
        proxy.advance(task_id, advance=1)
        proxy.update(task_id, completed=1, total=0)

        self.assertEqual(seen, [])

    def test_unknown_task_id_emits_no_callback(self):
        inner = FakeInner()
        seen = []
        proxy = pipeline._ProgressProxy(
            inner, 1, lambda index, fraction: seen.append((index, fraction))
        )

        proxy.update(999, completed=5)
        proxy.advance(999, advance=1)

        self.assertEqual(seen, [])

    def test_add_task_aborts(self):
        inner = FakeInner()
        proxy = pipeline._ProgressProxy(inner, 0, None, should_abort=lambda: True)

        with self.assertRaises(pipeline.PipelineAborted):
            proxy.add_task("Arbeit", total=10)

        self.assertEqual(inner.tasks, {})

    def test_update_aborts(self):
        inner = FakeInner()
        abort = [False]
        proxy = pipeline._ProgressProxy(
            inner, 0, None, should_abort=lambda: abort[0]
        )
        task_id = proxy.add_task("Arbeit", total=10)
        abort[0] = True

        with self.assertRaises(pipeline.PipelineAborted):
            proxy.update(task_id, completed=5)

        self.assertEqual(inner.updates, [])

    def test_advance_aborts(self):
        inner = FakeInner()
        abort = [False]
        proxy = pipeline._ProgressProxy(
            inner, 0, None, should_abort=lambda: abort[0]
        )
        task_id = proxy.add_task("Arbeit", total=10)
        abort[0] = True

        with self.assertRaises(pipeline.PipelineAborted):
            proxy.advance(task_id, advance=1)

        self.assertEqual(inner.advances, [])


class RunTest(unittest.TestCase):
    def make_cfg(self):
        cfg = copy.deepcopy(pipeline.config.DEFAULT_CONFIG)
        cfg["mode"] = "express"
        cfg["game"]["path"] = ""
        return cfg

    def run_pipeline(self, steps, callbacks=None, progress=None):
        if progress is None:
            progress = FakeProgress()
        with mock.patch.object(pipeline, "PIPELINE_STEPS", steps), mock.patch.object(
            pipeline.ui, "progress_bar", return_value=progress
        ):
            return pipeline.run(self.make_cfg(), callbacks)

    def test_run_true_reports_ok(self):
        results = []

        def step(cfg, progress):
            return True

        self.run_pipeline(
            [("Erfolg", step)], {"result": lambda idx, status: results.append((idx, status))}
        )

        self.assertEqual(results, [(0, "ok")])

    def test_run_false_reports_skipped(self):
        results = []

        def step(cfg, progress):
            return False

        self.run_pipeline(
            [("Uebersprungen", step)],
            {"result": lambda idx, status: results.append((idx, status))},
        )

        self.assertEqual(results, [(0, "skipped")])

    def test_exception_with_error_callback_raises_pipeline_step_failed(self):
        errors = []
        results = []

        def boom(cfg, progress):
            raise ValueError("kaputt")

        callbacks = {
            "error": lambda message, step: errors.append((message, step)),
            "result": lambda idx, status: results.append((idx, status)),
        }

        with self.assertRaises(pipeline.PipelineStepFailed) as caught:
            self.run_pipeline([("Boom Schritt", boom)], callbacks)

        self.assertEqual(caught.exception.step, "Boom Schritt")
        self.assertIsInstance(caught.exception.cause, ValueError)
        self.assertEqual(str(caught.exception.cause), "kaputt")
        self.assertEqual(errors, [("kaputt", "Boom Schritt")])
        self.assertEqual(results, [])

    def test_abort_before_first_step_no_step_start(self):
        step_starts = []
        called = []

        def step(cfg, progress):
            called.append(True)
            return True

        callbacks = {
            "should_abort": lambda: True,
            "step_start": lambda idx, name, total: step_starts.append(
                (idx, name, total)
            ),
        }

        with self.assertRaises(pipeline.PipelineAborted):
            self.run_pipeline([("Nie gestartet", step)], callbacks)

        self.assertEqual(step_starts, [])
        self.assertEqual(called, [])

    def test_step_start_gets_index_name_total_in_order(self):
        starts = []

        def ok(cfg, progress):
            return True

        def skip(cfg, progress):
            return False

        steps = [("Erster", ok), ("Zweiter", skip)]
        callbacks = {
            "step_start": lambda idx, name, total: starts.append((idx, name, total)),
        }

        self.run_pipeline(steps, callbacks)

        self.assertEqual(starts, [(0, "Erster", 2), (1, "Zweiter", 2)])
        self.assertEqual([entry[0] for entry in starts], sorted(entry[0] for entry in starts))

    def test_log_callback_gets_ui_messages_and_restores_ui(self):
        original = {
            name: getattr(pipeline.ui, name)
            for name in ("info", "success", "warn", "error")
        }
        logs = []

        def step(cfg, progress):
            pipeline.ui.info("info-text")
            pipeline.ui.success("success-text")
            pipeline.ui.warn("warn-text")
            pipeline.ui.error("error-text")
            return True

        self.run_pipeline([("Meldungen", step)], {"log": logs.append})

        self.assertEqual(
            logs, ["info-text", "success-text", "warn-text", "error-text"]
        )
        for name, function in original.items():
            self.assertIs(getattr(pipeline.ui, name), function)


if __name__ == "__main__":
    unittest.main(verbosity=2)
