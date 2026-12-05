#!/usr/bin/env bash
# Issue #47f2: gleicher Lauf wie BEFUND_47e (FIFO room 9 nach F=60, room 14 nach F=90),
# aber Bilddump erst ab ~F=150. HD_DUMP_SEQ ab Beginn haette den Lauf ab F=14
# verlangsamt; dadurch traf der Raum-14-Wiedereintritt eine andere Spielzeit und die
# Huhn-Kostueme wurden anderen Akteur-Slots zugewiesen als in 47e. Mit Zeit-Takt und
# HD_CAPTURE_SKIP_MS bleibt der Lauf bis zum Randfall ungebremst.
set -u
LANE=/opt/data/worktrees/comi-b
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
SAVE=$LANE/reports/konform/issue47/run_save47/saves/comi.s14

RUN=${RUN:-$LANE/reports/konform/issue47f/run_match}
ROOM9_F=${ROOM9_F:-60}
ROOM14_F=${ROOM14_F:-90}
FIFO=$RUN/jev_cmd.fifo
LOG=$RUN/run.log
STATE=$RUN/hd_state.log
DUMPS=/opt/data/projects/comi-hd/work/dumps/hd_seq

if [ -d "$DUMPS" ] && [ -n "$(ls -A "$DUMPS" 2>/dev/null)" ]; then
  ARCHIV="/opt/data/projects/comi-hd/work/dumps/hd_seq_archiv_47f2_$(date +%H%M%S)"
  mv "$DUMPS" "$ARCHIV"
  echo "archived_previous_dumps=$ARCHIV"
fi
mkdir -p "$DUMPS"

mkdir -p "$RUN/saves"
ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
cp -f "$SAVE" "$RUN/saves/comi.s14"
rm -f "$LOG" "$STATE" "$FIFO"
mkfifo "$FIFO"

cd "$RUN" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" \
  HD_LOAD_SLOT=14 HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 \
  HD_CAPTURE_ROOM=14 HD_CAPTURE_INV=1 HD_EXIT_AFTER=200 HD_DUMP_SEQ=1 \
  HD_CAPTURE_TIME=1 HD_CAPTURE_MS=10 HD_CAPTURE_SKIP_MS=640 \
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
wait_frame "$ROOM9_F"  && printf 'room 9\n'  >&9
wait_frame "$ROOM14_F" && printf 'room 14\n' >&9
exec 9>&-

wait "$PID" 2>/dev/null
rc=$?
echo "run=47f2 rc=$rc exit=200"
echo "state_lines=$(wc -l < "$STATE" 2>/dev/null || echo 0)"
echo "state_bytes=$(wc -c < "$STATE" 2>/dev/null || echo 0)"
echo "dump_shots=$(ls "$DUMPS"/h*.ppm 2>/dev/null | wc -l)"
