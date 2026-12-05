#!/usr/bin/env bash
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue53/run_click
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
rm -f "$FIFO"; mkfifo "$FIFO"
rm -f "$RUN/dumps"/*.ppm "$RUN/dumps"/cam.txt "$RUN/dumps"/frames.txt "$RUN/hd_state.log" "$RUN/run.log"
cd "$RUN" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_SKIP=1 \
  HD_LOAD_SLOT=4 HD_CAPTURE_ROOM=9 HD_DUMP_SEQ=1 HD_CAPTURE_INV=1 \
  HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=5 HD_DUMP_DIR="$RUN/dumps" \
  HD_EXIT_AFTER=5000 timeout -k 5 85 "$BIN" --config="$INI" --path=game comi > run.log 2>&1 &
PID=$!
sleep 4
exec 9>"$FIFO" || exit 1
sleep 7
printf 'dump\n' >&9
sleep 2
printf 'rclick 320 240\n' >&9
sleep 5
printf 'dump\n' >&9
sleep 2
printf 'rclick 320 460\n' >&9
sleep 5
printf 'dump\n' >&9
sleep 2
printf 'click 320 460\n' >&9
sleep 5
printf 'dump\n' >&9
sleep 3
exec 9>&-
kill $PID 2>/dev/null; wait $PID 2>/dev/null; echo "rc=$?"
echo "frames=$(ls "$RUN"/dumps/h*.ppm 2>/dev/null | wc -l)"
