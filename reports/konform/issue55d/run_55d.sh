#!/usr/bin/env bash
# Issue #55d – Verb-Coin im Harness mit *echten* X11/XTest-Mausereignissen.
#
# Ablauf:
#   1. Slot 99 laden (Raum 14, Inventar-Script gesetzt), per FIFO nach Raum 9.
#   2. Spiel fenster per XMoveWindow nach (0,0) legen, damit XTest-Koordinaten
#      eindeutig sind: root = Spielkoordinate * 4 (HD_SCALE).
#   3. Inventarbrett mit echtem rechten XTest-Klick oeffnen, inv=1 verifizieren.
#   4. Bei offenem Brett linke Taste echt gedrueckt halten auf mehreren
#      Kandidaten (Szene-Hotspot, Inventaritem, Ego). Waehrend des Haltens
#      werden HD-Frames gedumpt.
#   5. Zustandslog + Frames bleiben im Issue-Verzeichnis.
#
# Aufruf: bash reports/konform/issue55d/run_55d.sh [tag]
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue55d
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
TAG="${1:-run}"
FIFO=$RUN/run_55d_${TAG}.fifo
LOG=$RUN/${TAG}.log
STATE=$RUN/${TAG}_hd_state.log
DUMPS=$RUN/${TAG}_dumps
GLOBAL_DUMPS=/opt/data/projects/comi-hd/work/dumps/hd_seq
ARCH=$RUN/archive_${TAG}
XT=$RUN/xtest_mouse.py

mkdir -p "$DUMPS" "$ARCH"
# Fremde Reste des globalen Dump-Verzeichnisses nur verschieben, nie loeschen.
if [ -d "$GLOBAL_DUMPS" ]; then
  find "$GLOBAL_DUMPS" -maxdepth 1 -type f -name '*.ppm' -exec mv {} "$ARCH"/ \; 2>/dev/null || true
fi
rm -f "$FIFO" "$STATE" "$LOG" "$LANE/run/hd_state.log"
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
cd "$LANE/run" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 \
  HD_TRACE_INVBOARD=1 HD_TRACE_INVVERBS=1 HD_TRACE_INVKEY=1 HD_TRACE_DRAW=1 \
  HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=9 HD_CAPTURE_INV=1 \
  HD_DUMP_SEQ=1 HD_DUMP_DIR="$DUMPS" HD_EXIT_AFTER=1000000 \
  timeout -k 5 190 "$BIN" --config="$INI" --path=game comi > "$LOG" 2>&1 &
PID=$!
cleanup(){
  exec 9>&- 2>/dev/null || true
  kill "$PID" 2>/dev/null
  wait "$PID" 2>/dev/null
  cp -f "$LANE/run/hd_state.log" "$STATE" 2>/dev/null || true
}
trap cleanup EXIT

sleep 6; exec 9<>"$FIFO" || exit 1; sleep 4
send(){ printf '%s\n\n' "$1" >&9; }
state(){ grep -a "$1" "$LANE/run/hd_state.log" 2>/dev/null | tail -1; }
wait_for(){ local pat=$1 n=${2:-40}; local i; for i in $(seq 1 "$n"); do grep -aq "$pat" "$LANE/run/hd_state.log" && return 0; sleep 1; done; return 1; }

# Slot 99 -> Raum 14.
wait_for 'JEV INVTICK: count=4.*room=14' 50
sleep 2
send "room 9"
wait_for 'INVBOARD obj114.*room=9' 40
sleep 3

# Fenster nach (0,0); ab hier gilt XTest = Spielkoordinate * 4.
python3 "$XT" resetwin

phase(){ local name=$1 x=$2 y=$3 secs=$4
  echo "== $name: links halten auf ($x,$y) fuer ${secs}s =="
  send "findobj $x $y"; sleep 1
  python3 "$XT" move $((x * 4)) $((y * 4)) sleep 1 down 1 sleep "$secs"
  send "dump"; sleep 1
  python3 "$XT" up 1 sleep 1
  send "dump"; sleep 1
}

# Brett mit echtem rechtem Klick oeffnen (neutraler Punkt).
echo "== Inventar per echtem XTest-Rclick oeffnen =="
python3 "$XT" move 1600 1600 sleep 1 click 3
wait_for 'FRAMESTATE.*inv=1' 20
sleep 2
state 'FRAMESTATE'
send "dump"; sleep 1

# Kandidaten bei offenem Brett. Alle Haltephasen laufen mit inv=1.
phase scene_door 440 160 5
phase scene_zone 300 280 5
phase inv_item   140 208 5
phase ego        504 430 5

send "dump"; sleep 2
echo RUN_DONE
