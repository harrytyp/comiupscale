#!/bin/bash
# Serialised cargo wrapper for the COMI HD Launcher.
# One Rust build at a time across all worktrees: the host has no swap and often
# only ~1.5 GB free, two parallel Rune builds OOM-killed Hermes and a lane.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")" && pwd)
LOCK=${COMI_BUILD_LOCK:-/opt/data/projects/comi-hd/autopilot/build.lock}

if [ -d /opt/data/home/.npm-global/bin ]; then
  export PATH=/opt/data/home/.npm-global/bin:$PATH
fi
# Shared target dir (no duplicate 1.3 GB targets in every worktree), no debuginfo.
export CARGO_TARGET_DIR=${CARGO_TARGET_DIR:-/opt/data/cache/rune-target-launcher}
export CARGO_BUILD_JOBS=${CARGO_BUILD_JOBS:-1}
export CARGO_PROFILE_DEV_DEBUG=${CARGO_PROFILE_DEV_DEBUG:-0}
export CARGO_PROFILE_TEST_DEBUG=${CARGO_PROFILE_TEST_DEBUG:-0}
export CARGO_INCREMENTAL=${CARGO_INCREMENTAL:-0}
# Find a SwiftShader Vulkan ICD without requiring the caller to export env vars.
# Keep an explicitly supplied VK_ICD_FILENAMES untouched.
if [ -z "${VK_ICD_FILENAMES:-}" ]; then
  shopt -s nullglob
  vk_candidates=(
    /usr/lib/chromium/vk_swiftshader_icd.json
    /opt/hermes/tools/chromium-*/chrome-linux64/vk_swiftshader_icd.json
    /opt/hermes/tools/chromium-*/chrome-linux/vk_swiftshader_icd.json
    /opt/data/.playwright/chromium-*/chrome-linux64/vk_swiftshader_icd.json
    /opt/data/.playwright/chromium-*/chrome-linux/vk_swiftshader_icd.json
    /opt/data/home/.cache/puppeteer/chrome/linux-*/chrome-linux64/vk_swiftshader_icd.json
    /opt/data/home/.cache/puppeteer/chrome/*/chrome-linux64/vk_swiftshader_icd.json
  )
  shopt -u nullglob
  found_icd=
  for candidate in "${vk_candidates[@]}"; do
    if [ -f "$candidate" ]; then
      found_icd=$candidate
      break
    fi
  done
  if [ -n "$found_icd" ]; then
    export VK_ICD_FILENAMES=$found_icd
    icd_dir=$(dirname "$found_icd")
    if [ -f "$icd_dir/libvk_swiftshader.so" ]; then
      case ":${LD_LIBRARY_PATH:-}:" in
        *":$icd_dir:"*) ;;
        *) export LD_LIBRARY_PATH="$icd_dir${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" ;;
      esac
    fi
  else
    export VK_ICD_FILENAMES=/usr/lib/chromium/vk_swiftshader_icd.json
  fi
fi

SUB=${1:?usage: cargo.sh <cargo-subcommand> [args...]}
shift

if command -v flock >/dev/null 2>&1; then
  mkdir -p "$(dirname "$LOCK")"
  exec flock -w 3600 "$LOCK" cargo "$SUB" --manifest-path "$ROOT/Cargo.toml" "$@"
fi
exec cargo "$SUB" --manifest-path "$ROOT/Cargo.toml" "$@"
