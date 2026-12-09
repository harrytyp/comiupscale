#!/usr/bin/env bash
# Issue #41w: sichtbare Aufnahme Raum 14 mit Hennen im Bild (Kamera nach rechts).
# Startet den Fork ueber --boot-param=14, klickt wiederholt an den rechten Rand,
# damit Guybrush nach rechts laeuft und die Kamera dem Baum mit den Hennen folgt.
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue41w/run
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
DUMPS=/opt/data/projects/comi-hd/work/dumps/hd_seq
FIFO=$RUN/jev_cmd_b41w.fifo
LOG=$RUN/run.log
STATE=$RUN/hd_state.log

if [ -d "$DUMPS" ] && [ -n "$(ls -A "$DUMPS" 2>/dev/null)" ]; then
  ARCHIV="/opt/data/projects/comi-hd/work/dumps/hd_seq_archiv_b41w_$(date +%H%M%S)"
  mv "$DUMPS" "$ARCHIV"
  echo "archived_previous_dumps=$ARCHIV"
fi
mkdir -p "$DUMPS" "$RUN"
ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
rm -f "$LOG" "$STATE" "$FIFO"
mkfifo "$FIFO"

cd "$RUN" || exit 1
env DISPLAY=:99 JEV_CMD_FIFO="$FIFO" \
  HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 HD_SPY=1 \
  HD_CAPTURE_ROOM=14 HD_DUMP_SEQ=1 HD_EXIT_AFTER=400 \
  timeout -k 5 300 "$BIN" \
  --config="$INI" --path=game --boot-param=14 comi \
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
# Kamerafahrt: wiederholte Klicks auf begehbaren Boden am rechten Rand.
# Ein Kommando pro Frame; die Klicks stehen in der Warteschlange.
wait_frame 20 || true
for i in $(seq 1 60); do
  printf 'click 610 350\n' >&9
done
wait_frame 190 || true
for i in $(seq 1 50); do
  printf 'click 600 360\n' >&9
done
exec 9>&-

wait "$PID" 2>/dev/null
rc=$?
echo "run=$RUN rc=$rc"
echo "state_lines=$(wc -l < "$STATE" 2>/dev/null || echo 0)"
echo "dumps=$(ls "$DUMPS"/h*.ppm 2>/dev/null | wc -l)"
grep -a 'hdgeom' "$STATE" | tail -5
