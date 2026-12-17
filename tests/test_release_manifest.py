#!/usr/bin/env python3
"""Tests fuer `scripts/release_manifest.py` (stdlib unittest, offline).

Prueft, dass ein vollstaendiger Plattform-Artefaktsatz (Launcher, Update-Helfer,
Engine und Pipeline-Paket je Plattform) `release.json` mit `pipeline_assets`
und `SHA256SUMS.txt` erzeugt und dass ein fehlendes Pipeline-Paket den Lauf mit
`INCOMPLETE.txt` und rc=1 abbricht, ohne `release.json` zu schreiben.

Aufruf: python3 tests/test_release_manifest.py
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "release_manifest.py"
PLATFORMS = ["linux-x64", "windows-x64", "macos-arm64"]


def write_artifacts(root: Path, *, skip_pipeline_platform: str | None = None) -> None:
    for platform in PLATFORMS:
        folder = root / platform
        folder.mkdir(parents=True, exist_ok=True)
        suffix = ".exe" if platform.startswith("windows") else ""
        files = [
            f"launcher-{platform}{suffix}",
            f"update_helper-{platform}{suffix}",
            f"comi-hd-engine-{platform}.zip",
        ]
        if platform != skip_pipeline_platform:
            files.append(f"comi-hd-pipeline-{platform}.zip")
        for name in files:
            (folder / name).write_bytes(f"{platform}:{name}\n".encode("utf-8"))


def run_manifest(artifacts: Path, out: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--artifacts",
            str(artifacts),
            "--out",
            str(out),
            "--tag",
            "v0.1.0",
            "--launcher-version",
            "0.1.0",
            "--engine-version",
            "v0.0.75",
            "--commit",
            "0123456789abcdef",
            "--built-at",
            "2026-12-17",
            "--ref",
            "v0.1.0",
        ],
        capture_output=True,
        text=True,
    )


class ReleaseManifestTest(unittest.TestCase):
    def test_complete_set_writes_pipeline_assets_and_checksums(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            artifacts = Path(tmp) / "artifacts"
            out = Path(tmp) / "out"
            write_artifacts(artifacts)
            result = run_manifest(artifacts, out)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((out / "INCOMPLETE.txt").exists())
            manifest = json.loads((out / "release.json").read_text(encoding="utf-8"))
            pipeline_assets = manifest["launcher"]["pipeline_assets"]
            self.assertEqual(sorted(pipeline_assets), sorted(PLATFORMS))
            for platform in PLATFORMS:
                asset = pipeline_assets[platform]
                self.assertEqual(
                    asset["url"],
                    f"https://github.com/harrytyp/comiupscale/releases/download/v0.1.0/comi-hd-pipeline-{platform}.zip",
                )
                self.assertGreater(asset["size"], 0)
                self.assertRegex(asset["sha256"], r"^[0-9a-f]{64}$")
            sums = (out / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(sums), 12)
            for platform in PLATFORMS:
                self.assertTrue(
                    any(line.endswith(f"comi-hd-pipeline-{platform}.zip") for line in sums),
                    f"missing pipeline checksum for {platform}: {sums}",
                )

    def test_missing_pipeline_package_refuses_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            artifacts = Path(tmp) / "artifacts"
            out = Path(tmp) / "out"
            write_artifacts(artifacts, skip_pipeline_platform="macos-arm64")
            result = run_manifest(artifacts, out)
            self.assertEqual(result.returncode, 1, result.stderr)
            marker = out / "INCOMPLETE.txt"
            self.assertTrue(marker.is_file())
            marker_text = marker.read_text(encoding="utf-8")
            self.assertIn("macos-arm64/pipeline", marker_text)
            self.assertIn("comi-hd-pipeline-macos-arm64.zip", marker_text)
            self.assertFalse((out / "release.json").exists())
            self.assertFalse((out / "SHA256SUMS.txt").exists())


if __name__ == "__main__":
    unittest.main()
