#!/usr/bin/env bash
# Wendet den maskenbasierten Alpha-Schritt (fix_mask_alpha.py) auf alle Kopien an.
# Regel im Skript: nur wo die Quelle eine Magentamaske AM BILDRAND hat, wird
# angefasst. Logo und Raumobjekte fallen dadurch heraus.
set -u
BASE=/opt/data/local/comi-hd-repo
PY=/opt/hermes/.venv/bin/python
S="$BASE/scripts/fix_mask_alpha.py"
SRCZIP=/opt/data/dist/comi-original-assets.zip
TS=$(date +%Y%m%d-%H%M%S)
LOG=/tmp/mask_alpha_$TS.log
: > "$LOG"
RESTORE_FROM="${1:-}"     # optional: Sicherungsordner, aus dem vorher der Originalzustand kommt

OBJ_DIRS=(
  release/linux/hd/objects
)
LAY_DIRS=(
  release/linux/hd/objects_layers
)

if [ -n "$RESTORE_FROM" ]; then
  for d in "${OBJ_DIRS[@]}" "${LAY_DIRS[@]}"; do
    src="$RESTORE_FROM/${d//\//_}"
    if [ -d "$src" ]; then
      cp -a "$src/." "$BASE/$d/"
      echo "zurueckgespielt vor dem Lauf: $d <- $src" >> "$LOG"
    fi
  done
fi

for d in "${OBJ_DIRS[@]}"; do
  echo "=== objects $d" >> "$LOG"
  "$PY" "$S" --hd "$BASE/$d" --src-zip "$SRCZIP" --prefix objects --apply \
        --backup "/opt/data/tmp/comi-hd-mask-$TS/${d//\//_}" >> "$LOG" 2>&1
done
for d in "${LAY_DIRS[@]}"; do
  echo "=== layers $d" >> "$LOG"
  # Objektebenen: Maske 39 aussen, Alpha innen exakt aus der zugehoerigen Objekttextur
  od="${d/objects_layers/objects}"
  "$PY" "$S" --hd "$BASE/$d" --src-zip "$SRCZIP" --prefix objects_layers --layer \
        --object-hd "$BASE/$od" --apply \
        --backup "/opt/data/tmp/comi-hd-mask-$TS/${d//\//_}" >> "$LOG" 2>&1
  echo "rc=$?" >> "$LOG"
done
echo "DONE $TS" >> "$LOG"
