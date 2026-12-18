"""
Pipeline — master orchestrator for the COMI Upscaled workflow.

Each step is a function that takes (cfg, progress_bar) and returns
True on success, False on skip, raises on failure.
"""

import hashlib
import json
import os
import sys
import subprocess
import shutil
import urllib.error
import urllib.request
from pathlib import Path

from setup_wizard import config, ui

# ── Path helpers ─────────────────────────────────────

ROOT = Path(__file__).resolve().parent.parent


def _p(*parts):
    return str(ROOT.joinpath(*parts))


def _py():
    """Return the python interpreter to use."""
    return sys.executable or "python"


# ── Step implementations ─────────────────────────────

def step_detect(cfg, progress):
    """Detect system capabilities — OS, GPU, tools."""
    task = progress.add_task("  Detecting system...", total=1)
    ui.info(f"Python:  {sys.version.split()[0]}")
    import platform as _pl
    ui.info(f"System:  {_pl.system()} {_pl.release()}")
    ui.info(f"Machine: {_pl.machine()}")

    # Check RealESRGAN
    esrgan = _p("tools", "realesrgan-ncnn-vulkan-v0.2.0-windows", "realesrgan-ncnn-vulkan.exe")
    if os.path.exists(esrgan):
        ui.success("RealESRGAN found")
    else:
        ui.warn("RealESRGAN not found — upscaling will be unavailable")

    progress.update(task, completed=1)
    return True


def step_find_game(cfg, progress):
    """Locate COMI game files."""
    task = progress.add_task("  Locating game files...", total=1)

    path = cfg["game"]["path"]
    if path and os.path.isdir(path):
        ui.success(f"Game path: {path}")
        progress.update(task, completed=1)
        return True

    # Auto-discover common locations
    candidates = [
        "./game",
        "./Monkey3",
        "./COMI",
        "../COMI",
    ]
    if os.name == "nt":
        candidates += [
            "C:/Program Files/ScummVM/Monkey3",
            "D:/Games/Monkey Island 3",
        ]

    for c in candidates:
        full = _p(c)
        if os.path.isdir(full) and any(f.endswith(".LA0") for f in os.listdir(full)):
            cfg["game"]["path"] = os.path.abspath(full)
            ui.success(f"Found game: {cfg['game']['path']}")
            progress.update(task, completed=1)
            return True

    progress.update(task, completed=1)
    return False  # caller will prompt


def step_extract(cfg, progress):
    """Extract assets from game files (backgrounds, objects, cutscenes, costumes, fonts)."""
    if cfg["mode"] == "bring-your-own":
        ui.info("Bring-your-own mode — skipping extraction")
        return False  # skipped

    task = progress.add_task("  Extracting assets...", total=1)

    export_script = _p("scripts", "export_all.sh")
    if not os.path.exists(export_script):
        ui.warn("export_all.sh not found — skipping extraction")
        progress.update(task, completed=1)
        return False

    ui.info("This may take a few minutes...")
    result = subprocess.run(
        ["bash", export_script],
        cwd=ROOT, capture_output=True, text=True, timeout=600
    )

    if result.returncode == 0:
        ui.success("Assets extracted!")
        progress.update(task, completed=1)
        return True
    else:
        ui.error(f"Extraction failed (exit {result.returncode})")
        ui.warn(result.stderr[-300:] if result.stderr else "No details")
        progress.update(task, completed=1)
        return False


def step_upscale(cfg, progress):
    """Upscale backgrounds, objects, object layers, and costumes."""
    if cfg["mode"] == "express":
        ui.info("Express mode — skipping upscale")
        return False
    if cfg["mode"] == "bring-your-own":
        ui.info("Bring-your-own mode — skipping upscale")
        return False
    if not cfg["upscale"]["enabled"]:
        ui.info("Upscaling disabled in config — skipping")
        return False

    # ── Backgrounds ──
    task_bg = progress.add_task("  [bold]Backgrounds[/]", total=40)
    bg_script = _p("config", "upscale", "batch_upscale.sh")
    if os.path.exists(bg_script):
        subprocess.run(["bash", bg_script], cwd=ROOT, capture_output=True, timeout=600)
        done_bg = len(os.listdir(_p("assets", "upscaled", "backgrounds")))
        progress.update(task_bg, completed=done_bg)
        ui.success(f"Backgrounds: {done_bg} upscaled")
    else:
        progress.update(task_bg, completed=40)

    # ── Objects + layers ──
    task_ob = progress.add_task("  [bold]Objects + Layers[/]", total=834)
    obj_script = _p("config", "upscale", "upscale_objects.sh")
    if os.path.exists(obj_script):
        subprocess.run(["bash", obj_script], cwd=ROOT, capture_output=True, timeout=600)
        for d in ("objects", "objects_layers"):
            p = _p("assets", "upscaled", d)
            if os.path.isdir(p):
                progress.update(task_ob, advance=len(os.listdir(p)))
    else:
        progress.update(task_ob, completed=834)

    # ── Costumes (batch RealESRGAN) ──
    task_co = progress.add_task("  [bold]Costumes[/]", total=25_304)
    esrgan = _p("tools", "realesrgan-ncnn-vulkan-v0.2.0-windows", "realesrgan-ncnn-vulkan.exe")
    # Same models path as config/upscale/*.sh (MODELS_DIR there).
    models_dir = _p("tools", "realesrgan-ncnn-vulkan-v0.2.0-windows", "models")
    src = _p("assets", "extracted", "COMI", "costumes")
    dst = _p("assets", "upscaled", "costumes")

    if os.path.exists(esrgan) and os.path.isdir(src) and os.path.isdir(models_dir):
        os.makedirs(dst, exist_ok=True)
        ui.info("Batch upscaling costumes — this will take a while...")
        result = subprocess.run(
            [esrgan, "-i", src, "-o", dst, "-m", models_dir,
             "-n", cfg["upscale"]["model"], "-g", cfg["upscale"]["gpu"]],
            cwd=ROOT, capture_output=True, timeout=86400  # 24h
        )
        done_co = len([f for f in os.listdir(dst) if f.endswith(".png")])
        progress.update(task_co, completed=done_co)
        if result.returncode == 0:
            ui.success(f"Costumes: {done_co} upscaled")
        else:
            ui.warn(f"Costume upscale may have errors (exit {result.returncode})")
    elif not os.path.isdir(models_dir):
        ui.warn("Costume upscale skipped — models directory missing at %s" % models_dir)
        progress.update(task_co, completed=0)
    else:
        ui.warn("Costume upscale skipped — missing tools or source")
        progress.update(task_co, completed=0)

    return True


def step_alpha(cfg, progress):
    """Apply alpha transparency masks to upscaled sprites."""
    if not cfg["alpha"]["enabled"]:
        ui.info("Alpha fixup disabled — skipping")
        return False

    task = progress.add_task("  Alpha transparency fixup...", total=1)

    alpha_script = _p("scripts", "add_costume_alpha.py")
    if os.path.exists(alpha_script):
        ui.info("Applying alpha masks (costumes)...")
        subprocess.run([_py(), alpha_script], cwd=ROOT, capture_output=True, timeout=3600)

    obj_v5 = _p("scripts", "add_object_alpha_v5.py")
    if os.path.exists(obj_v5):
        ui.info("Applying alpha masks (objects)...")
        subprocess.run([_py(), obj_v5], cwd=ROOT, capture_output=True, timeout=600)

    progress.update(task, completed=1)
    ui.success("Alpha fixup complete")
    return True


def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _clean_version(version):
    text = str(version or "").strip()
    if "_v" in text:
        text = text.rsplit("_v", 1)[1]
    elif text[:1] in ("v", "V"):
        text = text[1:]
    return text


def _version_key(version):
    text = _clean_version(version)
    if not text:
        return None
    parts = text.split(".")
    if any(not part.isdigit() for part in parts):
        return None
    return tuple(int(part) for part in parts)


def _version_catalog(catalog_path=None):
    path = Path(catalog_path) if catalog_path is not None else ROOT / "hd_versions.json"
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except OSError as exc:
        raise RuntimeError("HD-Versionskatalog %s nicht lesbar: %s" % (path, exc)) from exc
    except ValueError as exc:
        raise RuntimeError("HD-Versionskatalog %s ist kein gueltiges JSON: %s" % (path, exc)) from exc
    entries = data.get("versions") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        raise RuntimeError(
            "HD-Versionskatalog %s: Feld versions fehlt oder ist keine Liste" % path)
    versions = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        version = str(entry.get("version") or "").strip()
        key = _version_key(version)
        if key is not None:
            versions.append((key, version, entry))
    versions.sort(key=lambda item: item[0])
    return path, versions


def _catalog_entry_complete(entry):
    if entry.get("complete") is not True:
        return False
    recipe = entry.get("recipe")
    if not isinstance(recipe, list) or not recipe:
        return False
    for package in recipe:
        if not isinstance(package, dict):
            return False
        size = package.get("size")
        if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
            return False
        sha = str(package.get("sha256") or "").strip().lower()
        if len(sha) != 64 or any(ch not in "0123456789abcdef" for ch in sha):
            return False
    return True


def _read_json_object(path):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except OSError:
        return None, None
    except ValueError as exc:
        return None, "kein gueltiges JSON: %s" % exc
    if not isinstance(data, dict):
        return None, "enthaelt kein JSON-Objekt"
    return data, None


def _patch_marker_versions(hd_dir, manifest_path=None):
    marker = Path(hd_dir) / ".patches"
    if not marker.is_file():
        return []
    try:
        applied = {
            line.strip()
            for line in marker.read_text(encoding="utf-8").splitlines()
            if line.strip()
        }
    except OSError:
        return []
    manifest = (Path(manifest_path) if manifest_path is not None
                else ROOT / "scripts" / "patches_manifest.txt")
    if not manifest.is_file():
        return []
    found = []
    try:
        lines = manifest.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "|" not in line:
            continue
        parts = [part.strip() for part in line.split("|")]
        if len(parts) < 2:
            continue
        version, filename = parts[0], parts[1]
        key = _version_key(version)
        if key is not None and filename in applied:
            found.append((key, _clean_version(version)))
    return found


def _detect_installed_version(hd_dir, patch_manifest=None):
    hd_dir = Path(hd_dir)
    candidates = []
    notes = []
    hd_json = hd_dir / "hd.json"
    if hd_json.is_file():
        data, problem = _read_json_object(hd_json)
        if problem:
            notes.append("hd.json: %s" % problem)
        else:
            version = str(data.get("version") or "").strip()
            key = _version_key(version)
            if key is None:
                notes.append("hd.json hat keine numerische Version (%r)" % version)
            elif version == "0.0.0":
                notes.append("hd.json traegt Platzhalterversion 0.0.0")
            else:
                candidates.append((key, version, "hd.json"))
    for key, version in _patch_marker_versions(hd_dir, patch_manifest):
        candidates.append((key, version, ".patches"))
    if candidates:
        _key, version, source = max(candidates, key=lambda item: item[0])
        return version, source, notes
    return None, None, notes


def _write_hd_json_version(hd_dir, version):
    hd_json = Path(hd_dir) / "hd.json"
    if not hd_json.is_file():
        return False
    data, problem = _read_json_object(hd_json)
    if problem or data is None:
        return False
    current = str(data.get("version") or "").strip()
    if current == version:
        return False
    data["version"] = version
    if "manifest_sha256" in data:
        blob = json.dumps(
            {key: value for key, value in data.items() if key != "manifest_sha256"},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
        data["manifest_sha256"] = hashlib.sha256(blob).hexdigest()
    tmp = hd_json.with_name(hd_json.name + ".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, hd_json)
    except OSError:
        if tmp.exists():
            tmp.unlink()
        raise
    return True


def _hd_roots(cfg, target_dir=None):
    if target_dir is not None:
        return [Path(target_dir)]
    roots = []
    ziel = (cfg.get("install") or {}).get("ziel")
    if ziel:
        base = Path(ziel)
        roots.extend([base / "hd", base])
    roots.extend([
        ROOT / "hd",
        ROOT / "ScummVM" / "monkey3" / "hd",
        ROOT / "game" / "hd",
    ])
    seen = set()
    unique = []
    for root in roots:
        text = str(root)
        if text not in seen:
            seen.add(text)
            unique.append(root)
    return unique


def _select_hd_dir(cfg, target_dir=None):
    roots = _hd_roots(cfg, target_dir)
    for root in roots:
        if (root / "hd.json").is_file():
            return root
    for root in roots:
        if root.is_dir():
            return root
    return roots[0]


def step_versions(cfg, progress, target_dir=None, catalog_path=None):
    """Identify the installed HD texture version and report updates.

    Reads ``hd_versions.json`` and the local pack version from ``hd.json`` or
    applied patch markers. A complete catalog version must carry a recipe with
    positive package sizes and 64-hex sha256 values. The step only reads local
    metadata and never downloads. A placeholder or stale ``hd.json`` version is
    replaced atomically when patch markers prove the applied version.
    """
    task = progress.add_task("  HD texture version...", total=1)
    try:
        catalog, entries = _version_catalog(catalog_path)
    except RuntimeError as exc:
        ui.warn(str(exc))
        progress.update(task, completed=1)
        return False
    if not entries:
        ui.warn("HD-Versionskatalog %s enthaelt keine numerischen Versionen" % catalog)
        progress.update(task, completed=1)
        return False

    latest_key, latest_version, _latest_entry = entries[-1]
    complete = [item for item in entries if _catalog_entry_complete(item[2])]
    if not complete:
        ui.warn(
            "HD-Versionskatalog %s hat keine vollstaendige Version mit Groesse und SHA256"
            % catalog)
        progress.update(task, completed=1)
        return False
    available_key, available_version, _available_entry = complete[-1]

    hd_dir = _select_hd_dir(cfg, target_dir)
    installed, source, notes = _detect_installed_version(hd_dir)
    for note in notes:
        ui.warn("HD-Paket %s: %s" % (hd_dir, note))
    if installed is None:
        ui.info("HD-Textur Version: nicht installiert in %s; verfuegbare Version %s"
                % (hd_dir, available_version))
    else:
        if source == ".patches" and (hd_dir / "hd.json").is_file():
            try:
                if _write_hd_json_version(hd_dir, installed):
                    ui.info("hd.json Version auf %s aktualisiert (Quelle: Patch-Marker)"
                            % installed)
            except OSError as exc:
                ui.warn("hd.json Version konnte nicht atomar geschrieben werden: %s" % exc)
        installed_key = _version_key(installed)
        if installed_key == available_key:
            ui.success("HD-Textur Version %s: aktuell" % installed)
        elif installed_key is not None and installed_key < available_key:
            ui.warn("HD-Textur Version: installiert %s, Update verfuegbar auf %s"
                    % (installed, available_version))
        elif installed_key is not None and installed_key > available_key:
            ui.info("HD-Textur Version: installiert %s, neuer als verfuegbare vollstaendige Version %s"
                    % (installed, available_version))
        else:
            ui.warn("HD-Textur Version %s ist nicht mit Katalogversion %s vergleichbar"
                    % (installed, available_version))
    if latest_key > available_key:
        ui.info(
            "Katalog fuehrt %s als neueste Version, aber unvollstaendig; nicht als Update angeboten"
            % latest_version)
    progress.update(task, completed=1)
    return True


def _model_url(entry):
    urls = entry.get("url")
    if isinstance(urls, str):
        return urls.strip() or None
    if not isinstance(urls, dict):
        return None
    if os.name == "nt":
        platform = "windows"
    elif sys.platform == "darwin":
        platform = "macos"
    else:
        platform = "linux"
    url = urls.get(platform) or urls.get("linux")
    if not url:
        for value in urls.values():
            if value:
                url = value
                break
    return url.strip() if isinstance(url, str) and url.strip() else None


def step_models(cfg, progress, target_dir=None):
    """Fetch missing model weights listed in pipeline_components.json.

    Every entry with ``target_dir`` ``models`` and a ``file_name`` is checked
    below ``models/`` (or ``target_dir`` for tests). A present file with the
    expected sha256 is kept and reported without any network request. Missing
    or mismatching files are downloaded from the verified URL into a ``.part``
    file, checked for bytes and sha256, and only then moved into place.
    """
    manifest_path = _p("setup_wizard", "pipeline_components.json")
    with open(manifest_path, encoding="utf-8") as handle:
        manifest = json.load(handle)

    entries = [
        entry for entry in manifest.get("components", [])
        if entry.get("target_dir") == "models" and entry.get("file_name")
    ]
    if not entries:
        ui.info("No model weights listed in pipeline_components.json")
        return False

    models_root = Path(target_dir) if target_dir is not None else Path(_p("models"))
    models_root.mkdir(parents=True, exist_ok=True)
    task = progress.add_task("  Model weights...", total=len(entries))
    did_work = False

    for index, entry in enumerate(entries):
        name = entry["file_name"]
        expected_sha = (entry.get("sha256") or "").strip().lower() or None
        url = _model_url(entry)
        dest = models_root / name

        if dest.is_file():
            if expected_sha:
                actual_sha = _sha256_file(dest)
                if actual_sha == expected_sha:
                    ui.info("%s: present, sha256 %s ok - no download"
                            % (name, actual_sha))
                    did_work = True
                    progress.update(task, completed=index + 1)
                    continue
                ui.warn("%s: present, sha256 %s differs from expected %s - downloading fresh copy"
                        % (name, actual_sha, expected_sha))
            else:
                ui.info("%s: present, no sha256 in manifest - kept as is" % name)
                progress.update(task, completed=index + 1)
                continue

        if not url or not expected_sha:
            ui.warn("%s: missing and no verified source (url/sha256) in pipeline_components.json - skipped"
                    % name)
            progress.update(task, completed=index + 1)
            continue

        tmp = dest.with_name(dest.name + ".part")
        try:
            ui.info("Downloading %s from %s" % (name, url))
            request = urllib.request.Request(url, headers={"User-Agent": "comi-setup-wizard"})
            digest = hashlib.sha256()
            total = 0
            with urllib.request.urlopen(request, timeout=60) as response, open(tmp, "wb") as out:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    out.write(chunk)
                    digest.update(chunk)
                    total += len(chunk)
            actual_sha = digest.hexdigest()
            expected_bytes = entry.get("bytes")
            if expected_bytes is not None and total != int(expected_bytes):
                raise RuntimeError(
                    "Checksum mismatch for %s: got %d bytes, expected %d"
                    % (name, total, int(expected_bytes)))
            if actual_sha != expected_sha:
                raise RuntimeError(
                    "Checksum mismatch for %s: got sha256 %s, expected %s"
                    % (name, actual_sha, expected_sha))
            os.replace(tmp, dest)
            ui.success("%s: downloaded %d bytes, sha256 %s ok"
                       % (name, total, actual_sha))
            did_work = True
        except RuntimeError:
            if tmp.exists():
                tmp.unlink()
            raise
        except Exception as exc:
            if tmp.exists():
                tmp.unlink()
            raise RuntimeError("Download failed for %s from %s: %s" % (name, url, exc)) from exc
        progress.update(task, completed=index + 1)

    return did_work


def step_alpha_bleed(cfg, progress):
    """Fill the 1x key mask, bleed colour below alpha 0, then upscale (alpha.edge)."""
    if not cfg["alpha"].get("enabled", True):
        ui.info("Alpha fixup disabled — skipping alpha bleed")
        return False
    if cfg["alpha"].get("edge", "filter") != "bleed":
        ui.info("Alpha edge mode 'filter' — using existing alpha fixup")
        return False
    if cfg["mode"] in ("express", "bring-your-own"):
        ui.info(f"{cfg['mode']} mode — skipping alpha bleed")
        return False

    from setup_wizard import upscale_backend

    backend, kaggle = upscale_backend.backend_settings(cfg)
    model_path = os.environ.get("COMI_MODEL_PATH") or upscale_backend.default_model_path()
    if not os.path.isfile(model_path):
        ui.warn("Alpha bleed skipped - model weights missing at %s" % model_path)
        return False

    keyfill = bool(cfg["alpha"].get("keyfill", True))
    key_distance = int(cfg["alpha"].get("key_distance", 20))
    key_transparent = bool(cfg["alpha"].get("key_transparent", True))
    if keyfill and backend != "local":
        ui.warn("Keyfill runs in the local backend only - %s uses the plain bleed" % backend)
    groups = [
        ("objects", "objects_bleed"),
        ("objects_layers", "objects_layers_bleed"),
    ]
    did_work = False
    for src_name, out_name in groups:
        source = _p("assets", "extracted", "COMI", "IMAGES", src_name)
        reference = _p("hd", src_name)
        if not os.path.isdir(reference):
            reference = _p("game", "hd", src_name)
        output = _p("assets", "upscaled", out_name)
        if not os.path.isdir(source) or not os.path.isdir(reference):
            ui.warn("Alpha bleed skipped for %s - missing 1x source or 4x alpha reference" % src_name)
            continue

        task = progress.add_task("  Keyfill + bleed + upscale (%s)..." % src_name, total=100)

        def report(done, total=None, name=None, task=task):
            if total is None:
                progress.update(task, description="  Kaggle: %s" % done)
            else:
                progress.update(task, completed=int(done * 100 / max(total, 1)))

        ui.info("%s: filling key mask and colour below alpha 0, then upscaling..." % src_name)
        ui.info("Backend: %s" % backend)
        stats = upscale_backend.upscale_dir(
            source, output, model_path, workers=2, reference_dir=reference,
            alpha_interp="bilinear", backend=backend, kaggle=kaggle, progress=report,
            keyfill=keyfill, key_distance=key_distance,
            key_transparent=key_transparent)
        progress.update(task, completed=100)
        ui.success(
            "%s: %s written, %s skipped, %s alpha pixels differ"
            % (src_name, stats["written"], stats["skipped"], stats["alpha_diff"]))
        did_work = True
    # Kostueme genauso behandeln, aber ohne Keyfill: ihre Transparenz kommt aus der Cel-Maske,
    # nicht aus einer Schluesselfarbe. Ohne diesen Schritt bleibt die Farbe unter Alpha 0 stehen
    # und der Upscaler zieht sie in die Kante; im Pack war das der weisse Saum am Nebel
    # (Kostuem 0013_AKOS_0063, Issue #51).
    source = _p("assets", "extracted", "COMI", "costumes")
    reference = _p("hd", "costumes")
    output = _p("assets", "upscaled", "costumes_bleed")
    if os.path.isdir(source) and os.path.isdir(reference):
        task = progress.add_task("  Bleed + upscale (costumes)...", total=100)

        def report_c(done, total=None, name=None, task=task):
            if total is None:
                progress.update(task, description="  %s" % done)
            else:
                progress.update(task, completed=int(done * 100 / max(total, 1)))

        stats = upscale_backend.upscale_dir(
            source, output, model_path, workers=2, reference_dir=reference,
            alpha_interp="bilinear", backend=backend, kaggle=kaggle, progress=report_c,
            keyfill=False, key_transparent=False)
        progress.update(task, completed=100)
        ui.success("costumes: %s written, %s skipped, %s alpha pixels differ"
                   % (stats["written"], stats["skipped"], stats["alpha_diff"]))
        did_work = True
    else:
        ui.info("Costume bleed skipped - extracted costumes or HD reference missing")
    return did_work


def step_deploy(cfg, progress):
    """Copy upscaled assets to the ScummVM HD directory."""
    task = progress.add_task("  Deploying HD assets...", total=1)

    deploy_script = _p("scripts", "deploy_hd.py")
    if os.path.exists(deploy_script):
        for label, src_dir, dst_dir in [
            ("Costumes", "assets/upscaled/costumes", "game/hd/costumes"),
            ("Fonts", "assets/upscaled/fonts", "game/hd/fonts"),
        ]:
            full_src = _p(src_dir)
            full_dst = _p(dst_dir)
            if os.path.isdir(full_src):
                os.makedirs(full_dst, exist_ok=True)
                subprocess.run(
                    [_py(), deploy_script, "--src", full_src, "--dst", full_dst],
                    cwd=ROOT, capture_output=True, timeout=600
                )
                ui.success(f"{label} deployed")

    if cfg["alpha"].get("edge", "filter") == "bleed":
        for src_name, dst_name in [
            ("objects_bleed", "objects"),
            ("objects_layers_bleed", "objects_layers"),
        ]:
            bleed_src = _p("assets", "upscaled", src_name)
            bleed_dst = _p("game", "hd", dst_name)
            if os.path.isdir(bleed_src):
                os.makedirs(bleed_dst, exist_ok=True)
                for f in os.listdir(bleed_src):
                    if f.endswith(".png"):
                        shutil.copy2(os.path.join(bleed_src, f),
                                     os.path.join(bleed_dst, f))
                ui.success(f"Bleed {dst_name} deployed")

    # Also copy backgrounds if they exist at root level
    hd_root = _p("game", "hd")
    bg_src = _p("assets", "upscaled", "backgrounds")
    if os.path.isdir(bg_src):
        for f in os.listdir(bg_src):
            if f.endswith(".png") and not os.path.exists(os.path.join(hd_root, f"bg_{f}")):
                shutil.copy2(os.path.join(bg_src, f), os.path.join(hd_root, f"bg_{f}"))

    progress.update(task, completed=1)
    return True


def step_manifest(cfg, progress):
    """Generate hd_manifest.json."""
    task = progress.add_task("  Generating manifest...", total=1)
    manifest_script = _p("scripts", "hd_manifest_gen.py")
    if os.path.exists(manifest_script):
        subprocess.run([_py(), manifest_script], cwd=ROOT, capture_output=True, timeout=60)
    else:
        ui.warn("hd_manifest_gen.py not found")
    progress.update(task, completed=1)
    return True


def step_assets_download(cfg, progress):
    """Download and install the pre-built texture packs (express mode).

    Ruft denselben Installer auf, den auch der Kommandozeilenweg benutzt:
    ``scripts/install.sh --holen`` liest scripts/assets_manifest.txt, laedt nur die
    Pakete, deren Bausteine fehlen, prueft die Groesse und entpackt sie nach hd/.
    Damit gibt es einen Installationsweg statt zweier.
    """
    if cfg["mode"] != "express":
        return False

    script = _p("scripts", "install.sh")
    if not os.path.exists(script):
        ui.warn("scripts/install.sh fehlt, Assets muessen von Hand kopiert werden")
        return False

    ziel = (cfg.get("install") or {}).get("ziel") or str(ROOT)
    task = progress.add_task("  Texturpakete holen und installieren...", total=1)
    ui.info("Ziel: %s" % ziel)
    result = subprocess.run(["bash", script, "--holen", "--ziel", ziel],
                            cwd=ROOT, capture_output=True, text=True)
    progress.update(task, completed=1)
    if result.returncode != 0:
        ui.error("Installation fehlgeschlagen (exit %d)" % result.returncode)
        tail = (result.stderr or result.stdout or "").strip().splitlines()[-6:]
        for line in tail:
            ui.warn(line)
        return False
    for line in (result.stdout or "").strip().splitlines()[-8:]:
        ui.info(line)
    ui.success("Texturpakete installiert")
    return True


EXPECTED_VIDEOS = 15


def _valid_san_video(name):
    """True fuer ``<SAN>.mp4`` (nur ASCII-Buchstaben/Ziffern im Stamm)."""
    if not name.endswith(".mp4"):
        return False
    stem = name[:-4]
    if not stem:
        return False
    return all(("A" <= c <= "Z") or ("a" <= c <= "z") or ("0" <= c <= "9")
               for c in stem)


def _scan_videos(video_dir):
    """Return real SAN videos and ignored ``.ia.mp4`` derivatives."""
    video_dir = Path(video_dir)
    if not video_dir.is_dir():
        return [], []
    real = []
    derivatives = []
    try:
        entries = sorted(video_dir.iterdir())
    except OSError:
        return [], []
    for entry in entries:
        if not entry.is_file():
            continue
        name = entry.name
        if name.endswith(".ia.mp4"):
            derivatives.append(name)
        elif _valid_san_video(name):
            real.append(name)
    return real, derivatives


def _ini_ffmpeg_path(ini_path):
    """Read ``[comi] ffmpeg_path`` from a scummvm.ini (None if absent)."""
    try:
        text = Path(ini_path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    section = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            continue
        if section and section.lower() == "comi" and "=" in line:
            key, value = line.split("=", 1)
            if key.strip().lower() == "ffmpeg_path":
                value = value.strip().strip('"')
                if value:
                    return value
    return None


def _resolve_ffmpeg(value):
    """Resolve a configured ffmpeg path/command the way the engine uses it."""
    expanded = os.path.expanduser(value)
    if os.path.dirname(expanded):
        if os.path.isfile(expanded) and os.access(expanded, os.X_OK):
            return expanded
        return None
    return shutil.which(value)


def _ffmpeg_check(game_dir, ini_path=None):
    """Return (available, detail, configured_path, ini_file)."""
    candidates = ([Path(ini_path)] if ini_path is not None
                  else [Path(game_dir) / "scummvm.ini", ROOT / "scummvm.ini"])
    configured = None
    ini_used = None
    for candidate in candidates:
        if candidate.is_file():
            ini_used = candidate
            configured = _ini_ffmpeg_path(candidate)
            break
    if configured:
        resolved = _resolve_ffmpeg(configured)
        if resolved:
            return (True, "[comi] ffmpeg_path=%s (%s)" % (configured, resolved),
                    configured, ini_used)
        return (False, "[comi] ffmpeg_path=%s nicht gefunden oder nicht ausfuehrbar"
                % configured, configured, ini_used)
    resolved = shutil.which("ffmpeg")
    if resolved:
        return (True, "PATH (%s)" % resolved, None, ini_used)
    return (False, "nicht im PATH und [comi] ffmpeg_path nicht gesetzt",
            None, ini_used)


def _report_ffmpeg(game_dir, ini_path=None):
    available, detail, configured, ini_used = _ffmpeg_check(game_dir, ini_path)
    if available:
        ui.success("Videos: ffmpeg bereit (%s)" % detail)
        return True
    ini_label = str(ini_used) if ini_used is not None else "scummvm.ini"
    if configured:
        ui.warn(
            "Videos: ffmpeg unter [comi] ffmpeg_path=%s nicht nutzbar (%s) in %s; "
            "ffmpeg_path korrigieren oder aus dem PATH nehmen. Ohne ffmpeg faellt "
            "die Wiedergabe still auf 8-Bit zurueck (smush_player.cpp:1307)."
            % (configured, detail, ini_label))
    else:
        ui.warn(
            "Videos: ffmpeg fehlt (%s; %s). HD-Videos werden dann still in "
            "8-Bit-Qualitaet abgespielt (smush_player.cpp:1307). ffmpeg in den PATH "
            "legen oder [comi] ffmpeg_path in scummvm.ini setzen."
            % (detail, ini_label))
    return False


def step_videos(cfg, progress, target_dir=None, script=None, dry_run=False,
                ini_path=None):
    """HD-Cutscenes erkennen, fehlende ueber install.sh holen, ffmpeg pruefen.

    Erkennt vorhandene ``<hd_path>/videos/<SAN>.mp4``; ``.ia.mp4``-Derivate
    werden ignoriert, weil das Spiel nur den SAN-Namen sucht. Fehlende Videos
    holt der bestehende Schritt ``hole_videos`` in ``scripts/install.sh``
    (``--holen --ziel``) - dieselbe archive.org-Quelle, kein zweiter
    Download-Weg. ``dry_run=True`` bleibt ohne Netz und zeigt nur Stand und
    Holbefehl. Danach prueft der Schritt ``ffmpeg`` aus dem PATH oder
    ``[comi] ffmpeg_path`` in ``scummvm.ini`` und meldet den stillen
    8-Bit-Rueckfall, wenn ffmpeg fehlt.
    """
    task = progress.add_task("  Videos...", total=1)

    def done(result):
        progress.update(task, completed=1)
        return result

    hd_dir = Path(_select_hd_dir(cfg, target_dir))
    game_dir = hd_dir.parent if hd_dir.name == "hd" else hd_dir
    video_dir = game_dir / "hd" / "videos"
    real, derivatives = _scan_videos(video_dir)
    if derivatives:
        shown = ", ".join(derivatives[:5])
        extra = " (+%d)" % (len(derivatives) - 5) if len(derivatives) > 5 else ""
        ui.info("Videos: .ia.mp4-Derivate ignoriert (%s%s); das Spiel sucht nur "
                "<SAN>.mp4" % (shown, extra))
    existing = len(real)
    missing = max(0, EXPECTED_VIDEOS - existing)

    if existing >= EXPECTED_VIDEOS:
        ui.success("Videos: %d/%d vorhanden in %s"
                   % (existing, EXPECTED_VIDEOS, video_dir))
        return done(_report_ffmpeg(game_dir, ini_path))

    if dry_run:
        ui.info("Videos: %d/%d vorhanden in %s, %d fehlen (Trockenlauf ohne Netz)"
                % (existing, EXPECTED_VIDEOS, video_dir, missing))
        ui.info("Videos holen mit: bash scripts/install.sh --holen --ziel %s"
                % game_dir)
        _report_ffmpeg(game_dir, ini_path)
        return done(False)

    installer = (Path(script) if script is not None
                 else ROOT / "scripts" / "install.sh")
    if not installer.is_file():
        ui.warn("Videos: scripts/install.sh nicht gefunden: %s; %d/%d vorhanden "
                "in %s, %d fehlen" % (installer, existing, EXPECTED_VIDEOS,
                                      video_dir, missing))
        _report_ffmpeg(game_dir, ini_path)
        return done(False)

    ui.info("Videos: %d/%d vorhanden in %s; hole fehlende ueber %s --holen"
            % (existing, EXPECTED_VIDEOS, video_dir, installer))
    try:
        res = subprocess.run(
            ["bash", str(installer), "--holen", "--ziel", str(game_dir)],
            cwd=ROOT, capture_output=True, text=True, timeout=7200)
    except (OSError, subprocess.TimeoutExpired) as exc:
        ui.warn("Videos: scripts/install.sh konnte nicht laufen: %s" % exc)
        _report_ffmpeg(game_dir, ini_path)
        return done(False)
    for line in (res.stdout or "").strip().splitlines():
        low = line.lower()
        if "video" in low or ".mp4" in low:
            ui.info(line)
    if res.returncode != 0:
        tail = (res.stderr or res.stdout or "").strip().splitlines()[-3:]
        ui.warn("Videos: install.sh --holen endete mit exit %d%s"
                % (res.returncode, (": " + " | ".join(tail)) if tail else ""))

    real, derivatives = _scan_videos(video_dir)
    existing = len(real)
    if existing >= EXPECTED_VIDEOS:
        ui.success("Videos: %d/%d vorhanden in %s"
                   % (existing, EXPECTED_VIDEOS, video_dir))
        videos_ok = True
    elif existing > 0:
        ui.warn("Videos: %d/%d vorhanden in %s, %d fehlen; ohne passende Videos "
                "spielt die Szene in 8-Bit"
                % (existing, EXPECTED_VIDEOS, video_dir,
                   max(0, EXPECTED_VIDEOS - existing)))
        videos_ok = False
    else:
        ui.warn("Videos: keine <SAN>.mp4 in %s; Installer-Ausgabe pruefen"
                % video_dir)
        videos_ok = False
    ffmpeg_ok = _report_ffmpeg(game_dir, ini_path)
    return done(videos_ok and ffmpeg_ok)


def _music_map(map_path=None):
    path = (Path(map_path) if map_path is not None
            else ROOT / "tools" / "music_map" / "hq_music_map.json")
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except OSError as exc:
        raise RuntimeError("Musik-Cue-Karte %s nicht lesbar: %s" % (path, exc)) from exc
    except ValueError as exc:
        raise RuntimeError("Musik-Cue-Karte %s ist kein gueltiges JSON: %s"
                           % (path, exc)) from exc
    if not isinstance(data, dict):
        raise RuntimeError("Musik-Cue-Karte %s enthaelt kein JSON-Objekt" % path)
    if not data:
        raise RuntimeError("Musik-Cue-Karte %s enthaelt keine Cues" % path)
    cues = {}
    for cue, entry in data.items():
        if not isinstance(entry, dict):
            raise RuntimeError("Musik-Cue-Karte %s: Eintrag %s ist kein Objekt"
                               % (path, cue))
        ost = str(entry.get("ost") or "").strip()
        if not ost:
            raise RuntimeError("Musik-Cue-Karte %s: Cue %s hat kein ost"
                               % (path, cue))
        cues[str(cue)] = ost
    return path, cues


def _music_names(ost_wav):
    """Return the archive.org base name and the output WAV name (without ext)."""
    name = str(ost_wav or "").strip()
    if name.lower().endswith(".wav"):
        name = name[:-4]
    if name.startswith("ost_"):
        name = name[4:]
    return name, name.replace("_", " ")


def _music_audio_name(ost_wav):
    return _music_names(ost_wav)[1] + ".wav"


def _music_ost_source(ost_dir, ost_wav):
    base, spaced = _music_names(ost_wav)
    for candidate in (base, spaced):
        for ext in (".flac", ".FLAC", ".mp3", ".MP3"):
            path = Path(ost_dir) / (candidate + ext)
            if path.is_file():
                return path
    return None


def _music_source_cues(cues, ost_dir):
    if not ost_dir.is_dir():
        return 0
    seen = {}
    covered = 0
    for ost_wav in cues.values():
        if ost_wav not in seen:
            seen[ost_wav] = _music_ost_source(ost_dir, ost_wav) is not None
        if seen[ost_wav]:
            covered += 1
    return covered


def _music_installed_cues(cues, audio_dir):
    if not audio_dir.is_dir():
        return 0
    seen = {}
    covered = 0
    for ost_wav in cues.values():
        if ost_wav not in seen:
            output = _music_audio_name(ost_wav)
            seen[ost_wav] = (audio_dir / output).is_file()
        if seen[ost_wav]:
            covered += 1
    return covered


def step_music(cfg, progress, target_dir=None, map_path=None, ost_dir=None,
               convert_script=None):
    """Report CD-music coverage and convert a configured OST folder locally.

    Reads ``tools/music_map/hq_music_map.json`` (125 cues), checks existing
    ``hd/audio/*.wav`` coverage and, when ``music.ost_dir`` is configured, runs
    the existing ``tools/music_map/convert_ost.py`` with the local ``ffmpeg``.
    Existing WAV files are kept by the converter. The step never downloads:
    missing ffmpeg or OST sources produce a clear warning and no network call.
    """
    task = progress.add_task("  CD-Musik...", total=1)

    def done(result):
        progress.update(task, completed=1)
        return result

    music_cfg = cfg.get("music") or {}
    if not music_cfg.get("enabled", True):
        ui.info("CD-Musik in config deaktiviert - uebersprungen")
        return done(False)

    try:
        map_file, cues = _music_map(map_path)
    except RuntimeError as exc:
        ui.warn(str(exc))
        return done(False)

    hd_dir = Path(_select_hd_dir(cfg, target_dir))
    game_dir = hd_dir.parent if hd_dir.name == "hd" else hd_dir
    audio_dir = game_dir / "hd" / "audio"
    configured_ost = (ost_dir if ost_dir is not None
                      else str(music_cfg.get("ost_dir") or "").strip())
    ost_path = Path(configured_ost).expanduser() if configured_ost else None

    total = len(cues)
    installed = _music_installed_cues(cues, audio_dir)
    if ost_path is None:
        ui.info("CD-Musik: %d/%d Cues in %s installiert; music.ost_dir mit "
                "OST-Ordner (FLAC/MP3) setzen" % (installed, total, audio_dir))
        return done(True)

    if not ost_path.is_dir():
        ui.warn("CD-Musik: OST-Ordner nicht gefunden: %s" % ost_path)
        return done(False)

    source_cues = _music_source_cues(cues, ost_path)
    ui.info("CD-Musik: %d/%d OST-Quellen in %s, %d/%d Cues in %s installiert"
            % (source_cues, total, ost_path, installed, total, audio_dir))
    if installed >= total:
        ui.success("CD-Musik: %d/%d Cues in %s komplett"
                   % (installed, total, audio_dir))
        return done(True)
    if source_cues == 0:
        ui.warn("CD-Musik: keine passenden FLAC/MP3-Dateien fuer die %d Cues in %s"
                % (total, ost_path))
        return done(False)

    script = (Path(convert_script) if convert_script is not None
              else ROOT / "tools" / "music_map" / "convert_ost.py")
    if not script.is_file():
        ui.warn("CD-Musik: convert_ost.py nicht gefunden: %s" % script)
        return done(False)
    if shutil.which("ffmpeg") is None:
        ui.warn("CD-Musik: ffmpeg fehlt im PATH; %d/%d Cues in %s, %d Cues "
                "ueber OST-Quellen moeglich; ffmpeg installieren oder "
                "Launcher-Musikimport nutzen"
                % (installed, total, audio_dir, source_cues))
        return done(False)

    try:
        res = subprocess.run(
            [_py(), str(script), str(ost_path), str(game_dir)],
            cwd=ROOT, capture_output=True, text=True, timeout=1800)
    except (OSError, subprocess.TimeoutExpired) as exc:
        ui.warn("CD-Musik: convert_ost.py konnte nicht laufen: %s" % exc)
        return done(False)
    if res.returncode != 0:
        tail = (res.stderr or res.stdout or "").strip().splitlines()[-3:]
        ui.warn("CD-Musik: convert_ost.py fehlgeschlagen (exit %d): %s"
                % (res.returncode, " | ".join(tail) or "keine Ausgabe"))
        return done(False)
    for line in (res.stdout or "").strip().splitlines()[-6:]:
        ui.info(line)
    installed = _music_installed_cues(cues, audio_dir)
    if installed == 0:
        ui.warn("CD-Musik: convert_ost.py lief, aber keine WAVs in %s gefunden"
                % audio_dir)
        return done(False)
    ui.success("CD-Musik: %d/%d Cues in %s abgedeckt (Karte %s)"
               % (installed, total, audio_dir, map_file))
    return done(True)


def step_edge_check(cfg, progress):
    """Weisse Farbe unter Alpha 0 in den Texturen finden (und optional fuellen).

    Der Fehler ist im Pack aufgetreten: durchsichtige Pixel trugen Weiss, der Upscaler
    zog es in die Kante und das Motiv bekam einen hellen Saum (Issue #51, Nebel Raum 13).
    Der Schritt meldet solche Dateien nach dem Deploy. Mit alpha.repair_white=true werden
    sie gleich gefuellt; Alpha bleibt dabei unangetastet.
    """
    script = _p("scripts", "fix_white_alpha.py")
    if not os.path.exists(script):
        ui.warn("fix_white_alpha.py not found, skipping edge check")
        return False
    hd = None
    for kandidat in (_p("hd"), _p("game", "hd"), _p("ScummVM", "monkey3", "hd")):
        if os.path.isdir(kandidat):
            hd = kandidat
            break
    ordner = [os.path.join(hd, n) for n in ("costumes", "objects", "objects_layers")
              if hd and os.path.isdir(os.path.join(hd, n))]
    if not ordner:
        ui.warn("HD directory not found")
        return False
    reparieren = bool(cfg["alpha"].get("repair_white", False))
    args = [_py(), script] + ordner + (["--reparieren"] if reparieren else [])
    res = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=3600)
    zeilen = [z for z in (res.stdout or "").splitlines() if z.strip()]
    befund = [z for z in zeilen if z.startswith("Befund") or z.startswith("gefuellt")]
    for z in befund[:20]:
        ui.info("  " + z)
    if len(befund) > 20:
        ui.info("  ... %d weitere" % (len(befund) - 20))
    if zeilen:
        ui.info("  " + zeilen[-1])
    if reparieren and befund:
        ui.success("Edge check: %d Datei(en) gefuellt" % len(befund))
    elif befund:
        ui.warn("Edge check: %d Datei(en) mit weisser Farbe unter Alpha 0" % len(befund))
    else:
        ui.success("Edge check: keine weissen Raender")
    return bool(befund)


def step_packcheck(cfg, progress):
    """HD-Pack-Manifest pruefen: Version, Raumabdeckung, Objektzahl."""
    import os
    task = progress.add_task("  Checking HD pack manifest...", total=1)
    script = _p("scripts", "pack_manifest.py")
    hd = str(_select_hd_dir(cfg))
    if not os.path.exists(script):
        ui.warn("pack_manifest.py not found, skipping pack check")
        progress.advance(task)
        return
    if not os.path.isdir(hd):
        ui.warn("HD directory not found at %s" % hd)
        progress.advance(task)
        return
    man = os.path.join(hd, "hd.json")
    installed, source, _notes = _detect_installed_version(hd)
    if os.path.exists(man):
        if source == ".patches" and installed:
            try:
                if _write_hd_json_version(hd, installed):
                    ui.info("  hd.json Version auf %s aktualisiert" % installed)
            except OSError as exc:
                ui.warn("  hd.json Version konnte nicht atomar geschrieben werden: %s" % exc)
        args = [_py(), script, "--pack", hd, "--check"]
    else:
        args = [_py(), script, "--pack", hd, "--name", "downloaded-pack"]
        if installed:
            args += ["--version", installed]
    res = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=120)
    for line in (res.stdout or "").splitlines():
        ui.info("  " + line)
    if res.returncode == 0:
        ui.success("HD pack manifest OK")
    else:
        ui.warn("HD pack manifest reports differences; the game will still start")
    progress.advance(task)

def step_summary(cfg, progress):
    """Show final asset counts."""
    task = progress.add_task("  Final summary...", total=1)

    import os
    hd = _p("ScummVM", "monkey3", "hd")

    def count_png(d):
        p = os.path.join(hd, d)
        if not os.path.isdir(p):
            return 0
        with os.scandir(p) as it:
            return sum(1 for e in it if e.name.endswith(".png"))

    def count_mp4(d):
        p = os.path.join(hd, d)
        if not os.path.isdir(p):
            return 0
        with os.scandir(p) as it:
            return sum(1 for e in it if e.name.endswith(".mp4"))

    bg = len([f for f in os.listdir(hd) if f.startswith("bg_") and f.endswith(".png")]) if os.path.isdir(hd) else 0

    counts = {
        "Backgrounds": bg,
        "Objects": count_png("objects"),
        "Object layers": count_png("objects_layers"),
        "Cutscene videos": count_mp4("videos"),
        "Costumes": count_png("costumes"),
        "Fonts": count_png("fonts"),
    }
    total_assets = sum(counts.values())

    ui.success("All done! HD asset summary:")
    ui.summary_table(counts)
    ui.info(f"Total: {total_assets} HD assets ready")

    progress.update(task, completed=1)
    return True


# ── Pipeline ─────────────────────────────────────────

PIPELINE_STEPS = [
    ("⚓  System Detection",       step_detect),
    ("🏴  Game Files",             step_find_game),
    ("🏷  HD Version",             step_versions),
    ("📦  Pre-upscaled Download",  step_assets_download),
    ("🔧  Extraction",             step_extract),
    ("🎨  Upscaling",              step_upscale),
    ("🎬  Videos",                 step_videos),
    ("🎵  Musik",                  step_music),
    ("✨  Alpha Fixup",            step_alpha),
    ("🧠  Model Weights",          step_models),
    ("🩸  Alpha Bleed",            step_alpha_bleed),
    ("📋  Deploy",                 step_deploy),
    ("📝  Manifest",               step_manifest),
    ("🩹  Edge Check",            step_edge_check),
    ("📦  Pack Check",            step_packcheck),
    ("📊  Summary",                step_summary),
]


class PipelineAborted(Exception):
    """Raised when an external callback requests a clean abort."""


class PipelineStepFailed(RuntimeError):
    """Raised when a step fails while callbacks manage the run."""

    def __init__(self, step, cause):
        self.step = step
        self.cause = cause
        super().__init__(f"Step '{step}' failed: {cause}")


class _ProgressProxy:
    """Pass progress through to the rich Progress while reporting fractions."""

    def __init__(self, inner, step_index, callback, should_abort=None):
        self._inner = inner
        self._step_index = step_index
        self._callback = callback
        self._should_abort = should_abort
        self._tasks = {}

    def _check_abort(self):
        if self._should_abort is not None and self._should_abort():
            raise PipelineAborted("abort requested")

    def _emit(self, task_id, completed=None, total=None, advance=None):
        info = self._tasks.get(task_id)
        if info is None:
            return
        if total is not None:
            info["total"] = total or 0
        if completed is not None:
            info["completed"] = completed
        if advance is not None:
            info["completed"] += advance
        denom = info["total"]
        if denom:
            fraction = max(0.0, min(1.0, float(info["completed"]) / float(denom)))
            if self._callback is not None:
                self._callback(self._step_index, fraction)

    def add_task(self, description, total=100, **kwargs):
        self._check_abort()
        task_id = self._inner.add_task(description, total=total, **kwargs)
        self._tasks[task_id] = {"total": total or 0, "completed": 0}
        return task_id

    def update(self, task_id, *args, **kwargs):
        self._check_abort()
        result = self._inner.update(task_id, *args, **kwargs)
        self._emit(
            task_id,
            completed=kwargs.get("completed"),
            total=kwargs.get("total"),
            advance=kwargs.get("advance"),
        )
        return result

    def advance(self, task_id, advance=1):
        self._check_abort()
        result = self._inner.advance(task_id, advance=advance)
        self._emit(task_id, advance=advance)
        return result

    def __getattr__(self, name):
        return getattr(self._inner, name)


def run(cfg, callbacks=None):
    """Run the full pipeline. Each step is optional and gracefully skipped.

    ``callbacks`` is optional and maps event names to simple callables:
    step_start(index, name, total), progress(index, fraction),
    result(index, status), log(message), error(message, step),
    should_abort(). Without callbacks the behaviour is unchanged.
    """
    callbacks = callbacks or {}
    should_abort = callbacks.get("should_abort")
    log_callback = callbacks.get("log")
    error_callback = callbacks.get("error")
    progress_callback = callbacks.get("progress")
    result_callback = callbacks.get("result")
    step_start_callback = callbacks.get("step_start")

    def check_abort():
        if should_abort is not None and should_abort():
            raise PipelineAborted("abort requested")

    restore_ui = []
    if log_callback is not None:
        for method_name in ("info", "success", "warn", "error"):
            original = getattr(ui, method_name, None)
            if original is None:
                continue

            def make_log(original=original, callback=log_callback):
                def logged(message, *args, **kwargs):
                    callback(str(message))
                    return original(message, *args, **kwargs)
                return logged

            restore_ui.append((method_name, original))
            setattr(ui, method_name, make_log())

    try:
        ui.title_screen()
        ui.panel(
            "Ship's Log",
            f"Mode: {cfg['mode']}\n{config.fmt(cfg)}",
            border_style=ui.WOOD,
        )

        if not cfg["game"]["path"] and cfg["mode"] != "express":
            cfg["game"]["path"] = ui.ask("Path to Monkey Island 3 game folder")

        with ui.progress_bar("Pipeline", total=len(PIPELINE_STEPS)) as progress:
            for step_idx, (name, func) in enumerate(PIPELINE_STEPS):
                check_abort()
                if step_start_callback is not None:
                    step_start_callback(step_idx, name, len(PIPELINE_STEPS))
                step_task = progress.add_task(f"  {name}", total=1)
                active_progress = (
                    _ProgressProxy(progress, step_idx, progress_callback, should_abort)
                    if progress_callback is not None or should_abort is not None
                    else progress
                )
                try:
                    outcome = func(cfg, active_progress)
                except PipelineAborted:
                    raise
                except Exception as e:
                    if error_callback is not None:
                        error_callback(str(e), name)
                        raise PipelineStepFailed(name, e) from e
                    ui.error(f"Step '{name}' failed: {e}")
                    ui.insult()
                    if not ui.confirm("Continue with remaining steps?", default=True):
                        raise
                else:
                    if result_callback is not None:
                        status = "skipped" if outcome is False else "ok"
                        result_callback(step_idx, status)
                progress.update(step_task, completed=1)

            check_abort()

        ui.done_message()
        ui.show_monkey()
    finally:
        for method_name, original in restore_ui:
            setattr(ui, method_name, original)
