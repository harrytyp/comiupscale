#!/usr/bin/env bash
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue55f
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=$RUN/scummvm_55f_trace.ini
TAG="${1:-vars}"
FIFO=$RUN/55f_${TAG}.fifo
LOG=$RUN/${TAG}.log
STATE=$RUN/${TAG}_hd_state.log
rm -f "$FIFO" "$STATE" "$LOG" "$LANE/run/hd_state.log"; mkfifo "$FIFO"
pgrep -x scummvm >/dev/null && { echo busy; exit 1; }
cd "$LANE/run" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" JEV_NO_DEBUGGER=1 HD_STATE_LOG=1 HD_TRACE_INVKEY=1 \
 HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=9 HD_EXIT_AFTER=1000000 \
 timeout -k 5 90 "$BIN" --config="$INI" --path=game comi > "$LOG" 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null||true; kill "$PID" 2>/dev/null; wait "$PID" 2>/dev/null; cp -f "$LANE/run/hd_state.log" "$STATE" 2>/dev/null||true; }
trap cleanup EXIT
sleep 6; exec 9<>"$FIFO"||exit 1; sleep 4
send(){ printf '%s\n\n' "$1" >&9; }
wait_for(){ local p=$1 n=${2:-40} i; for i in $(seq 1 $n); do grep -aq "$p" "$LANE/run/hd_state.log" && return 0; sleep 1; done; return 1; }
wait_for 'JEV INVTICK: count=4.*room=14' 50; sleep 1
send "room 9"; wait_for 'INVBOARD obj114.*room=9' 40; sleep 2
send "gmove 440 160"; sleep 2
send "vars 190 215"; sleep 1
send "press 440 160"; sleep 3
send "vars 190 215"; send "vars 300 340"; sleep 2
send "release"; sleep 2
echo DONE
