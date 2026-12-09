#!/usr/bin/env bash
# Issue #47u: A/B-Lauf auf dem Melder-Savegame. Gleiches Szenario wie #47e/#47f:
# save comi.s14 (Raum 9), FIFO `room 9` nach F=60, `room 14` nach F=90, Ende F=200.
set -u
LANE=/opt/data/worktrees/comi-b
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
SAVE=$LANE/reports/konform/issue47/run_save47/saves/comi.s14
DUMPS=/opt/data/projects/comi-hd/work/dumps/hd_seq
PROBE=/opt/data/projects/comi-hd/work/dumps/hd_actor_probe.log
RUN=${RUN:-$LANE/reports/konform/issue47u/run_ohne}
GATE=${GATE:-0}
FIFO=$RUN/jev_cmd.fifo
LOG=$RUN/run.log
STATE=$RUN/hd_state.log

if [ -d "$DUMPS" ] && [ -n "$(ls -A "$DUMPS" 2>/dev/null)" ]; then
  ARCHIV="/opt/data/projects/comi-hd/work/dumps/hd_seq_archiv_47u_$(date +%H%M%S)"
  mv "$DUMPS" "$ARCHIV"
  echo "archived_previous_dumps=$ARCHIV"
fi
mkdir -p "$DUMPS" "$RUN/saves"
if [ -f "$PROBE" ]; then mv "$PROBE" "$RUN/hd_actor_probe_vorher.log"; fi

ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
cp -f "$SAVE" "$RUN/saves/comi.s14"
rm -f "$LOG" "$STATE" "$FIFO"
mkfifo "$FIFO"

cd "$RUN" || exit 1
if [ "$GATE" = "1" ]; then GATE_ENV="HD_ACTOR_ROOM_GATE=1"; else GATE_ENV=""; fi
env DISPLAY=:99 JEV_CMD_FIFO="$FIFO" \
  HD_LOAD_SLOT=14 HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 HD_SPY=1 \
  HD_CAPTURE_ROOM=14 HD_CAPTURE_INV=1 HD_EXIT_AFTER=200 \
  $GATE_ENV \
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
    if [ "$(cur_frame)" -ge "$target" ]; then return 0; fi
    sleep 0.05
  done
  return 1
}

exec 9>"$FIFO" || exit 1
wait_frame 60  && printf 'room 9\n'  >&9
wait_frame 90  && printf 'room 14\n' >&9
exec 9>&-

wait "$PID" 2>/dev/null
rc=$?
[ -f "$PROBE" ] && cp -f "$PROBE" "$RUN/hd_actor_probe.log"
echo "run=$RUN gate=$GATE rc=$rc"
echo "state_lines=$(wc -l < "$STATE" 2>/dev/null || echo 0)"
echo "probe_lines=$(wc -l < "$RUN/hd_actor_probe.log" 2>/dev/null || echo 0)"
grep -a "ROOM CHANGE" "$STATE" || true
