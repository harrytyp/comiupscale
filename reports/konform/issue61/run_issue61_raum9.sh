#!/usr/bin/env bash
# Issue #61: 8-Bit-Bereich hinter dem offenen Inventar in Raum 9.
# Save: reports/konform/issue61/raum9_run/saves/comi.s16 (Slot 16, laedt Raum 26;
# danach per FIFO "room 9" nach Raum 9). Inventar per "key i" oeffnen.
# Dump in voller Groesse mit HD_DUMP_DIV=1 und HD_TINT_8BIT=1. Nur Messung.
#
# Aufruf:
#   bash reports/konform/issue61/run_issue61_raum9.sh
# Fuer die VORHER-Kontrolle ohne Tint zusaetzlich HD_TINT_8BIT entfernen
# (siehe control.txt); der Code dafuer ist b71c6522 (gfx.cpp vor 20f2fd23).
set -u
LANE=${LANE:-/opt/data/worktrees/comi-b}
RUN=${RUN:-$LANE/reports/konform/issue61/raum9_run}
DUMPS=$RUN/dumps
SAVES=${SAVES:-$RUN/saves}
BIN=${BIN:-$LANE/scummvm/fork/build-x11/scummvm}
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$DUMPS" "$SAVES" /opt/data/projects/comi-hd/work/dumps
cd "$RUN" || exit 1
ln -sfn /opt/data/local/comi-hd-repo/game game
ln -sfn /opt/data/local/comi-hd-repo/hd hd
rm -f "$FIFO" hd_state.log run.log summary.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
if ! DISPLAY=:99 xdpyinfo >/dev/null 2>&1; then echo "FEHLER: Xvfb :99 antwortet nicht"; exit 1; fi

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVKEY=1 HD_TRACE_INVBOARD=1 \
  HD_LOAD_SLOT=16 HD_CAPTURE_ROOM=9 HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 \
  HD_DUMP_DIR="$DUMPS" HD_DUMP_STEPS=1 HD_DUMP_FULL=1 HD_DUMP_DIV=1 HD_TINT_8BIT=1 \
  HD_CAPTURE_INV=1 HD_EXIT_AFTER_SHOTS=4 HD_EXIT_AFTER=1000000 SDL_AUDIODRIVER=dummy \
  timeout -k 5 150 "$BIN" --config="$INI" --savepath="$SAVES" \
  --path=game comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 5
exec 9<>"$FIFO" || exit 1
send(){ printf '%s\n\n' "$1" >&9; }
lastinv(){ grep -a 'FRAMESTATE' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*inv=\([0-9]*\).*/\1/p'; }
lastidx(){ D=$(ls "$DUMPS"/h*.ppm 2>/dev/null | sort | tail -1); [ -n "$D" ] && basename "$D" .ppm | sed 's/^h//' || echo ""; }
lastroom(){ grep -a 'step2info:' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*curRoom=\([0-9]*\).*/\1/p'; }

for i in $(seq 1 40); do sleep 1; [ "$(lastroom)" = "26" ] && break; done
echo "loaded room=$(lastroom) inv=$(lastinv)" | tee summary.txt
send "room 9"
for i in $(seq 1 30); do sleep 1; [ "$(lastroom)" = "9" ] && break; done
echo "jumped room=$(lastroom) inv=$(lastinv)" | tee -a summary.txt
send "key i"
for i in $(seq 1 30); do sleep 1; [ "$(lastinv)" = "1" ] && break; done
echo "opened inv=$(lastinv) room=$(lastroom)" | tee -a summary.txt
for i in $(seq 1 60); do sleep 1; ls "$DUMPS"/h*.ppm >/dev/null 2>&1 && break; done
sleep 2
send "dump" || true
sleep 2
echo "idx=$(lastidx) inv=$(lastinv) room=$(lastroom)" | tee -a summary.txt
ls -la "$DUMPS" | head -20
