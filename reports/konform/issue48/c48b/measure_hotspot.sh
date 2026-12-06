#!/usr/bin/env bash
# Issue 48b (Lane c48b): Cursor ueber Hotspot vs. daneben, ein Engine-Lauf.
# Aufruf: measure_hotspot.sh <tag> <x> <y> [extra env assignments...]
set -u
LANE=/opt/data/worktrees/comi-c
TAG=$1; X=$2; Y=$3; shift 3 || true
OUT=$LANE/reports/konform/issue48/c48b/proof/$TAG
DUMP=/opt/data/projects/comi-hd/work/dumps/hd_seq
FIFO=/opt/data/tmp/jev_cmd_c48b.fifo
mkdir -p "$OUT"
# alten Dumpbestand verschieben, nicht loeschen
if [ -d "$DUMP" ] && [ -n "$(ls -A "$DUMP" 2>/dev/null)" ]; then
  mv "$DUMP" "$OUT/hd_seq_alt_$(date +%s)"
fi
mkdir -p "$DUMP"
if [ -f "$LANE/run/hd_state.log" ]; then
  mv "$LANE/run/hd_state.log" "$OUT/hd_state_alt_$(date +%s).log"
fi
# leeres Zielverzeichnis aus einem frueheren Lauf verschieben, nicht loeschen
if [ -e "$OUT/hd_seq" ]; then
  mv "$OUT/hd_seq" "$OUT/hd_seq_leer_$(date +%s)"
fi
rm -f "$FIFO"; mkfifo "$FIFO"
(
  sleep 8
  echo 'inv close' > "$FIFO"
  sleep 3
  for i in $(seq 1 20); do
    echo "gmove $X $Y" > "$FIFO"
    sleep 2
  done
  sleep 3
) &
WRITER=$!
cd "$LANE/run" || exit 1
env DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_TRACE_CURSOR_RGB=1 HD_CAPTURE_ROOM=9 \
  HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=3 HD_EXIT_AFTER=900 "$@" \
  timeout -k 5 150 "$LANE/scummvm/fork/build-x11/scummvm" \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game \
  --boot-param=9 comi > "$OUT/run.log" 2>&1
echo "rc=$?" > "$OUT/rc.txt"
wait $WRITER 2>/dev/null
if [ -f "$LANE/run/hd_state.log" ]; then mv "$LANE/run/hd_state.log" "$OUT/hd_state.log"; fi
if [ -d "$DUMP" ]; then mv "$DUMP" "$OUT/hd_seq"; fi
cat "$OUT/rc.txt"
ls "$OUT/hd_seq"/h*.ppm 2>/dev/null | wc -l
grep -o 'CURSOR_SET img=[0-9]* room=[0-9-]* idx=[0-9]* mouse=([0-9,]*)' "$OUT/hd_state.log" 2>/dev/null | tail -8
grep -o 'CURSOR_TRACE obj=[0-9]* state=[0-9-]* pack=[0-9-]* img=[0-9]* hd=[0-9]*' "$OUT/hd_state.log" 2>/dev/null | sort | uniq -c
