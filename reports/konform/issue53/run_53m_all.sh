#!/usr/bin/env bash
# Issue #53m: faehrt run_53m.sh fuer die im Auftrag genannten Slots und prueft
# nach jedem Slot, dass kein ScummVM-Prozess stehen bleibt.
set -u
LANE=/opt/data/worktrees/comi-b
SLOTS=${SLOTS:-"0 4 9 14 19 24 40 60 99"}
for SLOT in $SLOTS; do
  echo "=== SLOT $SLOT ==="
  bash "$LANE/reports/konform/issue53/run_53m.sh" "$SLOT"
  RC=$?
  echo "=== SLOT $SLOT rc=$RC pgrep: ==="
  pgrep -a scummvm || echo "kein scummvm"
  # Nur ein ScummVM-Prozess: Reste nach dem Lauf beenden, damit der naechste
  # Slot nicht auf einem alten Prozess misst.
  if pgrep -x scummvm >/dev/null 2>&1; then
    pkill -x scummvm 2>/dev/null || true
    sleep 2
    pgrep -a scummvm || echo "kein scummvm nach pkill"
  fi
done
