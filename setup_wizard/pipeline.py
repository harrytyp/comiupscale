"""
Pipeline — master orchestrator for the COMI Upscaled workflow.

Each step is a function that takes (cfg, progress_bar) and returns
True on success, False on skip, raises on failure.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

from setup_wizard import ui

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


def step_videos(cfg, progress):
    """Handle cutscene videos."""
    task = progress.add_task("  Setting up videos...", total=1)
    video_dir = _p("ScummVM", "monkey3", "hd", "videos")
    existing = len([f for f in os.listdir(video_dir) if f.endswith(".mp4")]) if os.path.isdir(video_dir) else 0
    if existing >= 15:
        ui.success(f"Videos: {existing} already present")
    else:
        ui.info(f"Videos: {existing}/15 — download or extract needed")
    progress.update(task, completed=1)
    return True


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
    hd = _p("ScummVM", "monkey3", "hd")
    if not os.path.exists(script):
        ui.warn("pack_manifest.py not found, skipping pack check")
        progress.advance(task)
        return
    if not os.path.isdir(hd):
        ui.warn("HD directory not found at %s" % hd)
        progress.advance(task)
        return
    man = os.path.join(hd, "hd.json")
    args = [_py(), script, "--pack", hd, "--check"] if os.path.exists(man) else \
           [_py(), script, "--pack", hd, "--name", "downloaded-pack"]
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
    ("📦  Pre-upscaled Download",  step_assets_download),
    ("🔧  Extraction",             step_extract),
    ("🎨  Upscaling",              step_upscale),
    ("🎬  Videos",                 step_videos),
    ("✨  Alpha Fixup",            step_alpha),
    ("🩸  Alpha Bleed",            step_alpha_bleed),
    ("📋  Deploy",                 step_deploy),
    ("📝  Manifest",               step_manifest),
    ("🩹  Edge Check",            step_edge_check),
    ("📦  Pack Check",            step_packcheck),
    ("📊  Summary",                step_summary),
]


def run(cfg):
    """Run the full pipeline. Each step is optional and gracefully skipped."""
    ui.title_screen()
    ui.panel(
        "Ship's Log",
        f"Mode: {cfg['mode']}\\n{__import__('setup_wizard.config').fmt(cfg)}",
        border_style=ui.WOOD,
    )

    if not cfg["game"]["path"] and cfg["mode"] != "express":
        cfg["game"]["path"] = ui.ask("Path to Monkey Island 3 game folder")

    with ui.progress_bar("Pipeline", total=len(PIPELINE_STEPS)) as progress:
        for step_idx, (name, func) in enumerate(PIPELINE_STEPS):
            step_task = progress.add_task(f"  {name}", total=1)
            try:
                func(cfg, progress)
            except Exception as e:
                ui.error(f"Step '{name}' failed: {e}")
                ui.insult()
                if not ui.confirm("Continue with remaining steps?", default=True):
                    raise
            progress.update(step_task, completed=1)

    ui.done_message()
    ui.show_monkey()
