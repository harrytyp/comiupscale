#!/usr/bin/env bash
# Issue #55g: Coin nach 55f erzeugen, dann Inventar oeffnen und denselben Zustand dumpen.
# Coin: linke Taste (press) auf der Szene bei geschlossenem Inventar (VAR312==1).
# Danach `inv` (Engine-Schalter runInventoryScript) bei weiter gehaltener linker Taste.
# Kein Fix, reine Messung.
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue55g
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=$RUN/scummvm_55g.ini
TAG="${1:-coin_inv}"
FIFO=$RUN/55g_${TAG}.fifo
LOG=$RUN/${TAG}.log
STATE=$RUN/${TAG}_hd_state.log
DUMPS=$RUN/dumps_${TAG}
rm -rf "$DUMPS"; mkdir -p "$DUMPS"
rm -f "$FIFO" "$STATE" "$LOG" "$LANE/run/hd_state.log"
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
cd "$LANE/run" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" JEV_NO_DEBUGGER=1 HD_STATE_LOG=1 \
  HD_TRACE_INVBOARD=1 HD_TRACE_INVVERBS=1 HD_TRACE_INVKEY=1 HD_TRACE_DRAW=1 \
  HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=9 HD_CAPTURE_INV=1 \
  HD_DUMP_SEQ=1 HD_DUMP_DIR="$DUMPS" HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1 \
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
python3 "$RUN/../issue55d/xtest_mouse.py" resetwin 2>/dev/null || true

# Cursor auf den Hotspot, Inventar bleibt ZU. Baseline ohne Coin/ohne Brett.
send "gmove 440 160"
sleep 4
send "vars 300 340"
send "dump"

# Linke Taste halten: script32(mode=1) -> script34 -> script42 -> bitvar8=1 -> script65 Actor 50.
send "traceops 40000 0"
send "press 440 160"
sleep 8
send "vars 300 340"
send "dump"
sleep 2

# Inventar oeffnen, linke Taste bleibt gehalten. Coin soll zu diesem Zeitpunkt existieren.
# `inv` ist wirkungslos, solange VAR_INVENTORY_SCRIPT==0 (hier 0); rechte Taste nimmt
# den Spielpfad (script33 -> script46).
send "rclick 440 160"
sleep 3
send "vars 300 340"
send "dump"
sleep 3
send "rclick 440 160"
sleep 2
send "vars 300 340"
send "dump"
sleep 2

# Taste loslassen.
send "release"
sleep 4
send "vars 300 340"
send "dump"
sleep 2
echo RUN_DONE
