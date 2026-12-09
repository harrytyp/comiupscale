#!/usr/bin/env bash
# Issue 63e: same run as 63d, but with the repaired candidate HD pack.
set -u
LANE=/opt/data/worktrees/comi-c
BASE=$LANE/reports/konform/issue63/run63e_before
RUN=$BASE/act
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt; mkfifo "$FIFO"
pgrep -x scummvm >/dev/null && { echo "scummvm laeuft"; exit 1; }
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_ACTORS=1 HD_TRACE_DRAW=1 \
  HD_TRACE_LIMBS=1 HD_CAPTURE_ROOM=30 HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 \
  HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 \
  timeout -k 5 190 "$BIN" --config="$INI" --path="$BASE/run/game" --boot-param=30 comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 8; exec 9<>"$FIFO" || exit 1; sleep 5
send(){ printf '%s\n\n' "$1" >&9; }
lastwhere(){ grep -a 'JEV OBJSTATE: obj=707' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*where=\([0-9]*\).*/\1/p'; }
lastinv(){ grep -a 'JEV INV: count=' hd_state.log 2>/dev/null | tail -1; }
lastroom(){ grep -a 'JEV EGO:' hd_state.log | tail -1 | sed -n 's/.*room=\([0-9]*\).*/\1/p'; }
mark(){ printf '%-10s where=%s room=%s %s\n' "$1" "$(lastwhere)" "$(lastroom)" "$(lastinv)" | tee -a summary.txt; }
deadline=$((SECONDS+40)); OK=0
while [ $SECONDS -lt $deadline ]; do
  grep -aq 'entering room 30' hd_state.log 2>/dev/null && { OK=1; break; }; sleep 1
done
[ "$OK" = 1 ] || { echo "RESULT n/a room30"; exit 3; }
grep -a 'HD path' run.log | tail -1 | tee -a summary.txt
sleep 2; send dump; sleep 2; mark baseline
for v in 5 6 7 8 47 49 91; do
  send "act $v 707"; sleep 6; send dump; sleep 2; mark "act$v"
  w=$(lastwhere); r=$(lastroom)
  if [ "$w" != "1" ] || [ "$r" != "30" ]; then echo "CHANGE after act$v w=$w room=$r" | tee -a summary.txt; break; fi
done
for i in $(seq 1 12); do sleep 3; send dump; mark "after$i"; [ "$(lastroom)" != "30" ] && break; done
echo "RESULT where=$(lastwhere) room=$(lastroom) $(lastinv)" | tee -a summary.txt
