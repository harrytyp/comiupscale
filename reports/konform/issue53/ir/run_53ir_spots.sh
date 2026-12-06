#!/usr/bin/env bash
# Issue #53ir: Inventar an mehreren Ego-Stellen (Raum 14/15), Rechtsklick-Pfad.
# Je Stelle: Brett zu, walk, dump, rclick, warten inv=1, dump, Brett mit i zu.
# Aufruf: bash run_53ir_spots.sh
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue53/ir/spots
DUMPS=$RUN/dumps
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$DUMPS"
if ls "$DUMPS"/*.ppm >/dev/null 2>&1; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"
  mv "$DUMPS"/*.ppm "$DUMPS"/cam.txt "$DUMPS"/frames.txt "$ARCH"/ 2>/dev/null || true
fi
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_SKIP=1 HD_TRACE_INVKEY=1 \
  HD_TRACE_INVBOARD=1 HD_TRACE_INVOPEN=1 HD_CAPTURE_INV=1 HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=0 \
  HD_TRACE_OBJ=1 HD_TRACE_DRAW=1 HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 \
  HD_DUMP_DIR="$DUMPS" HD_EXIT_AFTER=1000000 \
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
waitinv(){ local z=$1 t=$((SECONDS+$2)); while [ $SECONDS -lt $t ]; do [ "$(lastinv)" = "$z" ] && return 0; sleep 1; done; return 1; }

deadline=$((SECONDS+80)); LOADED=0
while [ $SECONDS -lt $deadline ]; do
  sleep 2; LL=$(lastentry); RM=$(field "$LL" room)
  if [ -n "$RM" ] && [ "$RM" != "87" ] && echo "$LL" | grep -q 'userPut=[1-9]'; then LOADED=1; break; fi
done
[ "$LOADED" = 1 ] || { echo "RESULT n/a load"; exit 3; }
echo "loaded room=$(lastroom) inv=$(lastinv)"
if [ "$(lastinv)" = "1" ]; then
  for A in 1 2 3 4 5; do send "key i"; waitinv 0 8 && break; done
fi

spot(){
  local ROOM=$1 X=$2 Y=$3 TAG=$4
  send "room $ROOM"
  local t=$((SECONDS+35)); while [ $SECONDS -lt $t ]; do sleep 1; [ "$(lastroom)" = "$ROOM" ] && [ "$(curroom)" = "$ROOM" ] && break; done
  sleep 3
  send "walk $X $Y"; sleep 8
  send "dump"; sleep 2; local PRE=$(lastidx)
  local L0=$(wc -l < hd_state.log)
  send "rclick 320 2"
  waitinv 1 15 || true
  sleep 5
  send "dump"; sleep 2; local OPEN=$(lastidx)
  local L1=$(wc -l < hd_state.log)
  tail -n +$((L0+1)) hd_state.log > "window_$TAG.txt"
  local ITEMS=$(grep -ac 'INV-BLAST obj=.* art=inv' "window_$TAG.txt")
  local NONBOARD=$(grep -a 'INV-BLAST obj=.* art=inv' "window_$TAG.txt" | grep -avc 'obj=114 ')
  local D26D=$(grep -ac 'step2.6d inv-items-over-board' "window_$TAG.txt")
  local OVER=$(grep -ac 'INVBOARD overlay deferred=1' "window_$TAG.txt")
  local ACT=$(grep -ac 'INVBOARD obj114 .*invActive=1' "window_$TAG.txt")
  local XS=$(grep -a 'step2info:' "window_$TAG.txt" | tail -1 | sed -n 's/.*xstart=\([0-9-]*\).*/\1/p')
  echo "$TAG room=$ROOM walk=$X,$Y pre=$PRE open=$OPEN inv=$(lastinv) xstart=$XS overlay=$OVER invActive=$ACT invBlast=$ITEMS itemBlast=$NONBOARD d26d=$D26D" | tee -a summary.txt
  for A in 1 2 3 4 5 6; do send "key i"; waitinv 0 8 && break; done
  sleep 3
}

spot 14 520 430 r14_plaque
spot 14 300 400 r14_mid
spot 15 860 400 r15_sign
spot 15 1100 400 r15_east
