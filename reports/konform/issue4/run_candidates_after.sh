#!/bin/bash
set -u
BIN=/opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm
RUN=/opt/data/worktrees/comi-c/run
OUT=/opt/data/worktrees/comi-c/reports/konform/issue4
DUMP=/opt/data/projects/comi-hd/work/dumps
for R in "$@"; do
  FIFO=/opt/data/tmp/jev_cmd_comi-c.fifo
  rm -f "$FIFO"; mkfifo "$FIFO"
  D="$DUMP/c4_after_room$R"; mkdir -p "$D"
  echo "=== room $R ==="
  ( cd "$RUN" && timeout 90 env DISPLAY=:96 JEV_CMD_FIFO=$FIFO HD_CAPTURE_ROOM=$R HD_DUMP_STEPS=1 HD_DUMP_FULL=1 HD_TINT_8BIT=1 HD_SPY=1 HD_EXIT_AFTER=60 "$BIN" --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game --boot-param=$R comi > "$OUT/run_after_room$R.log" 2>&1 )
  echo "rc=$?"
  for s in 1_hintergrund 2_vordergrund 3_objekte 4_kostueme; do
    [ -f "$DUMP/hd_step_$s.ppm" ] && cp "$DUMP/hd_step_$s.ppm" "$D/"
  done
  [ -f "$DUMP/hd_ref.ppm" ] && cp "$DUMP/hd_ref.ppm" "$D/"
  cp "$RUN/hd_state.log" "$OUT/hd_state_after_room$R.log" 2>/dev/null
  /opt/data/local/comi-hd-repo/venv/bin/python "$OUT/measure_magenta.py" "$D" | tee "$OUT/messung_after_room$R.txt"
done
