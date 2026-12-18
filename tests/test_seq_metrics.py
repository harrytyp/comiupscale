#!/usr/bin/env python3
"""Selbsttest fuer harness/seq_metrics.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_seq_metrics.py
Der Wrapper wird mit gepatchtem werte_aus geprueft; die Rechnung in
bildfolge.werte_aus laeuft nie und es werden keine Bildordner gelesen.
"""
import contextlib
import importlib.util
import io
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARNESS = os.path.join(ROOT, "harness")
MODULE_PATH = os.path.join(HARNESS, "seq_metrics.py")
if HARNESS not in sys.path:
    sys.path.insert(0, HARNESS)

import bildfolge  # noqa: E402


def load_seq_metrics():
    spec = importlib.util.spec_from_file_location(
        "seq_metrics_under_test", MODULE_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mod = load_seq_metrics()


class SeqMetricsTest(unittest.TestCase):
    def run_main(self, argv, rueckgabe=None):
        with mock.patch.object(mod, "werte_aus", return_value=rueckgabe) as wert, \
                mock.patch.object(sys, "argv", argv), \
                contextlib.redirect_stdout(io.StringIO()):
            ergebnis = mod.main()
        return ergebnis, wert

    def test_max_versatz_ist_24(self):
        self.assertEqual(mod.MAX_VERSATZ, 24)

    def test_main_ruft_werte_aus_mit_standardpfaden(self):
        _, wert = self.run_main(["seq_metrics.py", "/tmp/x"])
        wert.assert_called_once_with(
            "/tmp/x",
            mod.MAX_VERSATZ,
            "/tmp/x/seq_metrics.csv",
            "/tmp/x/seq_metrics.json",
        )

    def test_main_gibt_none_zurueck(self):
        ergebnis, _ = self.run_main(["seq_metrics.py", "/tmp/x"])
        self.assertIsNone(ergebnis)

    def test_main_ohne_systemexit_bei_erfolg(self):
        with mock.patch.object(mod, "werte_aus", return_value=None), \
                mock.patch.object(sys, "argv", ["seq_metrics.py", "/tmp/x"]), \
                mock.patch.object(sys, "exit",
                                  side_effect=AssertionError("sys.exit")) as exit_mock:
            ergebnis = mod.main()
        self.assertIsNone(ergebnis)
        exit_mock.assert_not_called()

    def test_werte_aus_genau_einmal_aufgerufen(self):
        _, wert = self.run_main(["seq_metrics.py", "/tmp/x"], rueckgabe=None)
        self.assertEqual(wert.call_count, 1)

    def test_relative_pfade_werden_absolut(self):
        _, wert = self.run_main(["seq_metrics.py", "rel/run"])
        erwartet = os.path.abspath("rel/run")
        args, kwargs = wert.call_args
        self.assertEqual(args[0], erwartet)
        self.assertEqual(args[2], os.path.join(erwartet, "seq_metrics.csv"))
        self.assertEqual(args[3], os.path.join(erwartet, "seq_metrics.json"))
        self.assertTrue(os.path.isabs(args[0]))
        self.assertEqual(kwargs, {})

    def test_doppelte_slashes_werden_normalisiert(self):
        _, wert = self.run_main(["seq_metrics.py", "/tmp//x/"])
        wert.assert_called_once_with(
            "/tmp/x",
            mod.MAX_VERSATZ,
            "/tmp/x/seq_metrics.csv",
            "/tmp/x/seq_metrics.json",
        )

    def test_pfad_mit_leerzeichen_bleibt_erhalten(self):
        _, wert = self.run_main(["seq_metrics.py", "/tmp/run 1"])
        wert.assert_called_once_with(
            "/tmp/run 1",
            mod.MAX_VERSATZ,
            "/tmp/run 1/seq_metrics.csv",
            "/tmp/run 1/seq_metrics.json",
        )

    def test_ohne_argument_systemexit_mit_text(self):
        with mock.patch.object(sys, "argv", ["seq_metrics.py"]):
            with self.assertRaises(SystemExit) as ctx:
                mod.main()
        self.assertEqual(str(ctx.exception), "Aufruf: seq_metrics.py <run-ordner>")

    def test_mit_zwei_argumenten_systemexit_mit_text(self):
        with mock.patch.object(sys, "argv",
                               ["seq_metrics.py", "/tmp/x", "/tmp/y"]):
            with self.assertRaises(SystemExit) as ctx:
                mod.main()
        self.assertEqual(str(ctx.exception), "Aufruf: seq_metrics.py <run-ordner>")

    def test_falsche_argumentzahl_ruft_werte_aus_nicht_auf(self):
        for argv in (["seq_metrics.py"], ["seq_metrics.py", "/tmp/x", "/tmp/y"]):
            with mock.patch.object(mod, "werte_aus") as wert, \
                    mock.patch.object(sys, "argv", argv):
                with self.assertRaises(SystemExit):
                    mod.main()
            wert.assert_not_called()

    def test_systemexit_wird_durchgereicht(self):
        with mock.patch.object(mod, "werte_aus") as wert, \
                mock.patch.object(sys, "argv", ["seq_metrics.py"]):
            with self.assertRaises(SystemExit):
                mod.main()
        wert.assert_not_called()

    def test_argv0_ist_unerheblich(self):
        _, wert = self.run_main(["anderer-name", "/tmp/x"])
        wert.assert_called_once_with(
            "/tmp/x",
            mod.MAX_VERSATZ,
            "/tmp/x/seq_metrics.csv",
            "/tmp/x/seq_metrics.json",
        )

    def test_import_ruft_main_nicht_auf(self):
        with mock.patch.object(bildfolge, "werte_aus") as wert, \
                mock.patch.object(sys, "argv", ["seq_metrics.py"]):
            geladen = load_seq_metrics()
        wert.assert_not_called()
        self.assertEqual(geladen.MAX_VERSATZ, 24)


if __name__ == "__main__":
    unittest.main(verbosity=2)
