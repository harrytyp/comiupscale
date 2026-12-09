#!/usr/bin/env bash
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue63/run63d/entry
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN"
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log; mkfifo "$FIFO"
pgrep -x scummvm >/dev/null && { echo "scummvm laeuft"; exit 1; }
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_ACTORS=1 HD_TRACE_DRAW=1 \
  HD_TRACE_LIMBS=1 HD_EXIT_AFTER=1000000 \
  timeout -k 5 120 "$BIN" --config="$INI" --path="$LANE/run/game" --boot-param=30 comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 8; exec 9<>"$FIFO" || exit 1; sleep 5
send(){ printf '%s\n\n' "$1" >&9; }
deadline=$((SECONDS+40)); OK=0
while [ $SECONDS -lt $deadline ]; do
  grep -aq 'entering room 30' hd_state.log 2>/dev/null && { OK=1; break; }; sleep 1
done
[ "$OK" = 1 ] || { echo "RESULT n/a room30"; exit 3; }
sleep 2
send dump; sleep 2
send "findobj 400 350"; send "findobj 392 340"; send "findobj 396 360"
for v in $(seq 1 160); do send "entry 707 $v"; done
sleep 6
send dump
sleep 3
echo "=== ENTRIES (nonzero) ==="
grep -a 'JEV ENTRY: obj=707' hd_state.log | awk '{print $NF=="0"?"":$0}' | grep -v '^$' || true
echo "=== OBJ ==="
grep -a 'JEV OBJSTATE: obj=707' hd_state.log | tail -2
grep -a 'JEV EGO:' hd_state.log | tail -2
grep -a 'JEV HARNESS: findObject' hd_state.log | tail -5
