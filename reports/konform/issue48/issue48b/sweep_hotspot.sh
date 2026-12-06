#!/usr/bin/env bash
set -u
LANE=/opt/data/worktrees/comi-b
OUT=$LANE/reports/konform/issue48/issue48b
FIFO=/opt/data/tmp/jev_cmd_b48b.fifo
mkdir -p "$OUT"
rm -f "$FIFO"; mkfifo "$FIFO"
# stale log wegraeumen (nicht loeschen): verschieben
if [ -f "$LANE/run/hd_state.log" ]; then mv "$LANE/run/hd_state.log" "$OUT/hd_state_alt_$(date +%s).log"; fi
(
  sleep 8
  echo 'inv close' > "$FIFO"
  sleep 6
  for y in 20 40 60 80 100 120 140 160 180; do
    for x in 20 40 60 80 100 120 140 160 180 200 220 240 260 280 300; do
      echo "gmove $x $y" > "$FIFO"
      sleep 0.22
    done
  done
  sleep 2
) &
WRITER=$!
cd "$LANE/run" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_TRACE_CURSOR=1 HD_CAPTURE_ROOM=9 HD_EXIT_AFTER=4000 \
  timeout -k 5 120 "$LANE/scummvm/fork/build-x11/scummvm" \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game \
  --boot-param=9 comi > "$OUT/sweep_run.log" 2>&1
echo "rc=$?" > "$OUT/sweep_rc.txt"
wait $WRITER 2>/dev/null
if [ -f "$LANE/run/hd_state.log" ]; then mv "$LANE/run/hd_state.log" "$OUT/sweep_hd_state.log"; fi
cat "$OUT/sweep_rc.txt"
wc -l "$OUT/sweep_hd_state.log" 2>/dev/null
grep -c CURSOR_SET "$OUT/sweep_hd_state.log" 2>/dev/null
grep -o 'CURSOR_SET img=[0-9]* room=[0-9-]* idx=[0-9]*' "$OUT/sweep_hd_state.log" | sort | uniq -c | sort -rn | head -20
