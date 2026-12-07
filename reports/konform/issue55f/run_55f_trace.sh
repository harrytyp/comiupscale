#!/usr/bin/env bash
# Issue #55f: Skript-/Opcode-Spur fuer den Verb-Coin in Raum 9.
# Ziel: Skript 32 (VAR_VERB_SCRIPT) und den Coin-erzeugenden Opcode sichtbar machen.
# Reine Diagnose, kein Fix.
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue55f
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=$RUN/scummvm_55f_trace.ini
TAG="${1:-trace}"
FIFO=$RUN/55f_${TAG}.fifo
LOG=$RUN/${TAG}.log
STATE=$RUN/${TAG}_hd_state.log
rm -f "$FIFO" "$STATE" "$LOG" "$LANE/run/hd_state.log"
rm -f "$LANE"/run/dumps/script-32.dmp "$LANE"/run/dumps/script-55.dmp
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
cd "$LANE/run" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" JEV_NO_DEBUGGER=1 HD_STATE_LOG=1 \
  HD_TRACE_INVBOARD=1 HD_TRACE_INVVERBS=1 HD_TRACE_INVKEY=1 HD_TRACE_DRAW=1 \
  HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=9 HD_CAPTURE_INV=1 \
  HD_DUMP_SEQ=1 HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 \
  timeout -k 5 120 "$BIN" --config="$INI" --path=game comi > "$LOG" 2>&1 &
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
python3 "$RUN/../issue55d/xtest_mouse.py" resetwin 2>/dev/null || true

# Rechte Taste auf Szene halten: COMI oeffnet den Coin ueber VAR_RIGHTBTN_HOLD.
send "traceops 6000 0"
sleep 1
send "vars 0 80"
sleep 1
send "rhold 300 280"
sleep 6
send "dump"
sleep 1
send "rrelease"
sleep 2

# Linke Taste zum Vergleich (55d-Pfad).
send "traceops 3000 0"
send "press 300 280"
sleep 4
send "release"
sleep 2

send "vars 0 80"
send "dump"
sleep 2
echo RUN_DONE
