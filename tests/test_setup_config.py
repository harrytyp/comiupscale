#!/usr/bin/env python3
"""Selbsttest fuer setup_wizard/config.py (stdlib unittest, kein pytest noetig).

Aufruf:  venv/bin/python3 tests/test_setup_config.py
Braucht PyYAML fuer load/save.

Schreibt nie in die echte config.yaml im Repo: save/load werden auf ein
TemporaryDirectory bzw. auf einen gepatchten config_path umgelenkt.
"""
import copy
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from setup_wizard import config  # noqa: E402


def fresh_cfg():
    return copy.deepcopy(config.DEFAULT_CONFIG)


def valid_express():
    cfg = fresh_cfg()
    cfg["assets"]["pre_upscaled_url"] = "https://example.invalid/assets.zip"
    return cfg


class ValidateTest(unittest.TestCase):
    def test_default_config_has_single_express_warning(self):
        warnings = config.validate(config.DEFAULT_CONFIG)
        self.assertEqual(
            warnings,
            ["Express mode needs asset download URLs \u2014 configure them or switch mode"],
        )

    def test_default_config_has_music_defaults(self):
        self.assertEqual(
            config.DEFAULT_CONFIG["music"],
            {"enabled": True, "ost_dir": ""},
        )
        out = config.fmt(valid_express())
        self.assertIn("Music OST", out)

    def test_complete_express_config_has_no_warnings(self):
        self.assertEqual(config.validate(valid_express()), [])

    def test_unknown_mode_warns(self):
        cfg = fresh_cfg()
        cfg["mode"] = "bogus"
        warnings = config.validate(cfg)
        self.assertEqual(len(warnings), 1)
        self.assertIn("Unknown mode 'bogus'", warnings[0])

    def test_unknown_filter_warns(self):
        cfg = valid_express()
        cfg["alpha"]["filter"] = "bogus"
        warnings = config.validate(cfg)
        self.assertEqual(len(warnings), 1)
        self.assertIn("Unknown alpha filter 'bogus'", warnings[0])

    def test_unknown_edge_warns(self):
        cfg = valid_express()
        cfg["alpha"]["edge"] = "bogus"
        warnings = config.validate(cfg)
        self.assertEqual(len(warnings), 1)
        self.assertIn("Unknown alpha edge 'bogus'", warnings[0])

    def test_unknown_backend_warns(self):
        cfg = valid_express()
        cfg["upscale"]["backend"] = "bogus"
        warnings = config.validate(cfg)
        self.assertEqual(len(warnings), 1)
        self.assertIn("Unknown upscale backend 'bogus'", warnings[0])

    def test_full_mode_without_game_path_warns(self):
        cfg = fresh_cfg()
        cfg["mode"] = "full"
        warnings = config.validate(cfg)
        self.assertEqual(warnings, ["Full mode requires a game path"])

    def test_full_mode_with_invalid_model_warns(self):
        cfg = fresh_cfg()
        cfg["mode"] = "full"
        cfg["game"]["path"] = "/games/comi"
        cfg["upscale"]["model"] = "does-not-exist"
        warnings = config.validate(cfg)
        self.assertEqual(len(warnings), 1)
        self.assertIn("Unknown upscale model 'does-not-exist'", warnings[0])

    def test_kaggle_backend_without_slugs_and_key_warns(self):
        cfg = fresh_cfg()
        cfg["mode"] = "full"
        cfg["game"]["path"] = "/games/comi"
        cfg["upscale"]["backend"] = "kaggle"
        with mock.patch.dict(os.environ, {}, clear=True):
            warnings = config.validate(cfg)
        self.assertEqual(len(warnings), 3)
        self.assertTrue(any("upscale.kaggle.dataset_slug" in w for w in warnings))
        self.assertTrue(any("upscale.kaggle.kernel_slug" in w for w in warnings))
        self.assertTrue(any("KAGGLE_KEY" in w for w in warnings))

    def test_kaggle_backend_with_slugs_and_key_has_no_warnings(self):
        cfg = fresh_cfg()
        cfg["mode"] = "full"
        cfg["game"]["path"] = "/games/comi"
        cfg["upscale"]["backend"] = "kaggle"
        cfg["upscale"]["kaggle"]["dataset_slug"] = "owner/dataset"
        cfg["upscale"]["kaggle"]["kernel_slug"] = "owner/kernel"
        with mock.patch.dict(os.environ, {"KAGGLE_KEY": "dummy"}, clear=True):
            self.assertEqual(config.validate(cfg), [])


class DeepMergeTest(unittest.TestCase):
    def test_missing_key_is_added(self):
        base = {"a": 1}
        config._deep_merge(base, {"b": 2})
        self.assertEqual(base, {"a": 1, "b": 2})

    def test_nested_dict_is_merged(self):
        base = {"outer": {"a": 1, "b": 2}}
        config._deep_merge(base, {"outer": {"b": 3, "c": 4}})
        self.assertEqual(base, {"outer": {"a": 1, "b": 3, "c": 4}})

    def test_overlay_wins(self):
        base = {"a": 1, "nested": {"x": "alt"}}
        config._deep_merge(base, {"a": 9, "nested": {"x": "neu"}})
        self.assertEqual(base, {"a": 9, "nested": {"x": "neu"}})

    def test_lists_are_replaced(self):
        base = {"items": [1, 2, 3]}
        config._deep_merge(base, {"items": [4]})
        self.assertEqual(base, {"items": [4]})


class FmtTest(unittest.TestCase):
    def test_express_shows_asset_source_and_hides_upscale_model(self):
        out = config.fmt(valid_express())
        self.assertIn("Asset source", out)
        self.assertIn("https://example.invalid/assets.zip", out)
        self.assertNotIn("Upscale model", out)

    def test_bleed_shows_alpha_keyfill(self):
        cfg = fresh_cfg()
        cfg["alpha"]["edge"] = "bleed"
        out = config.fmt(cfg)
        self.assertIn("Alpha keyfill", out)
        self.assertIn("Alpha edge:    bleed", out)


class LoadTest(unittest.TestCase):
    def test_explicit_missing_path_raises_file_not_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.yaml"
            with self.assertRaises(FileNotFoundError):
                config.load(missing)

    def test_load_without_file_returns_defaults_via_patched_config_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.yaml"
            with mock.patch.object(config, "config_path", return_value=missing):
                cfg = config.load()
            self.assertEqual(cfg, config.DEFAULT_CONFIG)

    def test_load_explicit_file_merges_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.yaml"
            path.write_text(
                "mode: full\ngame:\n  path: /games/comi\n",
                encoding="utf-8",
            )
            cfg = config.load(path)
        self.assertEqual(cfg["mode"], "full")
        self.assertEqual(cfg["game"]["path"], "/games/comi")
        self.assertEqual(cfg["game"]["id"], "game")
        self.assertEqual(cfg["upscale"], config.DEFAULT_CONFIG["upscale"])


class SaveTest(unittest.TestCase):
    def test_save_writes_to_patched_temp_config_path(self):
        cfg = fresh_cfg()
        cfg["mode"] = "full"
        cfg["game"]["path"] = "/games/comi"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.yaml"
            with mock.patch.object(config, "config_path", return_value=path):
                config.save(cfg)
            self.assertTrue(path.exists())
            import yaml

            saved = yaml.safe_load(path.read_text(encoding="utf-8"))
        self.assertEqual(saved, cfg)


if __name__ == "__main__":
    unittest.main()
