#!/usr/bin/env python3
"""Contract tests for the launcher JSON bridge (phase 6.2).

Run with: python3 tests/test_launcher_contract.py

The tests monkeypatch the step list and UI so no real pipeline work runs.
"""

import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from setup_wizard import bridge, config, pipeline  # noqa: E402


class NullProgress:
    def __init__(self):
        self._next = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def add_task(self, description, total=100, **kwargs):
        self._next += 1
        return self._next

    def update(self, task_id, *args, **kwargs):
        return None

    def advance(self, task_id, advance=1):
        return None


class FakeUI:
    WOOD = "wood"

    def __init__(self):
        self.logs = []

    def title_screen(self):
        pass

    def panel(self, *args, **kwargs):
        pass

    def progress_bar(self, description, total, transient=False):
        return NullProgress()

    def ask(self, text, default=None):
        return default or ""

    def confirm(self, text, default=True):
        return default

    def info(self, text):
        self.logs.append(("info", text))

    def success(self, text):
        self.logs.append(("success", text))

    def warn(self, text):
        self.logs.append(("warn", text))

    def error(self, text):
        self.logs.append(("error", text))

    def insult(self):
        pass

    def done_message(self):
        pass

    def show_monkey(self):
        pass


class LauncherContractTest(unittest.TestCase):
    def setUp(self):
        self._old_steps = pipeline.PIPELINE_STEPS
        self._old_ui = pipeline.ui
        pipeline.ui = FakeUI()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._restore_pipeline)
        self.addCleanup(self._tmp.cleanup)
        self.config_path = os.path.join(self._tmp.name, "config.yaml")
        with open(self.config_path, "w", encoding="utf-8") as fh:
            fh.write(
                "mode: express\n"
                "install:\n"
                "  ziel: \"\"\n"
            )
        self.target = os.path.join(self._tmp.name, "target")

    def _restore_pipeline(self):
        pipeline.PIPELINE_STEPS = self._old_steps
        pipeline.ui = self._old_ui

    def _run_bridge(self, steps=None, abort_file=None):
        if steps is not None:
            pipeline.PIPELINE_STEPS = steps
        out = io.StringIO()
        argv = [
            "--config", self.config_path,
            "--target", self.target,
            "--json-events",
        ]
        if abort_file is not None:
            argv += ["--abort-file", abort_file]
        code = bridge.main(argv, stdout=out)
        events = [
            json.loads(line)
            for line in out.getvalue().splitlines()
            if line.strip()
        ]
        return code, events

    def test_thirteen_steps_emit_ordered_events_progress_and_logs(self):
        seen = []
        target_seen = []

        def make_step(index):
            def step(cfg, progress):
                seen.append(index)
                target_seen.append(cfg["install"]["ziel"])
                task = progress.add_task("work", total=100)
                progress.update(task, completed=42 if index == 0 else 100)
                pipeline.ui.info("log %d" % index)
                return False if index == 5 else True
            return step

        steps = [("Step %02d" % i, make_step(i)) for i in range(13)]
        code, events = self._run_bridge(steps)

        self.assertEqual(code, 0)
        self.assertEqual(seen, list(range(13)))
        self.assertEqual(target_seen, [os.path.abspath(self.target)] * 13)

        starts = [e for e in events if e["type"] == "step_start"]
        self.assertEqual([e["index"] for e in starts], list(range(13)))
        self.assertEqual([e["name"] for e in starts], [n for n, _ in steps])
        self.assertTrue(all(e["total"] == 13 for e in starts))

        results = [e for e in events if e["type"] == "result"]
        self.assertEqual([e["index"] for e in results], list(range(13)))
        self.assertTrue(all(e["status"] in ("ok", "skipped") for e in results))
        self.assertEqual(results[5]["status"], "skipped")
        self.assertTrue(
            all(e["status"] == "ok" for i, e in enumerate(results) if i != 5)
        )

        progress = [e for e in events if e["type"] == "progress"]
        self.assertTrue(progress)
        first_progress = [e for e in progress if e["index"] == 0]
        self.assertTrue(first_progress)
        self.assertAlmostEqual(first_progress[0]["fraction"], 0.42, places=6)

        logs = [e for e in events if e["type"] == "log"]
        self.assertEqual(
            [e["message"] for e in logs], ["log %d" % i for i in range(13)]
        )

        self.assertEqual(events[-1], {"type": "done", "status": "ok", "exit": 0})

    def test_step_failure_emits_error_and_failed_done(self):
        after_called = []

        def failing_step(cfg, progress):
            raise RuntimeError("boom")

        def after_step(cfg, progress):
            after_called.append(True)

        steps = [("Failing", failing_step), ("After", after_step)]
        code, events = self._run_bridge(steps)

        self.assertNotEqual(code, 0)
        self.assertFalse(after_called)
        errors = [e for e in events if e["type"] == "error"]
        self.assertEqual(len(errors), 1)
        self.assertIn("boom", errors[0]["message"])
        self.assertEqual(errors[0]["step"], "Failing")
        self.assertEqual(
            events[-1], {"type": "done", "status": "failed", "exit": 1}
        )

    def test_abort_sentinel_ends_run_cleanly(self):
        abort_path = os.path.join(self._tmp.name, "abort")
        calls = []

        def first(cfg, progress):
            calls.append(0)
            with open(abort_path, "w", encoding="utf-8") as fh:
                fh.write("stop\n")
            return True

        def second(cfg, progress):
            calls.append(1)
            return True

        steps = [("First", first), ("Second", second), ("Third", first)]
        code, events = self._run_bridge(steps, abort_file=abort_path)

        self.assertNotEqual(code, 0)
        self.assertEqual(calls, [0])
        starts = [e for e in events if e["type"] == "step_start"]
        self.assertEqual([e["index"] for e in starts], [0])
        self.assertEqual(
            events[-1], {"type": "done", "status": "aborted", "exit": 2}
        )

    def test_abort_sentinel_present_before_start(self):
        abort_path = os.path.join(self._tmp.name, "abort-pre")
        with open(abort_path, "w", encoding="utf-8") as fh:
            fh.write("stop\n")
        calls = []

        def step(cfg, progress):
            calls.append(True)
            return True

        code, events = self._run_bridge([("First", step)], abort_file=abort_path)

        self.assertNotEqual(code, 0)
        self.assertEqual(calls, [])
        self.assertFalse(any(e["type"] == "step_start" for e in events))
        self.assertEqual(
            events[-1], {"type": "done", "status": "aborted", "exit": 2}
        )

    def test_existing_pipeline_run_without_callbacks_unchanged(self):
        called = []

        def step(cfg, progress):
            called.append(True)
            return True

        pipeline.PIPELINE_STEPS = [("One", step), ("Two", step)]
        cfg = config.load()

        import inspect
        params = list(inspect.signature(pipeline.run).parameters)
        self.assertEqual(params[:2], ["cfg", "callbacks"])
        self.assertIsNone(inspect.signature(pipeline.run).parameters["callbacks"].default)

        pipeline.run(cfg)
        self.assertEqual(len(called), 2)

    def test_exactly_one_pipeline_module_exists(self):
        modules = []
        for base in ("setup_wizard", "launcher", "scripts"):
            base_path = os.path.join(ROOT, base)
            if not os.path.isdir(base_path):
                continue
            for current, dirs, files in os.walk(base_path):
                dirs[:] = [d for d in dirs if d not in (".git", "target", "build")]
                for name in files:
                    if name.endswith(".py") and "pipeline" in name.lower():
                        modules.append(
                            os.path.relpath(os.path.join(current, name), ROOT)
                        )
        self.assertEqual(sorted(modules), ["setup_wizard/pipeline.py"])

        definitions = []
        for base in ("setup_wizard", "launcher", "scripts"):
            base_path = os.path.join(ROOT, base)
            if not os.path.isdir(base_path):
                continue
            for current, dirs, files in os.walk(base_path):
                dirs[:] = [d for d in dirs if d not in (".git", "target", "build")]
                for name in files:
                    if not name.endswith(".py"):
                        continue
                    path = os.path.join(current, name)
                    with open(path, encoding="utf-8") as fh:
                        text = fh.read()
                    if re.search(r"^\s*PIPELINE_STEPS\s*=", text, re.M):
                        definitions.append(os.path.relpath(path, ROOT))
        self.assertEqual(definitions, ["setup_wizard/pipeline.py"])

    def test_bridge_has_no_second_pipeline_or_getenv(self):
        bridge_path = os.path.join(ROOT, "setup_wizard", "bridge.py")
        with open(bridge_path, encoding="utf-8") as fh:
            source = fh.read()
        self.assertNotIn("getenv", source)
        self.assertNotIn("PIPELINE_STEPS =", source)
        self.assertIn("pipeline.run(cfg, callbacks=callbacks)", source)

    def test_setup_version_still_works(self):
        result = subprocess.run(
            [sys.executable, os.path.join(ROOT, "setup.py"), "--version"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("COMI Upscaled v", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
