#!/usr/bin/env bash
# Issue #41 (huhn41, Melder-Szenario): frische HD_DUMP_SEQ-Bildfolge Raum 14 auf dem
# Melder-Spielstand (wie #47u), Huhn in h und r im selben Fenster (hdWindowLeft).
# Szenario wie reports/konform/issue47u/run_ab.sh: Save comi.s14 (Raum 9),
# FIFO `room 9` nach F=60, `room 14` nach F=90, Ende F=200.
# Zusaetzlich HD_DUMP_SEQ=1 + HD_DUMP_DIR (eigener Ordner, kein globaler hd_seq).
#
# Aufruf: bash run_melder41.sh <laufname> [HD_LAYER_MODEL=1]
#   bash reports/konform/issue41/huhn41/run_melder41.sh melder_aus
#   bash reports/konform/issue41/huhn41/run_melder41.sh melder_an HD_LAYER_MODEL=1
# Ergebnis: _measure_archive/huhn41/<laufname>/{dumps,cam.txt,frames.txt,hd_state.log,run.log,params.txt}
set -u
NAME=${1:?Laufname fehlt, z.B. melder_aus}
EXTRA=${2:-}
LANE=/opt/data/worktrees/comi-b
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
SAVE=$LANE/reports/konform/issue47/run_save47/saves/comi.s14
RUN=$LANE/_measure_archive/huhn41/$NAME
DUMPS=$RUN/dumps
FIFO=$RUN/jev_cmd_huhn41.fifo
LOG=$RUN/run.log
STATE=$RUN/hd_state.log

if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
mkdir -p "$DUMPS" "$RUN/saves"
ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
cp -f "$SAVE" "$RUN/saves/comi.s14"
rm -f "$LOG" "$STATE" "$FIFO" "$DUMPS"/h*.ppm "$DUMPS"/r*.ppm "$DUMPS"/cam.txt "$DUMPS"/frames.txt
mkfifo "$FIFO"
{
  echo "name=$NAME extra=$EXTRA"
  echo "bin=$BIN"
  echo "save=$SAVE szenario=47u room9@F60 room14@F90 exit200"
  echo "cmd=$BIN --config=$INI --savepath=$RUN/saves --path=game --boot-param=9 comi"
  echo "env=HD_LOAD_SLOT=14 HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 HD_SPY=1 HD_CAPTURE_ROOM=14 HD_CAPTURE_INV=1 HD_EXIT_AFTER=200 HD_DUMP_SEQ=1 HD_DUMP_DIR=$DUMPS $EXTRA"
} > "$RUN/params.txt"

cd "$RUN" || exit 1
env DISPLAY=:99 JEV_CMD_FIFO="$FIFO" \
  HD_LOAD_SLOT=14 HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 HD_SPY=1 \
  HD_CAPTURE_ROOM=14 HD_CAPTURE_INV=1 HD_EXIT_AFTER=200 \
  HD_DUMP_SEQ=1 HD_DUMP_DIR="$DUMPS" $EXTRA \
  timeout -k 5 420 "$BIN" \
  --config="$INI" --savepath="$RUN/saves" --path=game --boot-param=9 comi \
  > "$LOG" 2>&1 &
PID=$!

cur_frame() {
  local f
  f=$(grep -aoE '^F=[0-9]+' "$STATE" 2>/dev/null | tail -1 | cut -d= -f2)
  echo "${f:-0}"
}
wait_frame() {
  local target=$1
  while kill -0 "$PID" 2>/dev/null; do
    if [ "$(cur_frame)" -ge "$target" ]; then return 0; exit 0; fi
    sleep 0.05
  done
  return 1
}

exec 9>"$FIFO" || exit 1
wait_frame 60 && printf 'room 9\n' >&9
wait_frame 90 && printf 'room 14\n' >&9
exec 9>&-

wait "$PID" 2>/dev/null
rc=$?
echo "run=$RUN rc=$rc"
echo "state_lines=$(wc -l < "$STATE" 2>/dev/null || echo 0)"
echo "dumps_h=$(ls "$DUMPS"/h*.ppm 2>/dev/null | wc -l) dumps_r=$(ls "$DUMPS"/r*.ppm 2>/dev/null | wc -l)"
grep -a 'ROOM CHANGE' "$STATE" 2>/dev/null || true
grep -a 'hdgeom' "$STATE" 2>/dev/null | tail -2 || true
head -3 "$DUMPS/cam.txt" 2>/dev/null || true
