#!/usr/bin/env bash
# Issue #61: Woher kommt das 8-Bit-Bild hinter dem offenen Inventar?
# Raum 26 (Slot 16), geschlossen und offen je ein Dump samt Stufenbildern.
# Nur Messung. Aufruf: bash reports/konform/issue61/run61.sh
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue61
RD=$RUN/run26_steps
DUMPS=$RD/dumps
SAVES=$RUN/saves
GLOBAL=/opt/data/projects/comi-hd/work/dumps/hd_seq
STEPS=/opt/data/projects/comi-hd/work/dumps
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RD/jev_cmd.fifo
mkdir -p "$DUMPS" "$SAVES"
cp -f "$LANE/reports/konform/issue47i/saves/comi.s16" "$SAVES/comi.s16"

# Alte Aufnahmen verschieben, nicht loeschen.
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
  HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 HD_DUMP_DIR="$DUMPS" \
  HD_DUMP_STEPS=1 HD_DUMP_FULL=1 HD_DUMP_DIV=1 HD_EXIT_AFTER=1000000 \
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
copysteps(){ local tag=$1; for s in 1_hintergrund 2_vordergrund 3_objekte 4_kostueme; do cp -f "$STEPS/hd_step_$s.ppm" "$RD/step_${tag}_$s.ppm" 2>/dev/null || true; done; }

deadline=$((SECONDS+90)); LOADED=0
while [ $SECONDS -lt $deadline ]; do
  sleep 2; LL=$(lastentry); RM=$(field "$LL" room)
  if [ -n "$RM" ] && [ "$RM" != "87" ] && echo "$LL" | grep -q 'userPut=[1-9]'; then LOADED=1; break; fi
done
[ "$LOADED" = 1 ] || { echo "RESULT n/a load"; mark load_na; exit 3; }
mark loaded
waitroom 26 30 || true

if [ "$(lastinv)" = "1" ]; then
  sleep 4
  for ATT in 1 2 3 4 5; do send "key i"; waitinv 0 8 && break; done
  mark baseline_closed
fi

sleep 4
send "dump"; sleep 3
copysteps closed
mark room26_closed

send "key i"; waitinv 1 15 || true; sleep 6
for i in 01 02 03 04 05 06; do
  send "dump"; sleep 1
  copysteps "open$i"
done
mark room26_open

echo "RESULT closed=$(grep room26_closed summary.txt | sed 's/.*idx=//;s/ .*//') open=$(grep room26_open summary.txt | sed 's/.*idx=//;s/ .*//')"
