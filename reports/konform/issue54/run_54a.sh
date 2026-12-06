#!/usr/bin/env bash
# Issue #54a: Raum 26 (Oel obj=669) und Raum 22 (Fass obj=587), eigener Lauf.
# Slot 16 laedt direkt in Raum 26. Inventar per FIFO `key i`.
# Dumps: run26/dumps. Nur Messung, kein Codefix.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue54
RD=$RUN/run26
DUMPS=$RD/dumps
SAVES=$RUN/saves
GLOBAL=/opt/data/projects/comi-hd/work/dumps/hd_seq
CLEAN=/opt/data/projects/comi-hd/work/dumps/hd_clean_full.ppm
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RD/jev_cmd.fifo
mkdir -p "$DUMPS" "$SAVES"
cp -f "$LANE/reports/konform/issue47i/saves/comi.s16" "$SAVES/comi.s16"

# Eigene Bilder/globale Bildfolge archivieren statt loeschen.
for d in "$DUMPS"; do
  if ls "$d"/*.ppm >/dev/null 2>&1 || [ -f "$d/cam.txt" ]; then
    ARCH=$RD/archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"
    mv "$d"/*.ppm "$d"/cam.txt "$d"/frames.txt "$ARCH"/ 2>/dev/null || true
  fi
done
if ls "$GLOBAL"/*.ppm >/dev/null 2>&1 || [ -f "$GLOBAL/cam.txt" ]; then
  GARCH=$RUN/global_archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$GARCH"
  mv "$GLOBAL"/*.ppm "$GLOBAL"/cam.txt "$GLOBAL"/frames.txt "$GARCH"/ 2>/dev/null || true
fi

cd "$RD" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
if ! DISPLAY=:99 xdpyinfo >/dev/null 2>&1; then echo "FEHLER: Xvfb :99 antwortet nicht"; exit 1; fi

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVKEY=1 HD_TRACE_INVBOARD=1 \
  HD_TRACE_INVOPEN=1 HD_CAPTURE_INV=1 HD_LOAD_SLOT=16 HD_CAPTURE_ROOM=0 \
  HD_TRACE_OBJ=1 HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 HD_DUMP_CLEAN=1 \
  HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 HD_DUMP_DIR="$DUMPS" \
  HD_DUMP_BG=1 HD_EXIT_AFTER=1000000 \
  timeout -k 5 240 "$BIN" --config="$INI" --savepath="$SAVES" \
  --path=/opt/data/local/comi-hd-repo/game comi > run.log 2>&1 &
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
waitinv(){ local z=$1 t=$((SECONDS+$2)); while [ $SECONDS -lt $t ]; do [ "$(lastinv)" = "$z" ] && return 0; sleep 1; done; return 1; }
waitroom(){ local z=$1 t=$((SECONDS+$2)); while [ $SECONDS -lt $t ]; do [ "$(lastroom)" = "$z" ] && [ "$(curroom)" = "$z" ] && return 0; sleep 1; done; return 1; }

# Laden abwarten (Slot 16 -> Raum 26).
deadline=$((SECONDS+90)); LOADED=0
while [ $SECONDS -lt $deadline ]; do
  sleep 2; LL=$(lastentry); RM=$(field "$LL" room)
  if [ -n "$RM" ] && [ "$RM" != "87" ] && echo "$LL" | grep -q 'userPut=[1-9]'; then LOADED=1; break; fi
done
[ "$LOADED" = 1 ] || { echo "RESULT n/a load"; mark load_na; exit 3; }
mark loaded

# Inventar ggf. schliessen.
if [ "$(lastinv)" = "1" ]; then
  sleep 4
  for ATT in 1 2 3 4 5; do send "key i"; waitinv 0 8 && break; done
  mark baseline_closed
fi

waitroom 26 30 || true
sleep 4
cp -f "$CLEAN" "$RD/hd_clean_room26.ppm" 2>/dev/null || true
send "dump"; sleep 2
PRE26=$(lastidx); PRE26_INV=$(lastinv); mark room26_closed

send "key i"; waitinv 1 15 || true; sleep 4
send "dump"; sleep 2
OPEN26=$(lastidx); OPEN26_INV=$(lastinv); mark room26_open

# Inventar schliessen, dann Raum 22.
send "key i"; waitinv 0 12 || { send "inv close"; waitinv 0 12 || true; }
sleep 3
send "room 22"
waitroom 22 30 || { echo "RESULT n/a room22"; mark room22_na; exit 4; }
sleep 4
cp -f "$CLEAN" "$RD/hd_clean_room22.ppm" 2>/dev/null || true
send "dump"; sleep 2
PRE22=$(lastidx); PRE22_INV=$(lastinv); mark room22_closed

send "key i"; waitinv 1 15 || true; sleep 4
send "dump"; sleep 2
OPEN22=$(lastidx); OPEN22_INV=$(lastinv); mark room22_open

printf 'room26 pre_idx=%s open_idx=%s pre_inv=%s open_inv=%s\n' \
  "$PRE26" "$OPEN26" "$PRE26_INV" "$OPEN26_INV" >> summary.txt
printf 'room22 pre_idx=%s open_idx=%s pre_inv=%s open_inv=%s\n' \
  "$PRE22" "$OPEN22" "$PRE22_INV" "$OPEN22_INV" >> summary.txt
echo "RESULT room26 pre=$PRE26 open=$OPEN26 inv=$PRE26_INV/$OPEN26_INV"
echo "RESULT room22 pre=$PRE22 open=$OPEN22 inv=$PRE22_INV/$OPEN22_INV"
