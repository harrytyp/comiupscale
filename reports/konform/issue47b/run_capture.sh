#!/usr/bin/env bash
# Issue #47b: Raum 14 erstmals betreten (A) bzw. verlassen und zurueckkehren (B).
# Nutzt nur die vorhandenen Harness-Schalter (HD_TRACE_DRAW/HD_DUMP_SEQ/HD_LOAD_SLOT).
set -u
LANE=/opt/data/worktrees/comi-b
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
SAVE=$LANE/reports/konform/issue47/run_save47/saves/comi.s14

NAME=${1:?run name}
EXIT=${2:?exit after frames}
SCHEDULE=${3:-none}

RUN=$LANE/reports/konform/issue47b/$NAME
DUMPS=$RUN/dumps
FIFO=$RUN/jev_cmd.fifo
LOG=$RUN/run.log
STATE=$RUN/hd_state.log

mkdir -p "$DUMPS" "$RUN/saves"
ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
cp -f "$SAVE" "$RUN/saves/comi.s14"
rm -f "$LOG" "$STATE" "$FIFO"
mkfifo "$FIFO"

cd "$RUN" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" \
  HD_LOAD_SLOT=14 HD_TRACE_DRAW=1 HD_DUMP_SEQ=1 HD_DUMP_DIR="$DUMPS" \
  HD_CAPTURE_ROOM=14 HD_CAPTURE_INV=1 HD_EXIT_AFTER="$EXIT" \
  timeout -k 5 180 "$BIN" \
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
    if [ "$(cur_frame)" -ge "$target" ]; then
      return 0
    fi
    sleep 0.05
  done
  return 1
}

exec 9>"$FIFO" || exit 1
if [ "$SCHEDULE" = "return" ]; then
  wait_frame 60  && printf 'room 9\n'  >&9
  wait_frame 90  && printf 'room 14\n' >&9
fi
exec 9>&-

wait "$PID" 2>/dev/null
rc=$?
echo "run=$NAME rc=$rc exit=$EXIT schedule=$SCHEDULE"
echo "h=$(ls "$DUMPS"/h*.ppm 2>/dev/null | wc -l) r=$(ls "$DUMPS"/r*.ppm 2>/dev/null | wc -l)"
echo "state_lines=$(wc -l < "$STATE" 2>/dev/null || echo 0)"
