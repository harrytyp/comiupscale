#!/usr/bin/env python3
"""Selbsttests fuer setup_wizard/pipeline.py ohne echten Schritt- oder UI-Lauf.

Aufruf:  ./venv/bin/python3 tests/test_setup_wizard_pipeline.py
"""
import copy
import hashlib
import json
import os
import sys
import tempfile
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


class VersionStepTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = self._tmp.name
        self.hd = os.path.join(self.tmp, "hd")
        os.makedirs(self.hd)
        self.cfg = copy.deepcopy(pipeline.config.DEFAULT_CONFIG)
        self.cfg["mode"] = "express"

    def tearDown(self):
        self._tmp.cleanup()

    def write_catalog(self, entries):
        path = os.path.join(self.tmp, "hd_versions.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"schema": 1, "versions": entries}, handle)
        return path

    def complete_entry(self, version):
        return {
            "version": version,
            "complete": True,
            "recipe": [{
                "size": 10,
                "sha256": "a" * 64,
            }],
        }

    def write_hd_json(self, version):
        path = os.path.join(self.hd, "hd.json")
        data = {
            "schema": 1,
            "name": "fixture",
            "title": "Fixture",
            "version": version,
            "scale": 4,
            "manifest_sha256": "old",
        }
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        return path

    def call_step(self, catalog):
        messages = {"info": [], "success": [], "warn": [], "error": []}
        with mock.patch.object(pipeline.ui, "info", side_effect=messages["info"].append), \
                mock.patch.object(pipeline.ui, "success", side_effect=messages["success"].append), \
                mock.patch.object(pipeline.ui, "warn", side_effect=messages["warn"].append), \
                mock.patch.object(pipeline.ui, "error", side_effect=messages["error"].append), \
                mock.patch.object(pipeline.urllib.request, "urlopen",
                                  side_effect=AssertionError("network request attempted")):
            result = pipeline.step_versions(
                self.cfg, FakeProgress(), target_dir=self.hd, catalog_path=catalog)
        return result, messages

    def test_update_available_without_network_or_write(self):
        hd_json = self.write_hd_json("1.0.9")
        catalog = self.write_catalog([
            self.complete_entry("1.0.10"),
            {"version": "1.0.11", "complete": False, "recipe": []},
        ])

        result, messages = self.call_step(catalog)

        self.assertTrue(result)
        self.assertTrue(any("Update verfuegbar auf 1.0.10" in line
                            for line in messages["warn"]), messages["warn"])
        self.assertTrue(any("1.0.11" in line and "unvollstaendig" in line
                            for line in messages["info"]), messages["info"])
        with open(hd_json, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["version"], "1.0.9")

    def test_current_version_reports_up_to_date(self):
        self.write_hd_json("1.0.10")
        catalog = self.write_catalog([self.complete_entry("1.0.10")])

        result, messages = self.call_step(catalog)

        self.assertTrue(result)
        self.assertTrue(any("1.0.10: aktuell" in line
                            for line in messages["success"]), messages["success"])
        self.assertFalse(any("Update verfuegbar" in line
                             for line in messages["warn"]), messages["warn"])

    def test_patch_markers_update_placeholder_atomically(self):
        hd_json = self.write_hd_json("0.0.0")
        with open(os.path.join(self.hd, ".patches"), "w", encoding="utf-8") as handle:
            handle.write("hd_assets_v1.0.10.zip\n")
        catalog = self.write_catalog([self.complete_entry("1.0.10")])

        result, messages = self.call_step(catalog)

        self.assertTrue(result)
        self.assertTrue(any("Platzhalterversion 0.0.0" in line
                            for line in messages["warn"]), messages["warn"])
        self.assertTrue(any("hd.json Version auf 1.0.10 aktualisiert" in line
                            for line in messages["info"]), messages["info"])
        self.assertFalse(os.path.exists(hd_json + ".tmp"))
        with open(hd_json, encoding="utf-8") as handle:
            data = json.load(handle)
        expected = json.dumps(
            {key: value for key, value in data.items() if key != "manifest_sha256"},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
        self.assertEqual(data["version"], "1.0.10")
        self.assertEqual(data["manifest_sha256"], hashlib.sha256(expected).hexdigest())

    def test_failed_replace_keeps_old_file_and_removes_tmp(self):
        hd_json = self.write_hd_json("0.0.0")
        with open(os.path.join(self.hd, ".patches"), "w", encoding="utf-8") as handle:
            handle.write("hd_assets_v1.0.10.zip\n")
        catalog = self.write_catalog([self.complete_entry("1.0.10")])

        with mock.patch.object(pipeline.os, "replace",
                               side_effect=OSError("replace failed")):
            result, messages = self.call_step(catalog)

        self.assertTrue(result)
        self.assertTrue(any("nicht atomar geschrieben" in line
                            for line in messages["warn"]), messages["warn"])
        self.assertFalse(os.path.exists(hd_json + ".tmp"))
        with open(hd_json, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["version"], "0.0.0")

    def test_missing_catalog_warns_and_skips(self):
        result, messages = self.call_step(os.path.join(self.tmp, "missing.json"))

        self.assertFalse(result)
        self.assertTrue(any("nicht lesbar" in line
                            for line in messages["warn"]), messages["warn"])

    def test_complete_without_size_and_sha_is_not_offered(self):
        self.write_hd_json("1.0.9")
        catalog = self.write_catalog([
            {"version": "1.0.10", "complete": True,
             "recipe": [{"size": 0, "sha256": "not-a-sha"}]},
        ])

        result, messages = self.call_step(catalog)

        self.assertFalse(result)
        self.assertTrue(any("keine vollstaendige Version" in line
                            for line in messages["warn"]), messages["warn"])


class MusicStepTest(unittest.TestCase):
    CUE_MAP = {
        "100-A~1IMX": {"ost": "ost_01_One.wav"},
        "101-B~1IMX": {"ost": "ost_02_Two.wav"},
        "102-C~1IMX": {"ost": "ost_03_Three.wav"},
    }

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = self._tmp.name
        self.hd = os.path.join(self.tmp, "hd")
        self.audio = os.path.join(self.hd, "audio")
        os.makedirs(self.audio)
        self.cfg = copy.deepcopy(pipeline.config.DEFAULT_CONFIG)
        self.cfg["mode"] = "express"
        self.cfg["music"] = {"enabled": True, "ost_dir": ""}

    def tearDown(self):
        self._tmp.cleanup()

    def write_map(self, data=None):
        path = os.path.join(self.tmp, "hq_music_map.json")
        with open(path, "w", encoding="utf-8") as handle:
            if isinstance(data, str):
                handle.write(data)
            else:
                json.dump(self.CUE_MAP if data is None else data, handle)
        return path

    def write_script(self):
        path = os.path.join(self.tmp, "convert_ost.py")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("#!/usr/bin/env python3\n")
        return path

    def make_ost(self, names):
        ost_dir = os.path.join(self.tmp, "ost")
        os.makedirs(ost_dir, exist_ok=True)
        for name in names:
            open(os.path.join(ost_dir, name), "wb").close()
        return ost_dir

    def call_step(self, map_path, ost_dir="", script=None, which=None, run=None):
        messages = {"info": [], "success": [], "warn": [], "error": []}
        runner = (mock.Mock(side_effect=AssertionError("subprocess ran unexpectedly"))
                  if run is None else mock.Mock(side_effect=run))
        with mock.patch.object(pipeline.ui, "info", side_effect=messages["info"].append), \
                mock.patch.object(pipeline.ui, "success", side_effect=messages["success"].append), \
                mock.patch.object(pipeline.ui, "warn", side_effect=messages["warn"].append), \
                mock.patch.object(pipeline.ui, "error", side_effect=messages["error"].append), \
                mock.patch.object(pipeline.shutil, "which", return_value=which), \
                mock.patch.object(pipeline.subprocess, "run", runner), \
                mock.patch.object(pipeline.urllib.request, "urlopen",
                                  side_effect=AssertionError("network request attempted")):
            result = pipeline.step_music(
                self.cfg, FakeProgress(), target_dir=self.hd,
                map_path=map_path, ost_dir=ost_dir, convert_script=script)
        return result, messages, runner

    def test_reports_installed_coverage_without_ost_or_network(self):
        open(os.path.join(self.audio, "01 One.wav"), "wb").close()
        map_path = self.write_map()

        result, messages, runner = self.call_step(map_path)

        self.assertTrue(result)
        self.assertTrue(any("1/3 Cues" in line and self.audio in line
                            for line in messages["info"]), messages["info"])
        runner.assert_not_called()

    def test_disabled_music_is_skipped(self):
        self.cfg["music"]["enabled"] = False
        map_path = self.write_map()

        result, messages, runner = self.call_step(map_path)

        self.assertFalse(result)
        self.assertTrue(any("deaktiviert" in line for line in messages["info"]))
        runner.assert_not_called()

    def test_missing_map_warns_and_skips(self):
        result, messages, _runner = self.call_step(os.path.join(self.tmp, "missing.json"))

        self.assertFalse(result)
        self.assertTrue(any("nicht lesbar" in line for line in messages["warn"]))

    def test_invalid_json_map_warns_and_skips(self):
        map_path = self.write_map("{not json")

        result, messages, _runner = self.call_step(map_path)

        self.assertFalse(result)
        self.assertTrue(any("kein gueltiges JSON" in line
                            for line in messages["warn"]), messages["warn"])

    def test_cue_without_ost_warns_and_skips(self):
        map_path = self.write_map({"100-A~1IMX": {"offset_sec": 0}})

        result, messages, _runner = self.call_step(map_path)

        self.assertFalse(result)
        self.assertTrue(any("Cue 100-A~1IMX hat kein ost" in line
                            for line in messages["warn"]), messages["warn"])

    def test_missing_ost_folder_warns(self):
        map_path = self.write_map()

        result, messages, _runner = self.call_step(
            map_path, ost_dir=os.path.join(self.tmp, "does-not-exist"))

        self.assertFalse(result)
        self.assertTrue(any("OST-Ordner nicht gefunden" in line
                            for line in messages["warn"]), messages["warn"])

    def test_no_matching_ost_files_warns(self):
        map_path = self.write_map()
        ost_dir = self.make_ost([])

        result, messages, _runner = self.call_step(map_path, ost_dir=ost_dir)

        self.assertFalse(result)
        self.assertTrue(any("keine passenden FLAC/MP3-Dateien" in line
                            for line in messages["warn"]), messages["warn"])

    def test_missing_ffmpeg_warns_without_running_converter(self):
        map_path = self.write_map()
        ost_dir = self.make_ost(["01_One.flac"])
        script = self.write_script()

        result, messages, runner = self.call_step(
            map_path, ost_dir=ost_dir, script=script, which=None)

        self.assertFalse(result)
        self.assertTrue(any("1/3 OST-Quellen" in line
                            for line in messages["info"]), messages["info"])
        self.assertTrue(any("ffmpeg fehlt" in line
                            for line in messages["warn"]), messages["warn"])
        runner.assert_not_called()

    def test_missing_convert_script_warns(self):
        map_path = self.write_map()
        ost_dir = self.make_ost(["01_One.flac"])

        result, messages, runner = self.call_step(
            map_path, ost_dir=ost_dir,
            script=os.path.join(self.tmp, "missing_convert.py"))
        self.assertFalse(result)
        self.assertTrue(any("convert_ost.py nicht gefunden" in line
                            for line in messages["warn"]), messages["warn"])
        runner.assert_not_called()

    def test_conversion_updates_coverage_and_keeps_existing_wav(self):
        map_path = self.write_map()
        ost_dir = self.make_ost(["01_One.flac", "02 Two.flac"])
        script = self.write_script()
        existing = os.path.join(self.audio, "01 One.wav")
        with open(existing, "wb") as handle:
            handle.write(b"USER-KEEP-WAV")

        def fake_run(args, **kwargs):
            self.assertEqual(args[1], script)
            self.assertEqual(args[2], ost_dir)
            self.assertEqual(args[3], self.tmp)
            with open(os.path.join(self.audio, "02 Two.wav"), "wb") as handle:
                handle.write(b"FAKE-WAV")
            return SimpleNamespace(returncode=0,
                                   stdout="Converted 1 tracks\n", stderr="")

        result, messages, runner = self.call_step(
            map_path, ost_dir=ost_dir, script=script,
            which="/fake/ffmpeg", run=fake_run)

        self.assertTrue(result, messages)
        runner.assert_called_once()
        self.assertTrue(any("2/3 Cues" in line
                            for line in messages["success"]), messages["success"])
        self.assertTrue(any("Converted 1 tracks" in line
                            for line in messages["info"]), messages["info"])
        with open(existing, "rb") as handle:
            self.assertEqual(handle.read(), b"USER-KEEP-WAV")

    def test_conversion_failure_warns_clearly(self):
        map_path = self.write_map()
        ost_dir = self.make_ost(["01_One.flac"])
        script = self.write_script()

        result, messages, runner = self.call_step(
            map_path, ost_dir=ost_dir, script=script,
            which="/fake/ffmpeg",
            run=lambda args, **kwargs: SimpleNamespace(
                returncode=1, stdout="", stderr="ffmpeg failed boom"))

        self.assertFalse(result)
        runner.assert_called_once()
        self.assertTrue(any("fehlgeschlagen (exit 1)" in line and "boom" in line
                            for line in messages["warn"]), messages["warn"])

    def test_complete_coverage_skips_conversion(self):
        map_path = self.write_map()
        ost_dir = self.make_ost(["01_One.flac", "02_Two.flac", "03_Three.mp3"])
        for name in ("01 One.wav", "02 Two.wav", "03 Three.wav"):
            open(os.path.join(self.audio, name), "wb").close()
        script = self.write_script()

        result, messages, runner = self.call_step(
            map_path, ost_dir=ost_dir, script=script, which="/fake/ffmpeg")

        self.assertTrue(result)
        self.assertTrue(any("3/3 Cues" in line and "komplett" in line
                            for line in messages["success"]), messages["success"])
        runner.assert_not_called()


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
