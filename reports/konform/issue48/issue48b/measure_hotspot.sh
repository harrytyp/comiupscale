#!/usr/bin/env bash
# Issue 48b: Cursor ueber Hotspot vs daneben, ein Engine-Lauf.
# Aufruf: measure_hotspot.sh <tag> [extra env assignments...]
set -u
LANE=/opt/data/worktrees/comi-b
TAG=$1; shift || true
OUT=$LANE/reports/konform/issue48/issue48b
FIFO=/opt/data/tmp/jev_cmd_b48b.fifo
mkdir -p "$OUT"
rm -f "$FIFO"; mkfifo "$FIFO"
if [ -f "$LANE/run/hd_state.log" ]; then
  mv "$LANE/run/hd_state.log" "$OUT/hd_state_alt_${TAG}_$(date +%s).log"
fi
(
  sleep 9
  echo 'inv close' > "$FIFO"
  sleep 4
  for pos in "260 70" "300 90" "340 70" "20 80" "20 100" "20 140"; do
    echo "gmove $pos" > "$FIFO"
    sleep 2.2
  done
  sleep 2
) &
WRITER=$!
cd "$LANE/run" || exit 1
env DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_TRACE_CURSOR_RGB=1 HD_CAPTURE_ROOM=9 \
  HD_EXIT_AFTER=900 "$@" \
  timeout -k 5 150 "$LANE/scummvm/fork/build-x11/scummvm" \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game \
  --boot-param=9 comi > "$OUT/${TAG}_run.log" 2>&1
echo "rc=$?" > "$OUT/${TAG}_rc.txt"
wait $WRITER 2>/dev/null
if [ -f "$LANE/run/hd_state.log" ]; then mv "$LANE/run/hd_state.log" "$OUT/${TAG}_hd_state.log"; fi
cat "$OUT/${TAG}_rc.txt"
grep -c CURSOR_TRACE "$OUT/${TAG}_hd_state.log" 2>/dev/null || true
grep -o 'CURSOR_SET img=[0-9]* room=[0-9-]* idx=[0-9]* mouse=([0-9,]*)' "$OUT/${TAG}_hd_state.log" 2>/dev/null | tail -12
