#!/usr/bin/env bash
# a35-bit52 A/B: #35 Cursor-Glitch Raum 9, Zustand VOR erstem Klick.
# Einziger Unterschied: HD_DEBUG ($1). aus=0, an=4503599627370496 (nur Bit 52).
# Weg wie ebenen15/text-bit52 (#37-Weg), weil sicht.sh (boot-param) fuer
# Raumwechsel-Szenen unzuverlaessig ist: Save16 laden, FIFO "room 9",
# dann NUR "gmove 320 100" (kein click, kein key, kein inv), dann dump.
# gmove setzt _mouse.x/y (scumm.cpp:3746-3752) ohne Klick; 320,100 = Bildmitte
# oben (640x480-Raum), weg vom Verb-/Inventarbereich unten.
# Aufruf: run_a35.sh <HD_DEBUG> <aus|an>
set -u
HDDBG=${1:?HD_DEBUG-Wert fehlt}
VAR=${2:?Variante fehlt}
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/sicht/a35-bit52/run-$VAR
DUMPS=$RUN/dumps
SAVES=$RUN/saves
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$DUMPS" "$SAVES"
cp -f "$LANE/reports/konform/issue61/raum9_run/saves/comi.s16" "$SAVES/comi.s16"
cd "$RUN" || exit 1
ln -sfn /opt/data/local/comi-hd-repo/game game
ln -sfn /opt/data/local/comi-hd-repo/hd hd
rm -f "$FIFO" hd_state.log run.log summary.txt
rm -f "$DUMPS"/*.ppm "$DUMPS"/cam.txt "$DUMPS"/frames.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
if ! DISPLAY=:99 xdpyinfo >/dev/null 2>&1; then echo "FEHLER: Xvfb :99 antwortet nicht"; exit 1; fi

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_DEBUG="$HDDBG" HD_STATE_LOG=1 \
  HD_LOAD_SLOT=16 HD_CAPTURE_ROOM=9 \
  HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=5 \
  HD_CAPTURE_INV=1 HD_DUMP_DIR="$DUMPS" HD_DUMP_FULL=1 HD_DUMP_DIV=1 \
  HD_EXIT_AFTER=1000000 SDL_AUDIODRIVER=dummy \
  timeout -k 5 150 "$BIN" --config="$INI" --savepath="$SAVES" \
  --path=game comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 6
exec 9<>"$FIFO" || exit 1
send(){ printf '%s\n' "$1" >&9; echo "$1" >> sent_commands.log; }
lastinv(){ grep -a 'FRAMESTATE' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*inv=\([0-9]*\).*/\1/p'; }
lastidx(){ D=$(ls "$DUMPS"/h*.ppm 2>/dev/null | sort | tail -1); [ -n "$D" ] && basename "$D" .ppm | sed 's/^h//' || echo ""; }
curroom(){ grep -a 'step2info:' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*curRoom=\([0-9]*\).*/\1/p'; }

for i in $(seq 1 40); do sleep 1; [ "$(curroom)" = "26" ] && break; done
echo "variante=$VAR HD_DEBUG=$HDDBG loaded room=$(curroom) inv=$(lastinv)" | tee summary.txt
send "room 9"
for i in $(seq 1 30); do sleep 1; [ "$(curroom)" = "9" ] && break; done
echo "jumped room=$(curroom) inv=$(lastinv)" | tee -a summary.txt
sleep 3
# KEIN Klick, KEIN key: nur Cursor bewegen (Zustand vor erstem Klick, #35).
send "gmove 320 100"
sleep 14
echo "after gmove inv=$(lastinv) room=$(curroom)" | tee -a summary.txt
grep -a 'FRAMESTATE' hd_state.log | tail -1 | tee -a summary.txt
grep -a 'CURSOR_HD obj=' hd_state.log | tail -1 | tee -a summary.txt
send "dump"
sleep 3
echo "idx=$(lastidx) inv=$(lastinv) room=$(curroom)" | tee -a summary.txt
echo "h_dumps=$(ls "$DUMPS"/h*.ppm 2>/dev/null | wc -l) r_dumps=$(ls "$DUMPS"/r*.ppm 2>/dev/null | wc -l)" | tee -a summary.txt
