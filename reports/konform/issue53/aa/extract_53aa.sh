#!/usr/bin/env bash
# Issue #53aa: Belege aus den vorhandenen 53x-Dumps extrahieren. Keine neue Messung.
# Aufruf (aus dem Lane-Verzeichnis): bash reports/konform/issue53/aa/extract_53aa.sh
set -u
LANE=/opt/data/worktrees/comi-c
A=$LANE/reports/konform/issue53/x/dumps_slot04/hd_state.log
B=$LANE/reports/konform/issue53/x/dumps_slot99/hd_state.log
OUT=$LANE/reports/konform/issue53/aa

# 1) Skript 46 in Raum 9: vom Start bis zum stopObjectCode im fruehen Zweig.
awk '/F=126 INVOPEN runScript n=46 /{on=1} on{print} on && /F=126 INVOPEN OP slot=20 off=164 op=7b o6_stopObjectCode/{exit}' "$A" > "$OUT/script46_room9.txt"

# 2) Skript 46 in Raum 14: vom Start bis zum jumpToScript 47 (inkl. var312-Write).
awk '/F=278 INVOPEN runScript n=46 /{on=1} on{print} on && /F=278 INVOPEN runScript n=47 /{exit}' "$B" > "$OUT/script46_room14.txt"

# 3) Gelesene Variable VAR_EGO (126) in Skript 46.
grep -a 'INVOPEN READ var=126 val=1 room=9' "$A" > "$OUT/var126_room9.txt"
grep -a 'INVOPEN READ var=126 val=1 room=14' "$B" > "$OUT/var126_room14.txt"

# 4) Inventarstaende im Umfeld der I-Taste (F=120 vor, F=150 nach dem Druck F=126).
grep -a 'JEV INV:\|JEV INVTICK' "$A" > "$OUT/inventory_room9.txt"
grep -a 'JEV INV:\|JEV INVTICK' "$B" > "$OUT/inventory_room14.txt"

# 5) Der var312-Write im Raum-14-Lauf (zum direkten Vergleich).
grep -a 'WRITE var=312 old=1 new=3 script=46' "$B" > "$OUT/var312_write_room14.txt"
grep -a 'WRITE var=312 old=[0-9]* new=3' "$A" > "$OUT/var312_write_room9.txt" || true
