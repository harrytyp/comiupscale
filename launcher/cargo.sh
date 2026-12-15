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
export VK_ICD_FILENAMES=${VK_ICD_FILENAMES:-/usr/lib/chromium/vk_swiftshader_icd.json}

SUB=${1:?usage: cargo.sh <cargo-subcommand> [args...]}
shift

if command -v flock >/dev/null 2>&1; then
  mkdir -p "$(dirname "$LOCK")"
  exec flock -w 3600 "$LOCK" cargo "$SUB" --manifest-path "$ROOT/Cargo.toml" "$@"
fi
exec cargo "$SUB" --manifest-path "$ROOT/Cargo.toml" "$@"
