#!/usr/bin/env bash
# Issue #41 (huhn41): frische HD_DUMP_SEQ-Bildfolge Raum 14, Huhn in h und r im selben Fenster.
# Muster: reports/konform/issue41w/run_41w_force.sh (--boot-param=14 + HD_SCROLL_TEST),
# aber eigener Dump-Ordner per HD_DUMP_DIR (kein globaler hd_seq-Ordner angefasst)
# und EXIT_AFTER=610, damit alle fuenf Kamerapositionen (0/200/400/600/800, je 40
# Aufnahmen) geschrieben werden; bei 600 und 800 liegt die Henne (Raum-x 1065) im Fenster.
#
# Aufruf: bash run_huhn.sh <laufname> [HD_LAYER_MODEL=1]
#   bash reports/konform/issue41/huhn41/run_huhn.sh run_aus
#   bash reports/konform/issue41/huhn41/run_huhn.sh run_an HD_LAYER_MODEL=1
# Ergebnis: _measure_archive/huhn41/<laufname>/{dumps/h*.ppm,r*.ppm,cam.txt,frames.txt,
#           hd_state.log,run.log,params.txt}
set -u
NAME=${1:?Laufname fehlt, z.B. run_aus}
EXTRA=${2:-}
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/_measure_archive/huhn41/$NAME
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
DUMPS=$RUN/dumps
FIFO=$RUN/jev_cmd_huhn41.fifo
LOG=$RUN/run.log
STATE=$RUN/hd_state.log

if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
mkdir -p "$DUMPS"
ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
rm -f "$LOG" "$STATE" "$FIFO" "$DUMPS"/h*.ppm "$DUMPS"/r*.ppm "$DUMPS"/cam.txt "$DUMPS"/frames.txt
mkfifo "$FIFO"
{
  echo "name=$NAME extra=$EXTRA"
  echo "bin=$BIN"
  echo "cmd=$BIN --config=$INI --path=game --boot-param=14 comi"
  echo "env=HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 HD_SPY=1 HD_SCROLL_TEST=1 HD_SCROLL_HOLD=40 HD_SCROLL_STEP=200 HD_CAPTURE_ROOM=14 HD_DUMP_SEQ=1 HD_EXIT_AFTER=610 HD_DUMP_DIR=$DUMPS $EXTRA"
} > "$RUN/params.txt"

cd "$RUN" || exit 1
env DISPLAY=:99 JEV_CMD_FIFO="$FIFO" \
  HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 HD_SPY=1 \
  HD_SCROLL_TEST=1 HD_SCROLL_HOLD=40 HD_SCROLL_STEP=200 \
  HD_CAPTURE_ROOM=14 HD_DUMP_SEQ=1 HD_EXIT_AFTER=610 \
  HD_DUMP_DIR="$DUMPS" $EXTRA \
  timeout -k 5 600 "$BIN" \
  --config="$INI" --path=game --boot-param=14 comi \
  > "$LOG" 2>&1 &
PID=$!

exec 9>"$FIFO" || exit 1
exec 9>&-

wait "$PID" 2>/dev/null
rc=$?
echo "run=$RUN rc=$rc"
echo "state_lines=$(wc -l < "$STATE" 2>/dev/null || echo 0)"
echo "dumps_h=$(ls "$DUMPS"/h*.ppm 2>/dev/null | wc -l) dumps_r=$(ls "$DUMPS"/r*.ppm 2>/dev/null | wc -l)"
grep -a 'hdgeom' "$STATE" 2>/dev/null | tail -3 || true
head -3 "$DUMPS/cam.txt" 2>/dev/null || true
