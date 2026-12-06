#!/usr/bin/env bash
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue53/w/trace2
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/fifo
rm -f "$FIFO"; mkfifo "$FIFO"
cd "$RUN" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVKEY=1 HD_TRACE_INVBOARD=1 \
  HD_TRACE_INVOPEN=1 HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=0 HD_EXIT_AFTER=1000000 \
  timeout -k 5 120 "$BIN" --config="$INI" --path="$LANE/game" comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 7; exec 9<>"$FIFO" || exit 1; sleep 6
send(){ printf '%s\n\n' "$1" >&9; }
send "room 9"; sleep 7
send "rclick 173 318"; sleep 6
echo DONE
