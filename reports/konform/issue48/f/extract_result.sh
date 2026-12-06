#!/usr/bin/env bash
# Fasst einen Lauf aus run_room87_at.sh zu einem pruefbaren Kurzbericht zusammen.
# Aufruf: extract_result.sh <tag> <vx> <vy> <frames>
set -u
LANE=/opt/data/worktrees/comi-c
TAG=$1; VX=$2; VY=$3; FR=${4:-80}
RUN=$LANE/reports/konform/issue48/f/$TAG
OUT=$LANE/reports/konform/issue48/f/results/messung_$TAG.txt
{
  echo "Lauf: $TAG   HD_MOUSE_AT=$VX,$VY   HD_EXIT_AFTER=$FR"
  echo "Befehl: bash reports/konform/issue48/f/run_room87_at.sh $TAG $VX $VY $FR"
  echo "mpos: $(grep -a FRAMESTATE "$RUN/hd_state.log" | tail -1 | sed 's/.*\(mx=[0-9-]* my=[0-9-]*\).*/\1/')"
  echo "CURSOR_SET img=105: $(grep -ac 'CURSOR_SET img=105' "$RUN/hd_state.log")"
  echo "CURSOR_SET img=257: $(grep -ac 'CURSOR_SET img=257' "$RUN/hd_state.log")"
  echo "letzte CURSOR_TRACE: $(grep -a CURSOR_TRACE "$RUN/hd_state.log" | tail -1)"
  echo "CURSORBLIT Groessen (Anzahl Groesse):"
  grep -a CURSORBLIT "$RUN/run.log" | sed 's/.* w=/w=/' | awk '{print $1,$2}' | sort | uniq -c
} | tee "$OUT"
