#!/usr/bin/env python3
"""Selbsttests fuer setup_wizard/gui.py: Befehlsplan, Versionen, Selbsttest.

Aufruf:  ./venv/bin/python3 tests/test_gui_plan.py
Braucht nur die Standardbibliothek, oeffnet kein Fenster und startet keinen Subprozess.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "setup_wizard"))

import gui  # noqa: E402

AKTIONEN = (
    "detect", "check_pack", "write_pack", "list_packs", "extract",
    "upscale_bg", "upscale_obj", "install", "textures_install", "textures_update",
)
BASH_AKTIONEN = ("install", "textures_install", "textures_update")


class GuiPlanTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def _write(self, rel, text):
        full = os.path.join(self.tmp, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(text)
        return full

    def test_plan_alle_zehn_aktionen_nichtleer(self):
        for action in AKTIONEN:
            cmd = gui.plan(action)
            self.assertIsInstance(cmd, list, action)
            self.assertTrue(cmd, action)

    def test_plan_erste_elemente(self):
        for action in AKTIONEN:
            cmd = gui.plan(action)
            if action in BASH_AKTIONEN:
                self.assertEqual(cmd[0], "bash", action)
            else:
                self.assertEqual(cmd[0], gui.PY, action)

    def test_plan_python_skripte_existieren(self):
        for action in AKTIONEN:
            if action in BASH_AKTIONEN:
                continue
            cmd = gui.plan(action)
            self.assertTrue(os.path.exists(cmd[1]), (action, cmd[1]))

    def test_plan_install_nutzt_setup_sh(self):
        cmd = gui.plan("install")
        self.assertEqual(cmd[0], "bash")
        self.assertEqual(cmd[1], os.path.join(gui.ROOT, "setup.sh"))
        self.assertTrue(os.path.exists(cmd[1]))

    def test_plan_check_pack_argumente(self):
        cmd = gui.plan("check_pack", hd_dir="/packs/x")
        self.assertIn("--pack", cmd)
        self.assertIn("/packs/x", cmd)
        self.assertIn("--check", cmd)

    def test_plan_list_packs_argumente(self):
        cmd = gui.plan("list_packs", pack_root="/p")
        self.assertIn("--list", cmd)
        self.assertIn("/p", cmd)

    def test_plan_extract_argumente(self):
        cmd = gui.plan("extract", game_dir="/g", hd_dir="/h")
        self.assertIn("/g", cmd)
        self.assertTrue(cmd[-1].endswith("raw"), cmd)

    def test_plan_textures_install_und_update(self):
        install = gui.plan("textures_install", pack_root="/p")
        self.assertIn("install.sh", " ".join(install))
        self.assertIn("--holen", install)
        self.assertIn("/p", install)

        update = gui.plan("textures_update", pack_root="/p")
        self.assertIn("--aktualisieren", update)
        self.assertIn("/p", update)

        ohne = gui.plan("textures_install")
        self.assertIn(gui.ROOT, ohne)
        ohne_update = gui.plan("textures_update")
        self.assertIn(gui.ROOT, ohne_update)

    def test_plan_filtert_leere_strings(self):
        cmd = gui.plan("detect")
        self.assertNotIn("", cmd)
        for action in AKTIONEN:
            self.assertNotIn("", gui.plan(action), action)
            self.assertNotIn(None, gui.plan(action), action)

    def test_plan_unbekannte_aktion_wirft_systemexit(self):
        with self.assertRaises(SystemExit) as ctx:
            gui.plan("gibtsnicht")
        self.assertEqual(str(ctx.exception), "unbekannte Aktion: gibtsnicht")

    def test_versions_hd_json_gueltig(self):
        hd = os.path.join(self.tmp, "hd")
        self._write("hd/hd.json", json.dumps({"version": "1.2.3"}))
        inst, _ = gui.versions(hd_dir=hd, manifest=os.path.join(self.tmp, "fehlt.txt"))
        self.assertEqual(inst, "1.2.3")

    def test_versions_hd_json_fehlt_oder_kaputt(self):
        hd = os.path.join(self.tmp, "ohne")
        manifest = os.path.join(self.tmp, "fehlt.txt")
        inst, _ = gui.versions(hd_dir=hd, manifest=manifest)
        self.assertEqual(inst, "")

        hd2 = os.path.join(self.tmp, "kaputt")
        self._write("kaputt/hd.json", "{nicht json")
        inst, _ = gui.versions(hd_dir=hd2, manifest=manifest)
        self.assertEqual(inst, "")

    def test_versions_manifest_mit_und_ohne_v_tag(self):
        manifest = self._write(
            "manifest.txt",
            "# Kommentar|mit Pipe aber Kommentar\n"
            "kein_pipe_trenner\n"
            "hd_assets_v2.4|paket.zip|https://example.invalid/a|123|backgrounds,objects\n",
        )
        _, avail = gui.versions(hd_dir=os.path.join(self.tmp, "hd"), manifest=manifest)
        self.assertEqual(avail, "2.4")

        manifest2 = self._write(
            "manifest2.txt",
            "hd_assets|paket.zip|https://example.invalid/a|123|backgrounds\n",
        )
        _, avail2 = gui.versions(hd_dir=os.path.join(self.tmp, "hd"), manifest=manifest2)
        self.assertEqual(avail2, "hd_assets")

    def test_versions_manifest_ignoriert_kommentar_und_ohne_pipe(self):
        manifest = self._write(
            "manifest3.txt",
            "# hd_assets_v9.9|paket.zip|url|1|backgrounds\n"
            "nur text ohne trenner\n"
            "hd_assets_v2.4|paket.zip|url|123|backgrounds\n"
            "hd_assets_v7.7|paket.zip|url|123|objects\n",
        )
        _, avail = gui.versions(hd_dir=os.path.join(self.tmp, "hd"), manifest=manifest)
        self.assertEqual(avail, "2.4")

    def test_versions_manifest_fehlt(self):
        _, avail = gui.versions(
            hd_dir=os.path.join(self.tmp, "hd"),
            manifest=os.path.join(self.tmp, "gibt-es-nicht.txt"),
        )
        self.assertEqual(avail, "")

    def test_self_test_in_diesem_repo(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = gui.self_test()
        text = out.getvalue()
        self.assertEqual(rc, 0, text)
        self.assertIn("Selbsttest: bestanden", text)
        ok_zeilen = [line for line in text.splitlines() if "OK  " in line]
        self.assertEqual(len(ok_zeilen), 5, text)


if __name__ == "__main__":
    unittest.main()
