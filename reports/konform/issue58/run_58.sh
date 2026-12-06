#!/usr/bin/env bash
# Issue #58: Vorher/Nachher-Lauf ueber den Harness aus Issue #57.
# Aufruf: run_58.sh <tag> <x> <y> [frames]
# Logs werden nach reports/konform/issue58/<tag>/ kopiert.
set -u
LANE=/opt/data/worktrees/comi-c
TAG=${1:?tag fehlt}; VX=${2:-240}; VY=${3:-140}; FR=${4:-80}
HARNESS=$LANE/reports/konform/issue57/run_edge.sh
OUT=$LANE/reports/konform/issue58/$TAG
mkdir -p "$OUT"
# Dumps nach issue58, damit der Harness sie nicht mit alten Laeufen mischt.
bash "$HARNESS" "$TAG" "$VX" "$VY" "$FR" "$OUT/dumps" > "$OUT/harness.txt" 2>&1
RC=$?
cp -f "$LANE/reports/konform/issue57/raw/$TAG/run.log" "$OUT/run.log" 2>/dev/null || true
cp -f "$LANE/reports/konform/issue57/raw/$TAG/hd_state.log" "$OUT/hd_state.log" 2>/dev/null || true
cat "$OUT/harness.txt"
echo "harness rc=$RC"
bash "$LANE/reports/konform/issue58/measure.sh" "$OUT" "$OUT/run.log" | tee "$OUT/measure.txt"
