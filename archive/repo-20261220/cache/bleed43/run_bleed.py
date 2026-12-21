#!/usr/bin/env python3
"""Bleed43 proof: run pipeline.step_alpha_bleed (edge=bleed) on exactly one
object file. Only path redirection is monkeypatched (_p for assets/* ->
cache/scratch/bleed43/assets/*); the pipeline code, backend and worker are
the real ones. Reference hd/objects stays the real read-only directory.
"""
import copy
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRATCH = ROOT / "cache" / "scratch" / "bleed43"
NAME = "0015_town-pitcher-object_0000.png"
SRC1X = Path("/opt/data/local/comi-hd-repo/.variants/extract/COMI/IMAGES/objects") / NAME
MODEL = "/opt/data/local/comi-hd-repo/models/RealESRGAN_x4plus_anime_6B.pth"

os.environ["COMI_MODEL_PATH"] = MODEL
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

# pyfiglet is only used for the splash logo at ui import time and is missing
# in the upscale venv; stub it so the real pipeline code can run there.
import types
_stub = types.ModuleType("pyfiglet")
_stub.figlet_format = lambda text, font="big": text
sys.modules.setdefault("pyfiglet", _stub)

# small 1x source subset: exactly one group (objects), exactly one file
src_dir = SCRATCH / "assets" / "extracted" / "COMI" / "IMAGES" / "objects"
src_dir.mkdir(parents=True, exist_ok=True)
shutil.copy2(SRC1X, src_dir / NAME)
print("1x source:", SRC1X, "->", src_dir / NAME)
print("model:", MODEL, "exists:", os.path.isfile(MODEL))

from setup_wizard import config, pipeline, upscale_backend

orig_p = pipeline._p

def patched_p(*parts):
    if parts and parts[0] == "assets":
        return str(SCRATCH.joinpath(*parts))
    return orig_p(*parts)

pipeline._p = patched_p

calls = []
orig_upscale_dir = upscale_backend.upscale_dir

def recording_upscale_dir(*args, **kwargs):
    stats = orig_upscale_dir(*args, **kwargs)
    calls.append({"args0": str(args[0]) if args else kwargs.get("src_dir"),
                  "args1": str(args[1]) if len(args) > 1 else kwargs.get("dst_dir"),
                  "stats": stats})
    return stats

upscale_backend.upscale_dir = recording_upscale_dir

class Progress:
    def add_task(self, description=None, total=None, **kw):
        print("TASK:", description, "total=", total)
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

try:
    result = pipeline.step_alpha_bleed(cfg, Progress())
except NameError as exc:
    print("NAMEERROR:", exc)
    (SCRATCH / "bleed_result.json").write_text(json.dumps(
        {"result": "NameError", "error": str(exc), "calls": calls}, indent=2))
    raise SystemExit(2)

out = SCRATCH / "assets" / "upscaled" / "objects_bleed" / NAME
payload = {"result_return": result, "calls": calls,
           "output_exists": out.is_file(), "output": str(out)}
(SCRATCH / "bleed_result.json").write_text(json.dumps(payload, indent=2))
print(json.dumps(payload, indent=2))
print("BLEED_OK" if (result and out.is_file()) else "BLEED_UNEXPECTED")
