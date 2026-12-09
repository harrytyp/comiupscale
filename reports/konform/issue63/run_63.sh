#!/usr/bin/env bash
# Issue #63: Slot 39 -> Raum 30, Pin (Objekt 707) aufnehmen, Mort-Szene aufnehmen.
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue63/run63
DUMPS=$RUN/dumps
SAVES=$RUN/saves
GLOBAL=/opt/data/projects/comi-hd/work/dumps/hd_seq
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$DUMPS" "$SAVES"
cp -f /opt/data/local/comi-hd-repo/release/linux/saves/comi.s39 "$SAVES/comi.s39"
if ls "$DUMPS"/*.ppm >/dev/null 2>&1; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"; mv "$DUMPS"/*.ppm "$DUMPS"/cam.txt "$DUMPS"/frames.txt "$ARCH"/ 2>/dev/null || true
fi
if ls "$GLOBAL"/*.ppm >/dev/null 2>&1; then
  GARCH=$RUN/global_archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$GARCH"; mv "$GLOBAL"/*.ppm "$GLOBAL"/cam.txt "$GLOBAL"/frames.txt "$GARCH"/ 2>/dev/null || true
fi
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
if ! DISPLAY=:99 xdpyinfo >/dev/null 2>&1; then echo "FEHLER: Xvfb :99 antwortet nicht"; exit 1; fi

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_ACTORS=1 HD_TRACE_DRAW=1 \
  HD_TRACE_LIMBS=1 HD_CAPTURE_ROOM=30 \
  HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 HD_DUMP_DIR="$DUMPS" \
  HD_EXIT_AFTER=1000000 \
  timeout -k 5 200 "$BIN" --config="$INI" --savepath="$SAVES" \
  --path="$LANE/run/game" --boot-param=30 comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 8
exec 9<>"$FIFO" || exit 1
sleep 5
send(){ printf '%s\n\n' "$1" >&9; }
lastidx(){ D=$(ls "$DUMPS"/h*.ppm 2>/dev/null | sort | tail -1); [ -n "$D" ] && basename "$D" .ppm | sed 's/^h//' || echo ""; }
lastwhere(){ grep -a 'JEV OBJSTATE: obj=707' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*where=\([0-9]*\).*/\1/p'; }
lastinv(){ grep -a 'JEV INV: count=' hd_state.log 2>/dev/null | tail -1; }
mark(){ printf '%-18s idx=%s where=%s %s\n' "$1" "$(lastidx)" "$(lastwhere)" "$(lastinv)" | tee -a summary.txt; }

deadline=$((SECONDS+70)); OK=0
while [ $SECONDS -lt $deadline ]; do
  if grep -aq 'ROOM CHANGE: entering room 30' hd_state.log 2>/dev/null; then OK=1; break; fi
  sleep 1
done
if [ "$OK" != 1 ]; then echo "RESULT n/a room30" | tee -a summary.txt; exit 3; fi
sleep 4
send dump; sleep 2
mark loaded_room30

for v in 5 6 7 8 14; do
  send "useobj 707 $v"; sleep 2
  send dump; sleep 2
  mark "verb$v"
  w=$(lastwhere)
  if [ "$w" = "4" ]; then
    echo "PICKUP verb=$v" | tee -a summary.txt
    break
  fi
done

for i in $(seq 1 12); do
  sleep 3
  send dump
  mark "after$i"
done
echo "RESULT idx_end=$(lastidx) where=$(lastwhere)" | tee -a summary.txt
