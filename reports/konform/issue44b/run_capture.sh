#!/usr/bin/env bash
# Issue 44b: Melder-Spielstand Slot 13 laden, Raum 16, HD- und 8-Bit-Frames dumpen.
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue44b/run
DUMPS=/opt/data/projects/comi-hd/work/dumps/hd_seq
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=$LANE/issue44.ini
FIFO=$RUN/jev_cmd.fifo
STATE=$RUN/hd_state.log
LOG=$RUN/run.log

if [ -d "$DUMPS" ] && [ -n "$(ls -A "$DUMPS" 2>/dev/null)" ]; then
  ARCH="/opt/data/projects/comi-hd/work/dumps/hd_seq_archiv_44b_$(date +%H%M%S)"
  mv "$DUMPS" "$ARCH"; echo "archived_previous_dumps=$ARCH"
fi
mkdir -p "$DUMPS"
ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
rm -f "$STATE" "$LOG" "$FIFO"
mkfifo "$FIFO"

cd "$RUN" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" \
  HD_CAPTURE_ROOM=16 HD_CAPTURE_INV=1 HD_TRACE_DRAW=1 HD_TRACE_ARM=1 \
  HD_DUMP_SEQ=1 HD_DUMP_DIR="$DUMPS" HD_EXIT_AFTER=360 \
  timeout -k 5 360 "$BIN" \
  --config="$INI" --savepath="$LANE/saves-issue44" --path=game --boot-param=16 comi \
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
wait_frame 40 && printf 'inv close\n' >&9
wait_frame 55 && printf 'load 13\n' >&9
exec 9>&-

wait "$PID" 2>/dev/null
rc=$?
echo "run=44b rc=$rc"
echo "state_lines=$(wc -l < "$STATE" 2>/dev/null || echo 0)"
echo "dump_h=$(ls "$DUMPS"/h*.ppm 2>/dev/null | wc -l) dump_r=$(ls "$DUMPS"/r*.ppm 2>/dev/null | wc -l)"
grep -a "JEV HARNESS: LOAD\|LOAD slot\|hd_trace: HD_LOAD\|HD_EXIT_AFTER" "$LOG" "$STATE" 2>/dev/null | tail -10
