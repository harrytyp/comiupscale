#!/usr/bin/env python3
"""Bleed43 Raum-Paket (Raum 9): pipeline.step_alpha_bleed (edge=bleed) ueber
alle 0009_*-Objekte + objects_layers (gleiche Namen) plus Kostuem-Probe.

Echter Pipeline-Code/Backend/Worker; nur _p("assets", ...) wird auf Scratch
umgeleitet (wie run_bleed.py). hd/ bleibt echte, nur gelesene Referenz.
Modus raum:  Objekte/Layer Raum 9, costumes bewusst ohne Quelle (Szene s.
Log) -- Raum-9-Kostuem-1x (LFLF_0009_*) fehlt in extract-fix (0 Dateien).
Modus probe: nur 3 Kostuem-Dateien aus extract-fix (existieren auch in
hd/costumes), um den Kostuem-Zweig des Schritts zu testen.

Aufruf: .venv-upscale/bin/python run_bleed43raum.py raum|probe
"""
import copy
import json
import os
import shutil
import sys
import time
import types
from pathlib import Path

MODE = sys.argv[1] if len(sys.argv) > 1 else "raum"
assert MODE in ("raum", "probe")
ROOT = Path(__file__).resolve().parents[3]
SCRATCH = ROOT / "cache" / "scratch" / "bleed43raum" / MODE
VARIANTS = Path("/opt/data/local/comi-hd-repo/.variants/extract/COMI/IMAGES")
COSTUME_1X = Path("/opt/data/projects/comi-hd/work/extract-fix/costumes")
MODEL = "/opt/data/local/comi-hd-repo/models/RealESRGAN_x4plus_anime_6B.pth"
ROOM9_COSTUMES = ("LFLF_0009_AKOS_0025", "LFLF_0009_AKOS_0026", "LFLF_0009_AKOS_0028")
PROBE_COSTUMES = [
    "LFLF_0001_AKOS_0001_aframe_0.png",
    "LFLF_0001_AKOS_0001_aframe_1.png",
    "LFLF_0001_AKOS_0001_aframe_2.png",
]

os.environ["COMI_MODEL_PATH"] = MODEL
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
_stub = types.ModuleType("pyfiglet")
_stub.figlet_format = lambda text, font="big": text
sys.modules.setdefault("pyfiglet", _stub)


def link(src: Path, dst_dir: Path):
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / src.name
    if not dst.exists():
        try:
            dst.symlink_to(src)
        except OSError:
            shutil.copy2(src, dst)
    print("source:", src, "->", dst, flush=True)


selected = {"objects": [], "objects_layers": [], "costumes": []}
if MODE == "raum":
    for group in ("objects", "objects_layers"):
        names = sorted(n for n in os.listdir(VARIANTS / group)
                       if n.startswith("0009_") and n.endswith(".png"))
        hd_names = sorted(n for n in os.listdir(ROOT / "hd" / group)
                          if n.startswith("0009_") and n.endswith(".png"))
        assert names == hd_names, (group, names, hd_names)
        for n in names:
            link(VARIANTS / group / n,
                 SCRATCH / "assets" / "extracted" / "COMI" / "IMAGES" / group)
        selected[group] = names
    # Raum-9-Kostueme pruefen (Beleg, nicht raten)
    found = []
    if COSTUME_1X.is_dir():
        found = [n for n in os.listdir(COSTUME_1X)
                 if any(n.startswith(p) for p in ROOM9_COSTUMES)]
    print("ROOM9_COSTUME_1X_IN_EXTRACT_FIX:", len(found), found[:5], flush=True)
    selected["costumes_note"] = (
        "LFLF_0009_AKOS_0025/0026/0028 in extract-fix/costumes: %d Dateien" % len(found))
else:
    for n in PROBE_COSTUMES:
        src = COSTUME_1X / n
        hd = ROOT / "hd" / "costumes" / n
        assert src.is_file() and hd.is_file(), (src, hd)
        link(src, SCRATCH / "assets" / "extracted" / "COMI" / "costumes")
    selected["costumes"] = PROBE_COSTUMES

print("selected:", json.dumps(selected), flush=True)
print("model:", MODEL, "exists:", os.path.isfile(MODEL), flush=True)

from setup_wizard import config, pipeline, upscale_backend  # noqa: E402

orig_p = pipeline._p


def patched_p(*parts):
    if parts and parts[0] == "assets":
        return str(SCRATCH.joinpath(*parts))
    return orig_p(*parts)


pipeline._p = patched_p

calls = []
orig_upscale_dir = upscale_backend.upscale_dir


def recording_upscale_dir(*args, **kwargs):
    t0 = time.time()
    stats = orig_upscale_dir(*args, **kwargs)
    calls.append({"src": str(args[0]) if args else kwargs.get("src_dir"),
                  "dst": str(args[1]) if len(args) > 1 else kwargs.get("dst_dir"),
                  "stats": stats, "wall_seconds": round(time.time() - t0, 2)})
    print("CALL:", json.dumps(calls[-1]), flush=True)
    return stats


upscale_backend.upscale_dir = recording_upscale_dir


class Progress:
    def add_task(self, description=None, total=None, **kw):
        print("TASK:", description, "total=", total, flush=True)
        return object()

    def update(self, task, **kw):
        pass


cfg = copy.deepcopy(config.DEFAULT_CONFIG)
cfg["mode"] = "full"
cfg["alpha"]["enabled"] = True
cfg["alpha"]["edge"] = "bleed"
cfg["alpha"]["keyfill"] = True
cfg["alpha"]["key_distance"] = 20
cfg["alpha"]["key_transparent"] = True
assert cfg["upscale"].get("backend", "local") == "local"

t0 = time.time()
try:
    result = pipeline.step_alpha_bleed(cfg, Progress())
except NameError as exc:
    print("NAMEERROR:", exc, flush=True)
    (SCRATCH / ("result_%s.json" % MODE)).write_text(json.dumps(
        {"result": "NameError", "error": str(exc), "selected": selected,
         "calls": calls}, indent=2))
    raise SystemExit(2)
wall = round(time.time() - t0, 2)

outputs = {}
for out_name in ("objects_bleed", "objects_layers_bleed", "costumes_bleed"):
    d = SCRATCH / "assets" / "upscaled" / out_name
    outputs[out_name] = sorted(os.listdir(d)) if d.is_dir() else []

payload = {"mode": MODE, "return": result, "wall_seconds": wall,
           "selected": selected, "calls": calls, "outputs": outputs,
           "model": MODEL, "cfg_edge": cfg["alpha"]["edge"]}
SCRATCH.mkdir(parents=True, exist_ok=True)
(SCRATCH / ("result_%s.json" % MODE)).write_text(json.dumps(payload, indent=2))
print(json.dumps(payload, indent=2), flush=True)
print("DONE_" + MODE.upper())
