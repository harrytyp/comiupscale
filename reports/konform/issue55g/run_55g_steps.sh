#!/usr/bin/env bash
# Issue #55g, Lauf 3: Coin per echter XTest-Links-Taste erzeugen und dann das Inventar
# ueber den Engine-Schalter oeffnen (VAR_INVENTORY_SCRIPT per setvar auf den Inventar-
# Skriptwert), ohne die linke Taste loszulassen. So bleiben Coin-Actor und Brett im
# selben Spielzustand. Reine Messung, kein Fix.
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue55g
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=$RUN/scummvm_55g.ini
TAG="${1:-force_inv}"
FIFO=$RUN/55g_${TAG}.fifo
LOG=$RUN/${TAG}.log
STATE=$RUN/${TAG}_hd_state.log
DUMPS=$RUN/dumps_${TAG}
XT=$RUN/../issue55d/xtest_mouse.py
rm -rf "$DUMPS"; mkdir -p "$DUMPS"
rm -f "$FIFO" "$STATE" "$LOG" "$LANE/run/hd_state.log"
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
cd "$LANE/run" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" JEV_NO_DEBUGGER=1 HD_STATE_LOG=1 \
  HD_TRACE_INVBOARD=1 HD_TRACE_INVVERBS=1 HD_TRACE_INVKEY=1 HD_TRACE_DRAW=1 \
  HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=9 HD_CAPTURE_INV=1 \
  HD_DUMP_SEQ=1 HD_DUMP_DIR="$DUMPS" HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1 \
  HD_DUMP_STEPS=1 HD_DUMP_FULL=1 HD_DUMP_AT="${AT:-750}" \
  HD_EXIT_AFTER=1000000 \
  timeout -k 5 200 "$BIN" --config="$INI" --path=game comi > "$LOG" 2>&1 &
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
python3 "$XT" resetwin
sleep 1

# Coin: linke Taste echt halten, Inventar zu.
python3 "$XT" move 1760 640 sleep 1 down 1
sleep 5
send "vars 300 340"
send "dump"
sleep 1

# Inventar per Engine-Schalter oeffnen, linke Taste bleibt unten.
send "setvar 57 46"
sleep 1
send "inv"
sleep 3
send "vars 300 340"
send "dump"
sleep 2

# Inventar wieder schliessen, Coin bleibt.
send "inv close"
sleep 3
send "vars 300 340"
send "dump"
sleep 2
python3 "$XT" up 1
sleep 2
echo RUN_DONE
