"""
Config — load/save config.yaml with schema validation.

Uses strictyaml if available, falls back to pyyaml. The config
is a living document: missing keys get filled with defaults.
"""

import copy
import os
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

# ── Default config (all keys, no surprises) ──────────
DEFAULT_CONFIG = {
    "game": {"path": "", "id": "game"},
    "mode": "express",
    "upscale": {
        "enabled": True,
        "engine": "realesrgan-ncnn-vulkan",
        "model": "realesrgan-x4plus-anime",
        "scale": 4,
        "gpu": "auto",
        "tile_size": 0,
        "backend": "local",
        "kaggle": {
            "dataset_slug": "",
            "kernel_slug": "",
            "accelerator": "NvidiaTeslaT4",
            "timeout_min": 60,
        },
    },
    "install": {"ziel": ""},
    "alpha": {"enabled": True, "filter": "lanczos", "edge": "filter",
              "keyfill": True, "key_distance": 20, "key_transparent": True},
    "assets": {
        "pre_upscaled_url": "",
        "pre_upscaled_checksum": "",
        "cutscene_videos_url": "",
        "cutscene_videos_checksum": "",
    },
    "music": {"enabled": True, "ost_dir": ""},
    "scummvm": {
        "source": "build",
        "fork_repo": "",
        "binary_url": "",
        "platform": "auto",
    },
}

VALID_FILTERS = {"lanczos", "bilinear", "nearest"}
VALID_EDGES = {"filter", "bleed"}
VALID_MODES = {"express", "full", "bring-your-own"}
VALID_BACKENDS = {"local", "kaggle"}
VALID_MODELS = {
    "realesrgan-x4plus",
    "realesrgan-x4plus-anime",
    "realesr-animevideov3",
    "realesrnet-x4plus",
}


def project_root():
    """Return the absolute path to the project root (two levels up from this file)."""
    return Path(__file__).resolve().parent.parent


def config_path():
    return project_root() / "config.yaml"


def load(path=None) -> dict:
    """Load config.yaml (or an explicit path), fill missing keys with defaults."""
    explicit = path is not None
    path = Path(path) if explicit else config_path()
    cfg = copy.deepcopy(DEFAULT_CONFIG)

    if explicit and not path.exists():
        raise FileNotFoundError(f"config not found: {path}")

    if path.exists() and yaml:
        try:
            with open(path) as f:
                user = yaml.safe_load(f) or {}
            _deep_merge(cfg, user)
        except Exception as e:
            print(f"[WARN] Could not parse config.yaml: {e}")

    return cfg


def save(cfg: dict):
    """Save config.yaml, preserving all keys."""
    if not yaml:
        print("[ERROR] PyYAML not installed — cannot save config.")
        return
    path = config_path()
    with open(path, "w") as f:
        yaml.dump(cfg, f, default_flow_style=False, sort_keys=False)
    print(f"  Config saved → {path}")


def validate(cfg: dict) -> list:
    """Return a list of validation warnings. Empty list = valid."""
    warnings = []

    if cfg["mode"] not in VALID_MODES:
        warnings.append(f"Unknown mode '{cfg['mode']}'. Choose from: {', '.join(VALID_MODES)}")

    backend = cfg["upscale"].get("backend", "local")
    if backend not in VALID_BACKENDS:
        warnings.append(f"Unknown upscale backend '{backend}'. Choose from: {', '.join(sorted(VALID_BACKENDS))}")

    if backend == "kaggle":
        kaggle = cfg["upscale"].get("kaggle", {})
        for key in ("dataset_slug", "kernel_slug"):
            value = kaggle.get(key, "")
            if not value or "/" not in value:
                warnings.append(f"Kaggle backend needs upscale.kaggle.{key} as owner/name")
        if not os.environ.get("KAGGLE_KEY"):
            warnings.append("Kaggle backend needs KAGGLE_KEY in the environment")

    if cfg["alpha"]["filter"] not in VALID_FILTERS:
        warnings.append(f"Unknown alpha filter '{cfg['alpha']['filter']}'. Choose from: {', '.join(VALID_FILTERS)}")

    if cfg["alpha"].get("edge", "filter") not in VALID_EDGES:
        warnings.append(f"Unknown alpha edge '{cfg['alpha']['edge']}'. Choose from: {', '.join(VALID_EDGES)}")

    if cfg["upscale"]["enabled"] and cfg["mode"] == "full":
        if cfg["upscale"]["model"] not in VALID_MODELS:
            warnings.append(f"Unknown upscale model '{cfg['upscale']['model']}' — make sure it exists in the models directory")

    if cfg["mode"] == "full" and not cfg["game"]["path"]:
        warnings.append("Full mode requires a game path")

    if cfg["mode"] == "express":
        if not cfg["assets"]["pre_upscaled_url"] and not cfg["assets"]["cutscene_videos_url"]:
            warnings.append("Express mode needs asset download URLs — configure them or switch mode")

    return warnings


# ── Helpers ──────────────────────────────────────────
def _deep_merge(base, overlay):
    """Recursively merge overlay into base (in-place)."""
    for k, v in overlay.items():
        if k in base and isinstance(base[k], dict) and isinstance(v, dict):
            _deep_merge(base[k], v)
        else:
            base[k] = v


def fmt(cfg: dict) -> str:
    """Pretty-print the config as a string."""
    lines = [
        f"  Mode:          {cfg['mode']}",
        f"  Game path:     {cfg['game']['path'] or '(not set)'}",
    ]
    if cfg["upscale"]["enabled"] and cfg["mode"] != "express":
        lines += [
            f"  Upscale model: {cfg['upscale']['model']}",
            f"  GPU:           {cfg['upscale']['gpu']}",
            f"  Backend:       {cfg['upscale'].get('backend', 'local')}",
        ]
    lines += [f"  Alpha filter:  {cfg['alpha']['filter']}"]
    lines += [f"  Alpha edge:    {cfg['alpha'].get('edge', 'filter')}"]
    if cfg["alpha"].get("edge", "filter") == "bleed":
        lines += [f"  Alpha keyfill: {cfg['alpha'].get('keyfill', True)}"]
        lines += [f"  Key distance:  {cfg['alpha'].get('key_distance', 20)}"]
        lines += [f"  Key transparent: {cfg['alpha'].get('key_transparent', True)}"]
    if cfg["mode"] == "express":
        lines += [f"  Asset source:  {cfg['assets']['pre_upscaled_url'] or '(not set)'}"]
    if (cfg.get("music") or {}).get("enabled", True):
        lines += [f"  Music OST:     {(cfg.get('music') or {}).get('ost_dir') or '(not set)'}"]
    return "\n".join(lines)
