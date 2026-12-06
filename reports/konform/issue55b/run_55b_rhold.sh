#!/usr/bin/env bash
# Issue #55b: rechtes Button-Halten (rhold/rrelease) im Harness.
# Slot 99, Raum 9, Inventar per rclick oeffnen, dann rhold auf ein Inventaritem.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue55b
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=/opt/data/tmp/jev_cmd_comi-c.fifo
TAG="${1:-run}"
LOG=$RUN/${TAG}.log
STATE=$RUN/${TAG}_hd_state.log
DUMPS=$RUN/${TAG}_dumps

mkdir -p "$DUMPS"
if [ -d "$DUMPS" ]; then find "$DUMPS" -maxdepth 1 -type f -name '*.ppm' -delete; fi
rm -f "$FIFO" "$STATE" "$LANE/run/hd_state.log"; mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
cd "$LANE/run" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 \
  HD_TRACE_INVBOARD=1 HD_TRACE_INVVERBS=1 HD_TRACE_INVKEY=1 HD_TRACE_DRAW=1 \
  HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=9 HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1 \
  HD_DUMP_SEQ=1 HD_DUMP_DIR="$DUMPS" HD_EXIT_AFTER=1000000 \
  timeout -k 5 160 "$BIN" --config="$INI" --path=game comi > "$LOG" 2>&1 &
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
send "dump"; sleep 2
# Inventar oeffnen (rclick), dann warten bis das verzoegerte Brett komponiert ist.
send "rclick 320 240"
for i in $(seq 1 30); do grep -aq 'INVBOARD overlay deferred=1' "$LANE/run/hd_state.log" && break; sleep 1; done
sleep 3
send "dump"; sleep 2
# Hotspot pruefen: Inventaritem obj 120 liegt laut 55a-Log bei 100,180, Groesse 80x56.
send "findobj 140 208"; sleep 1
send "findobj 320 240"; sleep 1
send "dump"; sleep 2
# Rechtes Button-Halten auf dem Inventaritem, etwa 12 Frames.
send "rhold 140 208"; sleep 1
send "dump"; sleep 1
send "dump"; sleep 1
send "rrelease"; sleep 2
send "dump"; sleep 2
echo RUN_DONE
