#!/usr/bin/env bash
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue64/run64
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log hd_skip.log; mkfifo "$FIFO"
pgrep -x scummvm >/dev/null && { echo "scummvm laeuft"; exit 1; }
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_SKIP=1 HD_TRACE_ARM=1 \
  HD_CAPTURE_ROOM=30 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1 HD_DUMP_SEQ=1 HD_DUMP_REF=1 \
  HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 \
  timeout -k 5 150 "$BIN" --config="$INI" --path="$LANE/run/game" --boot-param=30 comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 8; exec 9<>"$FIFO" || exit 1; sleep 5
send(){ printf '%s\n\n' "$1" >&9; }
for i in $(seq 1 30); do grep -aq 'entering room 30' hd_state.log 2>/dev/null && break; sleep 1; done
send dump; sleep 2
# click cauldron area / large object 712 center and Voodoo Lady
for c in "click 456 168" "click 292 200" "gclick" "click 400 150" "gclick" "click 456 200" "click 300 300" "gclick"; do
  send "$c"; sleep 4; send dump; sleep 1
done
sleep 30
send dump; sleep 3
