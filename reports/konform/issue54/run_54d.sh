#!/usr/bin/env bash
# Issue #54d: Verschwinden Raumobjekte beim Oeffnen des Inventars noch?
# Basis origin/main = b58a3a63 (Heilfix #53). Ein ScummVM-Prozess.
# 1) Slot 99 laden (Raum 14), Inventar schliessen, Dump vorher, Taste i,
#    warten bis inv=1, Dump nachher. 2) Inventar schliessen, per FIFO `room 22`,
#    Dump vorher, Taste i, warten bis inv=1, Dump nachher.
# Nur Messung, kein Codefix. Aufruf: bash run_54d.sh
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue54/run_54d
DUMPS=$RUN/dumps
GLOBAL=/opt/data/projects/comi-hd/work/dumps/hd_seq
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$DUMPS"
# Eigene Bilder nicht loeschen, sondern archivieren.
if ls "$DUMPS"/*.ppm >/dev/null 2>&1 || [ -f "$DUMPS/cam.txt" ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"
  mv "$DUMPS"/*.ppm "$DUMPS"/cam.txt "$DUMPS"/frames.txt "$ARCH"/ 2>/dev/null || true
fi
# Globale Bildfolge wegraeumen (verschieben, nicht loeschen), damit nur dieser Lauf zaehlt.
if ls "$GLOBAL"/*.ppm >/dev/null 2>&1 || [ -f "$GLOBAL/cam.txt" ]; then
  GARCH=$RUN/global_archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$GARCH"
  mv "$GLOBAL"/*.ppm "$GLOBAL"/cam.txt "$GLOBAL"/frames.txt "$GARCH"/ 2>/dev/null || true
fi
# Saubere Vorlage (HD_DUMP_CLEAN) landet in einem festen Pfad und wird je Raum
# einmal neu geschrieben; nach jedem Raum hierher kopieren.
CLEAN=/opt/data/projects/comi-hd/work/dumps/hd_clean_full.ppm
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVKEY=1 HD_TRACE_INVBOARD=1 \
  HD_TRACE_INVOPEN=1 HD_CAPTURE_INV=1 HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=0 \
  HD_TRACE_OBJ=1 HD_TRACE_DRAW=1 HD_DUMP_CLEAN=1 \
  HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 HD_DUMP_DIR="$DUMPS" \
  HD_DUMP_CLEAN=1 HD_DUMP_BG=1 HD_EXIT_AFTER=1000000 \
  timeout -k 5 300 "$BIN" --config="$INI" --path=/opt/data/local/comi-hd-repo/game comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 6
exec 9<>"$FIFO" || exit 1
sleep 6

send(){ printf '%s\n\n' "$1" >&9; }
lastentry(){ grep -a 'INVKEY exec entry' hd_state.log 2>/dev/null | tail -1; }
field(){ echo "$1" | sed -n "s/.*$2=\([0-9-]*\).*/\1/p"; }
lastinv(){ grep -a 'FRAMESTATE' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*inv=\([0-9]*\).*/\1/p'; }
lastidx(){ D=$(ls "$DUMPS"/h*.ppm 2>/dev/null | sort | tail -1); [ -n "$D" ] && basename "$D" .ppm | sed 's/^h//' || echo ""; }
lastroom(){ grep -a 'ROOM CHANGE: entering room' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*entering room \([0-9]*\).*/\1/p'; }
curroom(){ grep -a 'step2info:' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*curRoom=\([0-9]*\).*/\1/p'; }
mark(){ printf '%-20s idx=%s inv=%s room=%s cur=%s\n' "$1" "$(lastidx)" "$(lastinv)" "$(lastroom)" "$(curroom)" | tee -a summary.txt; }
waitinv(){ # waitinv <ziel> <maxsek>
  local z=$1 t=$((SECONDS+$2))
  while [ $SECONDS -lt $t ]; do [ "$(lastinv)" = "$z" ] && return 0; sleep 1; done
  return 1
}

# 1) Laden abwarten.
deadline=$((SECONDS+80)); LOADED=0
while [ $SECONDS -lt $deadline ]; do
  sleep 2; LL=$(lastentry); RM=$(field "$LL" room)
  if [ -n "$RM" ] && [ "$RM" != "87" ] && echo "$LL" | grep -q 'userPut=[1-9]'; then LOADED=1; break; fi
done
[ "$LOADED" = 1 ] || { echo "RESULT n/a load"; mark load_na; exit 3; }
mark loaded

# Slot 99 kommt ggf. mit offenem Inventar. Erst 6 s setzen lassen, dann schliessen.
if [ "$(lastinv)" = "1" ]; then
  sleep 6
  for ATT in 1 2 3 4 5; do
    send "key i"
    waitinv 0 8 && break
  done
  mark baseline_closed
fi

# 2) Raum 14: Ladezustand selbst. Dump vorher, Inventar oeffnen, Dump nachher.
mark room14_before
send "dump"; sleep 2
PRE14=$(lastidx); PRE14_INV=$(lastinv)
cp -f "$CLEAN" "$RUN/hd_clean_room14.ppm" 2>/dev/null || true

send "key i"
waitinv 1 15 || true
sleep 5
send "dump"; sleep 2
POST14=$(lastidx); POST14_INV=$(lastinv)
mark room14_after
printf 'room=14 pre_idx=%s post_idx=%s pre_inv=%s post_inv=%s\n' \
  "$PRE14" "$POST14" "$PRE14_INV" "$POST14_INV" >> summary.txt

# Inventar wieder schliessen, bevor der Raum gewechselt wird.
for ATT in 1 2 3 4 5; do
  [ "$(lastinv)" = "0" ] && break
  send "key i"
  waitinv 0 8 || true
done
mark room14_closed

# 3) Raumwechsel per FIFO in Raum 22, dann ~15 Frames setzen lassen.
send "room 22"
deadline=$((SECONDS+30)); SWITCHED=0
while [ $SECONDS -lt $deadline ]; do
  sleep 1
  if [ "$(lastroom)" = "22" ] && [ "$(curroom)" = "22" ]; then SWITCHED=1; break; fi
done
[ "$SWITCHED" = 1 ] || { echo "RESULT n/a room22"; mark room22_na; exit 4; }
sleep 5
cp -f "$CLEAN" "$RUN/hd_clean_room22.ppm" 2>/dev/null || true
mark room22_ready

# 4) Raum 22: Dump vorher, Inventar per Taste i oeffnen, Dump nachher.
send "dump"; sleep 2
PRE22=$(lastidx); PRE22_INV=$(lastinv)

send "key i"
waitinv 1 15 || true
sleep 5
send "dump"; sleep 2
POST22=$(lastidx); POST22_INV=$(lastinv)
mark room22_after

printf 'room=22 pre_idx=%s post_idx=%s pre_inv=%s post_inv=%s\n' \
  "$PRE22" "$POST22" "$PRE22_INV" "$POST22_INV" >> summary.txt
echo "RESULT room14 pre=$PRE14 post=$POST14 pre_inv=$PRE14_INV post_inv=$POST14_INV"
echo "RESULT room22 pre=$PRE22 post=$POST22 pre_inv=$PRE22_INV post_inv=$POST22_INV"
