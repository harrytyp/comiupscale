#!/usr/bin/env bash
# Restore the docs archived on 2026-12-20 back to docs/.
# WARNING: restoring REPO_STRUCTURE.md or DOCS_INDEX.md overwrites the rewritten 2026-12-20 versions.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
for f in "$HERE"/*.md; do
  b="$(basename "$f")"
  if [ -e "$REPO/docs/$b" ]; then
    mv "$REPO/docs/$b" "$HERE/$b.new-version"
  fi
  mv "$f" "$REPO/docs/$b"
done
echo "restored"
