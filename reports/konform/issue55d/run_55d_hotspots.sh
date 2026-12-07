#!/usr/bin/env bash
# Issue #55d: Hotspot-Kandidaten in Raum 9 pruefen (findObject + Verb-Entrypoints).
# Reine Diagnose ueber die FIFO; oeffnet weder Brett noch Coin.
# Aufruf: bash reports/konform/issue55d/run_55d_hotspots.sh [tag]
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue55d
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
TAG="${1:-hotspots}"
FIFO=$RUN/run_55d_${TAG}.fifo
LOG=$RUN/${TAG}.log
STATE=$RUN/${TAG}_hd_state.log
rm -f "$FIFO" "$STATE" "$LOG" "$LANE/run/hd_state.log"
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
cd "$LANE/run" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVBOARD=1 \
  HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=9 HD_CAPTURE_INV=1 HD_EXIT_AFTER=1000000 \
  timeout -k 5 90 "$BIN" --config="$INI" --path=game comi > "$LOG" 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill "$PID" 2>/dev/null; wait "$PID" 2>/dev/null; cp -f "$LANE/run/hd_state.log" "$STATE" 2>/dev/null || true; }
trap cleanup EXIT
sleep 6; exec 9<>"$FIFO" || exit 1; sleep 4
send(){ printf '%s\n\n' "$1" >&9; }
wait_for(){ local pat=$1 n=${2:-40} i; for i in $(seq 1 "$n"); do grep -aq "$pat" "$LANE/run/hd_state.log" && return 0; sleep 1; done; return 1; }
wait_for 'JEV INVTICK: count=4.*room=14' 50
sleep 2
send "room 9"
wait_for 'INVBOARD obj114.*room=9' 40
sleep 3
python3 "$RUN/xtest_mouse.py" resetwin

coords="440,160 480,200 300,200 300,280 320,240 100,250 390,360"
objs=""
for c in $coords; do
  x=${c%,*}; y=${c#*,}
  send "findobj $x $y"
  sleep 1
done
# Objekte, die im Raum 9 vorkommen (aus ROOM OBJ) plus die gefundenen.
for o in 275 276 277 278 279 280 282 284 285 286 287 288 289; do
  for v in 1 2 3 4 5 6 7 8; do
    send "entry $o $v"
  done
  sleep 1
done
send "dump"; sleep 2
echo RUN_DONE
