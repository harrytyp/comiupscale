#!/usr/bin/env bash
# Issue 50b: in Raum 25 booten, dann Slot 13 (Raum 16) per FIFO laden.
# Aufruf: run_once.sh <label>
set -u
LABEL=${1:?label}
LANE=/opt/data/worktrees/comi-b
OUT=$LANE/reports/konform/issue50b/run_$LABEL
DUMPS=/opt/data/projects/comi-hd/work/dumps/hd_seq
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=$LANE/issue44.ini
FIFO=$OUT/jev_cmd.fifo
STATE=$OUT/hd_state.log
LOG=$OUT/run.log

mkdir -p "$OUT"
ln -sfn /opt/data/local/comi-hd-repo/game "$OUT/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$OUT/hd"
if [ -d "$DUMPS" ] && [ -n "$(ls -A "$DUMPS" 2>/dev/null)" ]; then
  A="/opt/data/projects/comi-hd/work/dumps/hd_seq_archiv_b50_${LABEL}_$(date +%H%M%S)"
  mv "$DUMPS" "$A"; echo "archived_previous_dumps=$A" | tee -a "$LOG"
fi
mkdir -p "$DUMPS"
rm -f "$FIFO" "$STATE"; mkfifo "$FIFO"

cd "$OUT" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" \
  HD_TRACE_DRAW=1 HD_TRACE_ARM=1 HD_CAPTURE_ROOM=0 HD_CAPTURE_INV=1 HD_DUMP_SEQ=1 HD_EXIT_AFTER=400 \
  timeout -k 5 300 "$BIN" \
  --config="$INI" --savepath="$LANE/saves-issue44" --path=game --boot-param=25 comi \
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
    if [ "$(cur_frame)" -ge "$target" ]; then return 0; fi
    sleep 0.05
  done
  return 1
}

exec 9>"$FIFO" || exit 1
if wait_frame 50; then printf 'load 13\n' >&9; echo "load13_at_F=$(cur_frame)" | tee -a "$LOG"; else echo "no_frame50" | tee -a "$LOG"; fi
exec 9>&-
wait "$PID" 2>/dev/null; rc=$?
echo "run=$LABEL rc=$rc" | tee -a "$LOG"
echo "dump_h=$(ls "$DUMPS"/h*.ppm 2>/dev/null | wc -l) dump_r=$(ls "$DUMPS"/r*.ppm 2>/dev/null | wc -l)" | tee -a "$LOG"
grep -a "JEV HARNESS: LOAD\|LOAD slot\|HD_EXIT_AFTER\|ROOM CHANGE" "$LOG" | tail -10
cp -a "$DUMPS"/h*.ppm "$DUMPS"/r*.ppm "$DUMPS"/frames.txt "$DUMPS"/cam.txt "$OUT"/ 2>/dev/null
