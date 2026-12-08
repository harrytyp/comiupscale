#!/usr/bin/env bash
set -u
DIR=/opt/data/worktrees/comi-b/reports/sicht/59/run_zunge
FIFO=/opt/data/worktrees/comi-b/jev_cmd_59.fifo
rm -f "$FIFO"; mkfifo "$FIFO"
cd "$DIR" || exit 1
ln -sfn /opt/data/local/comi-hd-repo/game game
ln -sfn /opt/data/local/comi-hd-repo/hd hd
rm -rf dumps3; mkdir -p dumps3
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_CAPTURE_ROOM=30 HD_DUMP_SEQ=1 \
  HD_DUMP_DIR="$DIR/dumps3" HD_TRACE_SKIP=1 HD_EXIT_AFTER=560 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game \
  --boot-param=30 comi > run3.log 2>&1 &
PID=$!
exec 3>"$FIFO"
sleep 12
printf 'walk 250 320\n' >&3
sleep 6
printf 'dump\n' >&3
sleep 1
printf 'useobj 710 6\n' >&3
sleep 5
printf 'dump\n' >&3
sleep 1
printf 'useobj 710 7\n' >&3
sleep 5
printf 'dump\n' >&3
sleep 1
printf 'useobj 710 8\n' >&3
sleep 5
printf 'dump\n' >&3
sleep 3
exec 3>&-
wait $PID; echo "RC=$?"
