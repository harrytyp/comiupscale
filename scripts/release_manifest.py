#!/usr/bin/env python3
"""Build `SHA256SUMS.txt` and `release.json` for a tagged release.

Expected artifacts (found recursively below --artifacts):
  launcher-<platform>[.exe]
  update_helper-<platform>[.exe]
  comi-hd-engine-<platform>.zip
  comi-hd-pipeline-<platform>.zip

Every configured platform needs all four files. If any platform artifact is
missing, the script refuses to emit a full release manifest: it writes
`INCOMPLETE.txt` into --out, does not write release.json/SHA256SUMS.txt and
exits non-zero. That prevents a broken platform job from producing a
misleading "all packages" manifest.

Usage:
  python3 scripts/release_manifest.py --artifacts tests/data/release_artifacts \
      --out /tmp/comi-release --tag v0.1.0 --launcher-version 0.1.0 \
      --engine-version v0.0.75 --commit abc123 --built-at 2026-12-16 \
      --ref v0.1.0
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

DEFAULT_REPO = "harrytyp/comiupscale"
DEFAULT_PLATFORMS = ["linux-x64", "windows-x64", "macos-arm64"]


def exe_suffix(platform: str) -> str:
    return ".exe" if platform.startswith("windows") else ""


def expected_files(platform: str) -> dict[str, str]:
    suffix = exe_suffix(platform)
    return {
        "launcher": f"launcher-{platform}{suffix}",
        "helper": f"update_helper-{platform}{suffix}",
        "engine": f"comi-hd-engine-{platform}.zip",
        "pipeline": f"comi-hd-pipeline-{platform}.zip",
    }


def index_artifacts(root: Path) -> dict[str, Path]:
    found: dict[str, Path] = {}
    if not root.is_dir():
        return found
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.name not in found:
            found[path.name] = path
    return found


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def make_asset(path: Path, repo: str, tag: str) -> dict:
    return {
        "url": f"https://github.com/{repo}/releases/download/{tag}/{path.name}",
        "size": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", required=True, help="directory containing platform artifacts")
    parser.add_argument("--out", required=True, help="output directory")
    parser.add_argument("--tag", required=True, help="release tag, e.g. v0.1.0")
    parser.add_argument("--launcher-version", required=True)
    parser.add_argument("--engine-version", required=True)
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument(
        "--platforms",
        default=",".join(DEFAULT_PLATFORMS),
        help="comma-separated platform keys (default: linux-x64,windows-x64,macos-arm64)",
    )
    parser.add_argument("--commit", default=None)
    parser.add_argument("--ref", default=None)
    parser.add_argument("--built-at", default=None)
    parser.add_argument("--official-build", action="store_true", default=True)
    args = parser.parse_args(argv)

    platforms = [item.strip() for item in args.platforms.split(",") if item.strip()]
    if not platforms:
        raise SystemExit("no platforms configured")
    artifacts_dir = Path(args.artifacts)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    found = index_artifacts(artifacts_dir)

    missing = []
    for platform in platforms:
        for kind, filename in expected_files(platform).items():
            if filename not in found:
                missing.append(f"{platform}/{kind}: {filename}")
    if missing:
        marker = out_dir / "INCOMPLETE.txt"
        marker.write_text(
            "release manifest refused: missing platform artifacts\n" + "\n".join(missing) + "\n",
            encoding="utf-8",
        )
        for stale in ("release.json", "SHA256SUMS.txt"):
            stale_path = out_dir / stale
            if stale_path.exists():
                stale_path.unlink()
        print("FEHLER: unvollstaendige Plattform-Artefakte, kein Voll-Paket-Manifest:", file=sys.stderr)
        for item in missing:
            print(f"  fehlt {item}", file=sys.stderr)
        print(f"Marker: {marker}", file=sys.stderr)
        return 1

    launcher_assets = {}
    helper_assets = {}
    engine_assets = {}
    pipeline_assets = {}
    checksum_lines = []
    for platform in platforms:
        names = expected_files(platform)
        launcher_path = found[names["launcher"]]
        helper_path = found[names["helper"]]
        engine_path = found[names["engine"]]
        pipeline_path = found[names["pipeline"]]
        launcher_assets[platform] = make_asset(launcher_path, args.repo, args.tag)
        helper_assets[platform] = make_asset(helper_path, args.repo, args.tag)
        engine_assets[platform] = make_asset(engine_path, args.repo, args.tag)
        pipeline_assets[platform] = make_asset(pipeline_path, args.repo, args.tag)
        for artifact, asset in (
            (launcher_path, launcher_assets[platform]),
            (helper_path, helper_assets[platform]),
            (engine_path, engine_assets[platform]),
            (pipeline_path, pipeline_assets[platform]),
        ):
            checksum_lines.append(f"{asset['sha256']}  {artifact.name}")

    manifest = {
        "schema": 1,
        "build": {
            "official_build": bool(args.official_build),
            "commit": args.commit,
            "ref_name": args.ref or args.tag,
            "built_at": args.built_at,
        },
        "launcher": {
            "version": args.launcher_version,
            "assets": launcher_assets,
            "helper_assets": helper_assets,
            "pipeline_assets": pipeline_assets,
        },
        "engines": [
            {
                "version": args.engine_version,
                "assets": engine_assets,
            }
        ],
    }
    (out_dir / "release.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (out_dir / "SHA256SUMS.txt").write_text(
        "\n".join(sorted(checksum_lines)) + "\n", encoding="utf-8"
    )
    marker = out_dir / "INCOMPLETE.txt"
    if marker.exists():
        marker.unlink()
    print(
        f"{out_dir}: release.json + SHA256SUMS.txt fuer {len(platforms)} Plattformen, "
        f"{len(checksum_lines)} Artefakte"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
