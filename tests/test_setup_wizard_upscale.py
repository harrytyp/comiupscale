#!/usr/bin/env python3
"""Selbsttest fuer die reinen Regeln und Dateihelfer in setup_wizard/upscale_backend.py.

Aufruf:  ./venv/bin/python3 tests/test_setup_wizard_upscale.py

Kein Netz, kein subprocess, kein Kaggle; Dateiarbeit nur in TemporaryDirectory.
"""
import os
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from setup_wizard import upscale_backend as ub  # noqa: E402

DEFAULT_KAGGLE = {
    "dataset_slug": "",
    "kernel_slug": "",
    "accelerator": "NvidiaTeslaT4",
    "timeout_min": 60,
}


class DefaultModelPathTest(unittest.TestCase):
    def test_ends_with_model_file_and_lives_under_repo(self):
        path = ub.default_model_path()
        self.assertTrue(
            path.endswith(os.path.join("models", "RealESRGAN_x4plus_anime_6B.pth")),
            path,
        )
        self.assertTrue(path.startswith(ROOT + os.sep), path)
        self.assertEqual(
            os.path.normpath(path),
            os.path.normpath(os.path.join(ROOT, "models",
                                          ub.MODEL_NAME + ".pth")),
        )


class BackendSettingsTest(unittest.TestCase):
    def test_empty_upscale_defaults_to_local(self):
        backend, kaggle = ub.backend_settings({"upscale": {}})
        self.assertEqual(backend, "local")
        self.assertEqual(kaggle, DEFAULT_KAGGLE)

    def test_missing_upscale_section_defaults_to_local(self):
        backend, kaggle = ub.backend_settings({})
        self.assertEqual(backend, "local")
        self.assertEqual(kaggle, DEFAULT_KAGGLE)

    def test_explicit_kaggle_backend_is_returned(self):
        backend, kaggle = ub.backend_settings(
            {"upscale": {"backend": "kaggle"}}
        )
        self.assertEqual(backend, "kaggle")
        self.assertEqual(kaggle, DEFAULT_KAGGLE)

    def test_partial_kaggle_dict_is_mixed_with_defaults(self):
        backend, kaggle = ub.backend_settings({
            "upscale": {
                "backend": "kaggle",
                "kaggle": {
                    "dataset_slug": "alice/comi-data",
                    "timeout_min": 120,
                },
            }
        })
        self.assertEqual(backend, "kaggle")
        self.assertEqual(kaggle["dataset_slug"], "alice/comi-data")
        self.assertEqual(kaggle["timeout_min"], 120)
        self.assertEqual(kaggle["kernel_slug"], "")
        self.assertEqual(kaggle["accelerator"], "NvidiaTeslaT4")

    def test_empty_backend_falls_back_to_local(self):
        backend, kaggle = ub.backend_settings(
            {"upscale": {"backend": "", "kaggle": None}}
        )
        self.assertEqual(backend, "local")
        self.assertEqual(kaggle, DEFAULT_KAGGLE)


class UpscaleDirTest(unittest.TestCase):
    def test_unknown_backend_raises_value_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            os.makedirs(src)
            with self.assertRaisesRegex(ValueError, "unknown upscale backend"):
                ub.upscale_dir(src, dst, os.path.join(tmp, "model.pth"),
                               backend="other")

    def test_local_backend_missing_model_raises_file_not_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            dst = os.path.join(tmp, "dst")
            os.makedirs(src)
            model = os.path.join(tmp, "missing-model.pth")
            with self.assertRaisesRegex(FileNotFoundError,
                                        "model weights not found"):
                ub.upscale_dir(src, dst, model, backend="local")

    def test_local_backend_missing_source_dir_raises_file_not_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = os.path.join(tmp, "model.pth")
            with open(model, "wb") as fh:
                fh.write(b"")
            src = os.path.join(tmp, "missing-src")
            dst = os.path.join(tmp, "dst")
            with self.assertRaisesRegex(FileNotFoundError,
                                        "source directory not found"):
                ub.upscale_dir(src, dst, model, backend="local")


class SplitSlugTest(unittest.TestCase):
    def test_owner_name_splits_into_tuple(self):
        self.assertEqual(ub._split_slug("owner/name", "dataset_slug"),
                         ("owner", "name"))
        self.assertEqual(ub._split_slug("owner/sub/name", "kernel_slug"),
                         ("owner", "sub/name"))

    def test_invalid_slugs_raise_value_error(self):
        for slug in ("", "ohne_slash", "/name", "owner/", None):
            with self.subTest(slug=slug):
                with self.assertRaisesRegex(ValueError,
                                            "must be owner/name, got"):
                    ub._split_slug(slug, "dataset_slug")


class PngNamesTest(unittest.TestCase):
    def test_returns_sorted_png_names_and_ignores_other_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("b.png", "a.png", "C.png", "note.txt", "readme.md",
                         ".hidden", "png.tmp"):
                with open(os.path.join(tmp, name), "wb") as fh:
                    fh.write(b"x")
            self.assertEqual(ub._png_names(tmp), ["C.png", "a.png", "b.png"])


class WriteZipTest(unittest.TestCase):
    def test_writes_given_names_with_prefix_and_same_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            os.makedirs(src)
            payload = {"one.png": b"first", "two.png": b"second",
                       "skip.txt": b"no"}
            for name, data in payload.items():
                with open(os.path.join(src, name), "wb") as fh:
                    fh.write(data)
            zip_path = os.path.join(tmp, "out.zip")
            ub._write_zip(src, zip_path, names=["two.png", "one.png"],
                          prefix="source/")
            with zipfile.ZipFile(zip_path) as zf:
                self.assertEqual(sorted(zf.namelist()),
                                 ["source/one.png", "source/two.png"])
                for name in ("one.png", "two.png"):
                    self.assertEqual(zf.read("source/" + name), payload[name])

    def test_without_names_uses_sorted_pngs(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            os.makedirs(src)
            for name in ("b.png", "a.png", "ignore.txt"):
                with open(os.path.join(src, name), "wb") as fh:
                    fh.write(name.encode())
            zip_path = os.path.join(tmp, "out.zip")
            ub._write_zip(src, zip_path)
            with zipfile.ZipFile(zip_path) as zf:
                self.assertEqual(zf.namelist(), ["a.png", "b.png"])


class WriteCodeZipTest(unittest.TestCase):
    def test_contains_setup_wizard_python_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = os.path.join(tmp, "code.zip")
            ub._write_code_zip(zip_path)
            with zipfile.ZipFile(zip_path) as zf:
                names = set(zf.namelist())
                self.assertIn("setup_wizard/__init__.py", names)
                self.assertIn("setup_wizard/upscale_backend.py", names)
                self.assertIn("setup_wizard/alpha_bleed.py", names)
                for name in names:
                    self.assertTrue(
                        name.startswith("setup_wizard/")
                        or name.startswith("scripts/"),
                        name,
                    )
                wizard_dir = os.path.join(ROOT, "setup_wizard")
                expected = {
                    "setup_wizard/" + n
                    for n in os.listdir(wizard_dir)
                    if n.endswith(".py")
                }
                self.assertTrue(expected.issubset(names),
                                expected - names)


if __name__ == "__main__":
    unittest.main()
