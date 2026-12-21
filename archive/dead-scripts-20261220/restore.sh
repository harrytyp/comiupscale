#!/usr/bin/env bash
# Restore the 28 dead scripts archived on 2026-12-20 back to harness/ and scripts/.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
mv "$HERE"/harness/*.sh "$REPO/harness/"
mv "$HERE"/scripts/*.py "$REPO/scripts/"
rmdir "$HERE/harness" "$HERE/scripts" 2>/dev/null || true
echo "restored"
