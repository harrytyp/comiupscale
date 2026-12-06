#!/usr/bin/env bash
# Issue #47y: comi.s16 (Raum 26) laden, per JEV-FIFO nach Raum 22 springen,
# HD-Draws/Actor-Slots und HD+8-Bit-Bilder von Raum 22 aufnehmen.
# Nur Messung; Produktionspack und Zeichenweg unberuehrt.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue47/y/run_room22
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev.fifo
mkdir -p "$RUN/saves" "$RUN/dumps"
cp "$LANE/.agent-runs/new47b/comi/comi.s16" "$RUN/saves/comi.s16"
cd "$RUN" || exit 1
rm -f hd_state.log run.log "$FIFO" dumps/*.ppm dumps/*.txt
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
mkfifo "$FIFO"

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 \
  HD_LOAD_SLOT=16 HD_CAPTURE_ROOM=22 HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=3 \
  HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 \
  timeout -k 5 240 "$BIN" --config="$INI" --savepath="$RUN/saves" \
    --path="$LANE/game" comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 7
exec 9<>"$FIFO" || exit 1
send(){ printf '%s\n\n' "$1" >&9; }
state(){ grep -a "$1" hd_state.log 2>/dev/null | tail -1; }

# Auf geladenen Slot warten (Raum 26).
for i in $(seq 1 40); do
  if state 'ROOM CHANGE: entering room 26' | grep -q room; then break; fi
  sleep 1
done
state 'ROOM CHANGE: entering room 26' > loaded.txt
send "room 22"
for i in $(seq 1 40); do
  if state 'ROOM CHANGE: entering room 22' | grep -q room; then break; fi
  sleep 1
done
sleep 4
# Nach rechts laufen, damit die Objekte bei Welt-x ~2640 ins 640er-Fenster kommen.
send "walk 600 300"
sleep 8
send "walk 600 350"
sleep 6
send "dump"
sleep 3
state 'ROOM CHANGE: entering room 22' > in_room22.txt
grep -a 'ACTORS .*room=22' hd_state.log | tail -40 > actors_room22.txt || true
grep -a 'DRAW raumobj\|DRAW kostuem' hd_state.log | tail -80 > draws_tail.txt || true
grep -a 'CABANA\|cabana\|0129\|0130' hd_state.log > cabana_trace.txt || true
echo "DONE h=$(ls dumps/h*.ppm 2>/dev/null | wc -l) r=$(ls dumps/r*.ppm 2>/dev/null | wc -l) frames=$(ls dumps/frames.txt 2>/dev/null | wc -l)"
