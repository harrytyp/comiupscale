#!/usr/bin/env bash
# Issue #55b, Lauf 2: (A) Coin ohne Inventar, (B) Inventar offen + rhold, (C) rhold, dann
# Inventar per Taste i oeffnen (beide gleichzeitig).
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue55b
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=/opt/data/tmp/jev_cmd_comi-c.fifo
TAG="${1:-run2}"
LOG=$RUN/${TAG}.log
STATE=$RUN/${TAG}_hd_state.log
DUMPS=$RUN/${TAG}_dumps
mkdir -p "$DUMPS"
rm -f "$FIFO" "$STATE" "$LANE/run/hd_state.log"; mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
cd "$LANE/run" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 \
  HD_TRACE_INVBOARD=1 HD_TRACE_INVVERBS=1 HD_TRACE_INVKEY=1 HD_TRACE_DRAW=1 \
  HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=9 HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1 \
  HD_DUMP_SEQ=1 HD_DUMP_DIR="$DUMPS" HD_EXIT_AFTER=1000000 \
  timeout -k 5 190 "$BIN" --config="$INI" --path=game comi > "$LOG" 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; cp -f "$LANE/run/hd_state.log" "$STATE" 2>/dev/null || true; }
trap cleanup EXIT
sleep 6; exec 9<>"$FIFO" || exit 1; sleep 4
send(){ printf '%s\n\n' "$1" >&9; }
state(){ grep -a "$1" "$LANE/run/hd_state.log" 2>/dev/null | tail -1; }
for i in $(seq 1 50); do state 'JEV INVTICK: count=4' | grep -q 'room=14' && break; sleep 1; done
sleep 2
send "room 9"
for i in $(seq 1 40); do state 'INVBOARD obj114' | grep -q 'room=9' && break; sleep 1; done
sleep 3
# A: Coin ohne offenes Inventar.
send "findobj 320 240"; sleep 1
send "dump"; sleep 1
send "rhold 320 240"; sleep 1
send "dump"; sleep 1
send "rrelease"; sleep 1
# B: Inventar per rclick oeffnen, dann rhold.
send "rclick 320 240"
for i in $(seq 1 20); do grep -aq 'INVBOARD overlay deferred=1' "$LANE/run/hd_state.log" && break; sleep 1; done
sleep 2
send "findobj 320 240"; sleep 1
send "dump"; sleep 1
send "rhold 320 240"; sleep 1
send "dump"; sleep 1
send "rrelease"; sleep 1
# C: rhold, dann Inventar per Taste i oeffnen, waehrend gehalten wird.
send "rhold 320 240"; sleep 1
send "keyh i"; sleep 1
send "dump"; sleep 1
send "key i"; sleep 1
send "dump"; sleep 1
send "rrelease"; sleep 1
send "dump"; sleep 1
echo RUN_DONE
