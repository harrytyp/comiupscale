#!/usr/bin/env bash
# Issue #47y: erzeugt room26_befund.txt aus run_room26/hd_state.log.
# Voraussetzung: run_room26.sh wurde ausgefuehrt.
# Aufruf aus reports/konform/issue47/y/:
#   bash zaehle_room26.sh
set -u
cd "$(dirname "$0")" || exit 1
LOG=run_room26/hd_state.log
{
echo "Issue #47y – Raum-26-Messung zu comi.s16 (Melder-Savegame)"
echo "Erzeugt aus $LOG (HD_TRACE_DRAW=1, HD_TRACE_ACTORS=1, HD_LOAD_SLOT=16)."
echo
echo "Raumwechsel:"
grep -a "ROOM CHANGE" "$LOG"
echo
echo "Gezeichnete HD-Kostueme (Anzahl Zeilen / Akteur-Kostuem):"
grep -a "DRAW kostuem" "$LOG" | sed -E 's/.*actor=([0-9]+) costume=([0-9]+).*/actor=\1 costume=\2/' | sort | uniq -c
echo
echo "Gezeichnete HD-Raumobjekte:"
grep -a "DRAW raumobj" "$LOG" | sed -E 's/.*obj=([0-9]+) .*/obj=\1/' | sort | uniq -c
echo
echo "Objekte 669/678 (beide an derselben Stelle, gleiche Groesse):"
grep -a "ROOM OBJ: oi=1[23] obj=669\|ROOM OBJ: oi=13 obj=678" "$LOG" | sort -u
echo
echo "Raum-26-Hintergrund-Asset:"
python3 - <<'PY'
from PIL import Image
import numpy as np
a=np.asarray(Image.open('../../../../hd/backgrounds/0026_bchclub.png').convert('RGB'))
b=np.asarray(Image.open('../../../../hd/backgrounds/bg_0026.png').convert('RGB'))
print('0026_bchclub.png', a.shape[1], 'x', a.shape[0], '  bg_0026.png identisch:', bool(np.array_equal(a,b)))
PY
echo
echo "HD-vs-8-Bit-Regionen (h00000 vs r00000, Summe |RGB|):"
echo "Befehl: python3 reports/konform/issue47/y/raum26_regiondiff.py"
python3 raum26_regiondiff.py
} > room26_befund.txt
echo "geschrieben: room26_befund.txt"
