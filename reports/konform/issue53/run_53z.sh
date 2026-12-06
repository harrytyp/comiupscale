#!/usr/bin/env bash
# Issue #53z (Nachtrag 11:55): Inventarbrett in Raum 14/15 ueber Vordergrundobjekten.
# Vorlage: reports/konform/issue54/run_54f.sh. Ein ScummVM-Prozess, Slot 99.
# Je Raum: Inventar geschlossen dumpen, per Taste i oeffnen, dumpen, wieder
# schliessen, dumpen. HD und 8-Bit liegen im selben Dump-Paar (h/r).
# HD_TRACE_DRAW=1 schreibt 8BITDRAW/QORDER/BLAST_DUMP in hd_state.log.
# Nur Messung; Aufruf: bash run_53z.sh
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue53/run_53z
DUMPS=$RUN/dumps
GLOBAL=/opt/data/projects/comi-hd/work/dumps/hd_seq
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$DUMPS"
if ls "$DUMPS"/*.ppm >/dev/null 2>&1 || [ -f "$DUMPS/cam.txt" ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"
  mv "$DUMPS"/*.ppm "$DUMPS"/cam.txt "$DUMPS"/frames.txt "$ARCH"/ 2>/dev/null || true
fi
if ls "$GLOBAL"/*.ppm >/dev/null 2>&1 || [ -f "$GLOBAL/cam.txt" ]; then
  GARCH=$RUN/global_archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$GARCH"
  mv "$GLOBAL"/*.ppm "$GLOBAL"/cam.txt "$GLOBAL"/frames.txt "$GARCH"/ 2>/dev/null || true
fi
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
  timeout -k 5 320 "$BIN" --config="$INI" --path=/opt/data/local/comi-hd-repo/game comi > run.log 2>&1 &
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
framegap(){ local a=$1 b=$2; echo $(( (10#$b - 10#$a) * 3 )); }

deadline=$((SECONDS+80)); LOADED=0
while [ $SECONDS -lt $deadline ]; do
  sleep 2; LL=$(lastentry); RM=$(field "$LL" room)
  if [ -n "$RM" ] && [ "$RM" != "87" ] && echo "$LL" | grep -q 'userPut=[1-9]'; then LOADED=1; break; fi
done
[ "$LOADED" = 1 ] || { echo "RESULT n/a load"; mark load_na; exit 3; }
mark loaded
if [ "$(lastinv)" = "1" ]; then
  sleep 6
  for ATT in 1 2 3 4 5; do send "key i"; waitinv 0 8 && break; done
  mark baseline_closed
fi

measure_room(){
  local ROOM=$1
  send "room $ROOM"
  deadline=$((SECONDS+35)); SW=0
  while [ $SECONDS -lt $deadline ]; do
    sleep 1
    if [ "$(lastroom)" = "$ROOM" ] && [ "$(curroom)" = "$ROOM" ]; then SW=1; break; fi
  done
  [ "$SW" = 1 ] || { echo "RESULT n/a room$ROOM"; mark "room${ROOM}_na"; return 1; }
  sleep 6
  cp -f "$CLEAN" "$RUN/hd_clean_room$ROOM.ppm" 2>/dev/null || true
  send "dump"; sleep 2
  local PRE=$(lastidx); local PREI=$(lastinv)
  send "key i"
  waitinv 1 15 || true
  sleep 6
  send "dump"; sleep 2
  local OPEN=$(lastidx); local OPENI=$(lastinv)
  local METHOD=key_i
  send "key i"
  if ! waitinv 0 12; then METHOD=inv_close; send "inv close"; waitinv 0 12 || true; fi
  sleep 6
  send "dump"; sleep 2
  local CLOSE=$(lastidx); local CLOSEI=$(lastinv)
  printf 'room=%s pre_idx=%s open_idx=%s close_idx=%s pre_inv=%s open_inv=%s close_inv=%s method=%s gap_open_close=%s\n' \
    "$ROOM" "$PRE" "$OPEN" "$CLOSE" "$PREI" "$OPENI" "$CLOSEI" "$METHOD" "$(framegap "$OPEN" "$CLOSE")" | tee -a summary.txt
  echo "RESULT room$ROOM pre=$PRE open=$OPEN close=$CLOSE pre_inv=$PREI open_inv=$OPENI close_inv=$CLOSEI method=$METHOD"
}

measure_room 14
measure_room 15
