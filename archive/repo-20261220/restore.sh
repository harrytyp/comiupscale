#!/usr/bin/env bash
# Restore everything archived by the 2026-12-20 root cleanup back to the repo root.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
mv "$HERE/SDL2.dll" "$HERE/briefing-VORLAGE.md" "$HERE/scummvm-test.ini" \
   "$HERE/.reported" "$HERE/.reported.lock" "$HERE/opencode.json" \
   "$HERE/cat" "$HERE/capture_x11.py" "$HERE/capture_xlib2.py" "$REPO/"
mkdir -p "$REPO/cache/scratch"
mv "$HERE/cache/bleed43" "$HERE/cache/bleed43raum" "$REPO/cache/scratch/"
mv "$HERE/candidates/hd_candidate49r" "$HERE/candidates/hd_candidate63" "$REPO/"
rmdir "$HERE/cache" "$HERE/candidates" 2>/dev/null || true
echo "restored"
