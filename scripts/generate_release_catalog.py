#!/usr/bin/env python3
"""Generate the HD (`hd_versions.json`) and engine (`engine_versions.json`) catalogs from GitHub releases.

The HD catalog format is documented in `launcher/src/services/catalog.rs`, the
engine catalog format in `launcher/src/services/engine_versions.rs`; both are
checked by `tests/test_release_catalog.py`. HD releases (`hd_assets_v*`) become
versions. Their recipes are built from `scripts/patches_manifest.txt`; every
recipe package is checked against the matching release asset (URL, size,
SHA-256). `scripts/assets_manifest.txt` is read by default (when present) to
verify asset entries and record their components; `--assets-manifest PATH`
overrides that source. Versions without a complete recipe/asset chain stay
visible with `complete: false`.

Engine releases (`v*`) become engine catalog entries. Platform packages named
`comi-hd-engine-<platform>.zip` map to `linux`, `macos` or `windows`; missing
SHA-256 or size metadata is reported as a warning and the asset is omitted.
File manifests (`files`) are left empty until a release job knows them.

Release input: `--releases PATH` reads a GitHub API release list from a fixture
file (offline tests). Without it, the GitHub API is queried through `gh api`
(or urllib with GITHUB_TOKEN as a fallback).

Usage:
  python3 scripts/generate_release_catalog.py --releases tests/data/github_releases_fixture.json --output hd_versions.json --engine-output engine_versions.json
  python3 scripts/generate_release_catalog.py --output hd_versions.json
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RECIPE = ROOT / "scripts" / "patches_manifest.txt"
DEFAULT_ASSETS_MANIFEST = ROOT / "scripts" / "assets_manifest.txt"
DEFAULT_OUTPUT = ROOT / "hd_versions.json"
DEFAULT_ENGINE_OUTPUT = ROOT / "engine_versions.json"
DEFAULT_REPO = "harrytyp/comiupscale"

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
HD_TAG_RE = re.compile(r"^hd_assets_v(\d+(?:\.\d+)+)$")
ENGINE_TAG_RE = re.compile(r"^v(\d+(?:\.\d+)+)$")
ENGINE_ASSET_RE = re.compile(r"^comi-hd-engine-([a-z0-9-]+)\.zip$")
ENGINE_PLATFORMS = {
    "linux-x64": "linux",
    "macos-arm64": "macos",
    "windows-x64": "windows",
}


def parse_version(text: str) -> tuple[int, ...]:
    core = text.strip()
    if core.startswith(("v", "V")):
        core = core[1:]
    return tuple(int(part) for part in core.split("."))


def parse_assets_manifest(path: Path) -> list[dict]:
    entries = []
    with open(path, encoding="utf-8") as fh:
        for number, raw in enumerate(fh, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = [part.strip() for part in line.split("|")]
            if len(parts) != 5:
                raise SystemExit(f"{path}:{number}: expected 5 pipe-separated fields")
            version_text, filename, url, size_text, components = parts
            tag = version_text if version_text.startswith("hd_assets_v") else f"hd_assets_v{version_text}"
            match = HD_TAG_RE.match(tag)
            if not match:
                raise SystemExit(f"{path}:{number}: invalid asset tag {version_text!r}")
            if not filename:
                raise SystemExit(f"{path}:{number}: missing asset filename")
            if not url.startswith(("https://", "http://")):
                raise SystemExit(f"{path}:{number}: asset url must be http(s): {url!r}")
            try:
                size = int(size_text)
            except ValueError as exc:
                raise SystemExit(f"{path}:{number}: invalid size {size_text!r}") from exc
            if size <= 0:
                raise SystemExit(f"{path}:{number}: size must be positive")
            entries.append(
                {
                    "tag": tag,
                    "version": match.group(1),
                    "filename": filename,
                    "url": url,
                    "size": size,
                    "components": components,
                    "manifest": str(path),
                }
            )
    return entries


def parse_recipe(path: Path) -> list[dict]:
    entries = []
    with open(path, encoding="utf-8") as fh:
        for number, raw in enumerate(fh, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = [part.strip() for part in line.split("|")]
            if len(parts) != 5:
                raise SystemExit(f"{path}:{number}: expected 5 pipe-separated fields")
            tag, filename, url, size_text, sha = parts
            if not HD_TAG_RE.match(tag):
                raise SystemExit(f"{path}:{number}: invalid recipe tag {tag!r}")
            if not url.startswith(("https://", "http://")):
                raise SystemExit(f"{path}:{number}: recipe url must be http(s): {url!r}")
            try:
                size = int(size_text)
            except ValueError as exc:
                raise SystemExit(f"{path}:{number}: invalid size {size_text!r}") from exc
            if size <= 0:
                raise SystemExit(f"{path}:{number}: size must be positive")
            if not SHA_RE.match(sha):
                raise SystemExit(f"{path}:{number}: invalid sha256 {sha!r}")
            entries.append(
                {
                    "tag": tag,
                    "version": HD_TAG_RE.match(tag).group(1),
                    "filename": filename,
                    "url": url,
                    "size": size,
                    "sha256": sha,
                }
            )
    return entries


def fetch_releases(repo: str, fixture: str | None) -> list[dict]:
    if fixture:
        text = sys.stdin.read() if fixture == "-" else Path(fixture).read_text(encoding="utf-8")
        data = json.loads(text)
        if isinstance(data, dict):
            data = data.get("releases", data)
        if not isinstance(data, list):
            raise SystemExit("release fixture must be a JSON list (GitHub API shape)")
        return data
    endpoint = f"repos/{repo}/releases?per_page=100"
    try:
        out = subprocess.run(
            ["gh", "api", "--paginate", endpoint],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        # `gh api --paginate` may emit one JSON array per page; join them.
        data = json.loads(out)
        if not isinstance(data, list):
            raise ValueError("gh api returned a non-list payload")
        return data
    except (OSError, subprocess.CalledProcessError, ValueError) as gh_err:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "comi-release-catalog"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(
            f"https://api.github.com/repos/{repo}/releases?per_page=100", headers=headers
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as http_err:
            raise SystemExit(f"cannot read GitHub releases: gh: {gh_err}; api: {http_err}")


def asset_sha256(asset: dict) -> str | None:
    digest = asset.get("digest")
    if isinstance(digest, str) and digest.lower().startswith("sha256:"):
        value = digest.split(":", 1)[1].lower()
        if SHA_RE.match(value):
            return value
    sha = asset.get("sha256")
    if isinstance(sha, str) and SHA_RE.match(sha.lower()):
        return sha.lower()
    return None


def release_asset(release: dict | None, entry: dict) -> tuple[dict | None, str | None]:
    if release is None:
        return None, f"release for {entry['tag']} is missing"
    assets = release.get("assets") or []
    if not isinstance(assets, list):
        return None, f"release {entry['tag']} has no asset list"
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        url = asset.get("browser_download_url") or asset.get("url")
        if url == entry["url"]:
            return asset, None
    return None, f"recipe {entry['tag']} points to missing asset {entry['url']}"


def verify_entry(entry: dict, releases_by_tag: dict[str, dict]) -> str | None:
    release = releases_by_tag.get(entry["tag"])
    asset, problem = release_asset(release, entry)
    if problem:
        return problem
    if asset is None:
        return f"recipe {entry['tag']} has no matching asset"
    if int(asset.get("size", -1)) != entry["size"]:
        return (
            f"asset {entry['filename']} size mismatch: recipe={entry['size']} "
            f"github={asset.get('size')}"
        )
    sha = asset_sha256(asset)
    if sha is None:
        return f"asset {entry['filename']} has no sha256 metadata on GitHub"
    if sha != entry["sha256"]:
        return f"asset {entry['filename']} sha256 mismatch: recipe={entry['sha256']} github={sha}"
    return None


def verify_assets_entry(entry: dict, releases_by_tag: dict[str, dict]) -> str | None:
    tag = entry["tag"]
    filename = entry["filename"]
    manifest = entry.get("manifest")
    if manifest:
        prefix = f"assets_manifest {manifest}: {entry['version']} {filename}"
    else:
        prefix = f"assets_manifest {entry['version']} {filename}"
    release = releases_by_tag.get(tag)
    if release is None:
        return f"{prefix}: release {tag} is missing"
    assets = release.get("assets") or []
    if not isinstance(assets, list):
        return f"{prefix}: release {tag} has no asset list"
    asset = next(
        (
            item
            for item in assets
            if isinstance(item, dict) and item.get("name") == filename
        ),
        None,
    )
    if asset is None:
        return f"{prefix}: asset missing in release {tag}"
    url = asset.get("browser_download_url") or asset.get("url")
    if url != entry["url"]:
        return f"{prefix}: url mismatch: manifest={entry['url']} github={url}"
    if int(asset.get("size", -1)) != entry["size"]:
        return (
            f"{prefix}: size mismatch: manifest={entry['size']} "
            f"github={asset.get('size')}"
        )
    return None


def recipe_package(entry: dict, kind: str, patch_from: str | None) -> dict:
    return {
        "id": entry["tag"],
        "kind": kind,
        "patch_from": patch_from,
        "package_version": entry["version"],
        "filename": entry["filename"],
        "url": entry["url"],
        "size": entry["size"],
        "sha256": entry["sha256"],
    }


def split_components(raw: str) -> list[str]:
    return [part.strip() for part in raw.split(",") if part.strip()]


def version_assets(
    version: str,
    tag: str,
    release: dict | None,
    recipe: list[dict],
    manifest_components: dict[tuple[str, str], list[str]],
    warnings: list[str],
) -> list[dict]:
    if release is None:
        return []
    raw_assets = release.get("assets") or []
    if not isinstance(raw_assets, list):
        warnings.append(f"{version}: release {tag} has no asset list")
        return []
    recipe_urls = {package["url"] for package in recipe}
    assets = []
    for asset in raw_assets:
        if not isinstance(asset, dict):
            continue
        filename = str(asset.get("name") or "").strip()
        if not filename:
            warnings.append(f"{version}: release asset without filename; skipped")
            continue
        url = asset.get("browser_download_url") or asset.get("url")
        if not isinstance(url, str) or not url.startswith(("https://", "http://")):
            warnings.append(f"{version}: release asset {filename} has no http(s) url; skipped")
            continue
        size = asset.get("size")
        if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
            warnings.append(f"{version}: release asset {filename} has no positive size; skipped")
            continue
        sha = asset_sha256(asset)
        if sha is None:
            warnings.append(f"{version}: release asset {filename} has no sha256 metadata; skipped")
            continue
        in_recipe = url in recipe_urls
        assets.append(
            {
                "filename": filename,
                "url": url,
                "size": size,
                "sha256": sha,
                "components": manifest_components.get((version, filename), []),
                "usage": "recipe" if in_recipe else "optional",
                "optional": not in_recipe,
            }
        )
    assets.sort(key=lambda item: item["filename"])
    return assets


def release_components(release: dict) -> list[str]:
    direct = release.get("components")
    if isinstance(direct, list):
        items = [str(item).strip() for item in direct if str(item).strip()]
        if items:
            return items
    body = str(release.get("body") or "")
    for line in body.splitlines():
        match = re.match(r"^\s*(?:components|komponenten|bausteine)\s*:\s*(.+)$", line, re.I)
        if match:
            items = [item.strip() for item in re.split(r"[,;/]", match.group(1)) if item.strip()]
            if items:
                return items
    return ["backgrounds", "objects"]


def build_catalog(
    releases: list[dict],
    recipe_entries: list[dict],
    assets_entries: list[dict] | None = None,
) -> tuple[dict, list[str]]:
    assets_entries = assets_entries or []
    hd_releases: dict[str, dict] = {}
    engine_tags: list[str] = []
    versions: set[str] = set()
    for release in releases:
        if not isinstance(release, dict):
            continue
        tag = str(release.get("tag_name") or release.get("tag") or "").strip()
        if HD_TAG_RE.match(tag):
            hd_releases[tag] = release
            versions.add(HD_TAG_RE.match(tag).group(1))
        elif ENGINE_TAG_RE.match(tag):
            engine_tags.append(tag)
    recipe_by_tag = {entry["tag"]: entry for entry in recipe_entries}
    for entry in recipe_entries:
        versions.add(entry["version"])
    assets_by_version: dict[str, list[dict]] = {}
    manifest_components: dict[tuple[str, str], list[str]] = {}
    for entry in assets_entries:
        versions.add(entry["version"])
        assets_by_version.setdefault(entry["version"], []).append(entry)
        manifest_components[(entry["version"], entry["filename"])] = split_components(
            entry["components"]
        )

    warnings: list[str] = []
    catalog_versions = []
    ordered = sorted(versions, key=parse_version)
    for version in ordered:
        tag = f"hd_assets_v{version}"
        release = hd_releases.get(tag)
        chain = sorted(
            [entry for entry in recipe_entries if parse_version(entry["version"]) <= parse_version(version)],
            key=lambda item: parse_version(item["version"]),
        )
        recipe = []
        complete = release is not None and bool(chain) and chain[-1]["tag"] == tag
        for index, entry in enumerate(chain):
            kind = "base" if index == 0 else "patch"
            patch_from = None if index == 0 else chain[index - 1]["version"]
            recipe.append(recipe_package(entry, kind, patch_from))
            problem = verify_entry(entry, hd_releases)
            if problem:
                complete = False
                warnings.append(f"{version}: {problem}")
        if release is None:
            warnings.append(f"{version}: no GitHub release {tag}; marked incomplete")
        if release is not None and not any(p["kind"] == "base" for p in recipe):
            complete = False
            warnings.append(f"{version}: recipe has no base package")
        for assets_entry in assets_by_version.get(version, []):
            problem = verify_assets_entry(assets_entry, hd_releases)
            if problem:
                complete = False
                warnings.append(f"{version}: {problem}")
        if release is None:
            date = "1970-01-01"
            notes_url = f"https://github.com/{DEFAULT_REPO}/releases/tag/{tag}"
            components = ["backgrounds", "objects"]
            size = recipe[-1]["size"] if recipe else 0
        else:
            published = str(release.get("published_at") or release.get("created_at") or "")
            date = published[:10]
            if not DATE_RE.match(date):
                date = "1970-01-01"
            notes_url = str(release.get("html_url") or "")
            if not notes_url.startswith(("https://", "http://")):
                notes_url = f"https://github.com/{DEFAULT_REPO}/releases/tag/{tag}"
            components = release_components(release)
            own = next((entry for entry in chain if entry["tag"] == tag), None)
            if own is not None:
                size = own["size"]
            else:
                sizes = [
                    int(asset.get("size", 0))
                    for asset in (release.get("assets") or [])
                    if isinstance(asset, dict) and int(asset.get("size", 0)) > 0
                ]
                size = max(sizes) if sizes else 0
        if size <= 0:
            complete = False
            warnings.append(f"{version}: no positive asset size; marked incomplete")
        assets = version_assets(
            version,
            tag,
            release,
            recipe,
            manifest_components,
            warnings,
        )
        catalog_versions.append(
            {
                "version": version,
                "tag": tag,
                "date": date,
                "notes_url": notes_url,
                "components": components,
                "size": size,
                "complete": complete,
                "recipe": recipe,
                "assets": assets,
            }
        )
    # Engine tags are part of the freshness surface too; report them for CI.
    if engine_tags:
        print(
            "engine releases seen: " + ", ".join(sorted(set(engine_tags), key=parse_version)),
            file=sys.stderr,
        )
    return {"schema": 1, "versions": catalog_versions}, warnings


def build_engine_catalog(releases: list[dict], warnings: list[str]) -> dict:
    engine_releases: dict[str, dict] = {}
    for release in releases:
        if not isinstance(release, dict):
            continue
        tag = str(release.get("tag_name") or release.get("tag") or "").strip()
        if ENGINE_TAG_RE.match(tag):
            engine_releases[tag] = release
    ordered = sorted(engine_releases, key=parse_version, reverse=True)
    catalog_releases = []
    for tag in ordered:
        release = engine_releases[tag]
        published = str(release.get("published_at") or release.get("created_at") or "")
        date = published[:10]
        if not DATE_RE.match(date):
            date = "1970-01-01"
        notes_url = str(release.get("html_url") or "")
        if not notes_url.startswith(("https://", "http://")):
            notes_url = f"https://github.com/{DEFAULT_REPO}/releases/tag/{tag}"
        assets: dict[str, dict] = {}
        raw_assets = release.get("assets") or []
        if not isinstance(raw_assets, list):
            raw_assets = []
        for asset in raw_assets:
            if not isinstance(asset, dict):
                continue
            name = str(asset.get("name") or "")
            match = ENGINE_ASSET_RE.match(name)
            if not match:
                continue
            platform = ENGINE_PLATFORMS.get(match.group(1))
            if platform is None:
                warnings.append(f"{tag}: unknown engine platform in asset {name!r}; skipped")
                continue
            url = asset.get("browser_download_url") or asset.get("url")
            if not isinstance(url, str) or not url.startswith(("https://", "http://")):
                warnings.append(f"{tag}: engine asset {name} has no http(s) url; skipped")
                continue
            size = asset.get("size")
            if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
                warnings.append(f"{tag}: engine asset {name} has no positive size; skipped")
                continue
            sha = asset_sha256(asset)
            if sha is None:
                warnings.append(f"{tag}: engine asset {name} has no sha256 metadata; skipped")
                continue
            assets[platform] = {
                "url": url,
                "size": size,
                "sha256": sha,
                "files": [],
            }
        catalog_releases.append(
            {
                "version": tag,
                "tag": tag,
                "date": date,
                "notes_url": notes_url,
                "assets": assets,
            }
        )
    return {"schema": 1, "releases": catalog_releases}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--releases", help="GitHub API fixture JSON file ('-' for stdin); default: gh/API")
    parser.add_argument("--recipe", default=str(DEFAULT_RECIPE), help="recipe manifest path")
    parser.add_argument(
        "--assets-manifest",
        default=None,
        help=(
            "HD asset manifest path checked against release assets "
            f"(default: {DEFAULT_ASSETS_MANIFEST} when present)"
        ),
    )
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="output catalog path ('-' for stdout)")
    parser.add_argument(
        "--engine-output",
        default=None,
        help="engine catalog output path ('-' for stdout); default: engine_versions.json beside --output",
    )
    parser.add_argument("--repo", default=DEFAULT_REPO, help="GitHub repository owner/name")
    parser.add_argument("--strict", action="store_true", help="exit non-zero if any version is incomplete")
    args = parser.parse_args(argv)

    if args.engine_output is None:
        if args.output == "-":
            engine_output = str(DEFAULT_ENGINE_OUTPUT)
        else:
            engine_output = str(Path(args.output).with_name("engine_versions.json"))
    else:
        engine_output = args.engine_output

    releases = fetch_releases(args.repo, args.releases)
    recipe = parse_recipe(Path(args.recipe))
    if args.assets_manifest:
        assets_manifest = parse_assets_manifest(Path(args.assets_manifest))
    elif DEFAULT_ASSETS_MANIFEST.exists():
        assets_manifest = parse_assets_manifest(DEFAULT_ASSETS_MANIFEST)
    else:
        assets_manifest = []
    catalog, warnings = build_catalog(releases, recipe, assets_manifest)
    engine_catalog = build_engine_catalog(releases, warnings)
    for warning in warnings:
        print(f"WARN: {warning}", file=sys.stderr)
    text = json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"
    if args.output == "-":
        sys.stdout.write(text)
    else:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
        complete_count = sum(1 for v in catalog["versions"] if v["complete"])
        print(
            f"{output}: {len(catalog['versions'])} versions, {complete_count} complete, "
            f"{len(warnings)} warning(s)"
        )
    engine_text = json.dumps(engine_catalog, indent=2, ensure_ascii=False) + "\n"
    if engine_output == "-":
        sys.stdout.write(engine_text)
    else:
        engine_path = Path(engine_output)
        engine_path.parent.mkdir(parents=True, exist_ok=True)
        engine_path.write_text(engine_text, encoding="utf-8")
        summary = (
            f"{engine_path}: {len(engine_catalog['releases'])} engine release(s), "
            f"{len(warnings)} warning(s)"
        )
        print(summary, file=sys.stdout if args.output != "-" else sys.stderr)
    if args.strict and warnings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
