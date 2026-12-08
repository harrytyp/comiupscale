#!/usr/bin/env bash
set -u
DIR=/opt/data/worktrees/comi-b/reports/sicht/59/run_zunge
FIFO=/opt/data/worktrees/comi-b/jev_cmd_59.fifo
rm -f "$FIFO"; mkfifo "$FIFO"
cd "$DIR" || exit 1
ln -sfn /opt/data/local/comi-hd-repo/game game
ln -sfn /opt/data/local/comi-hd-repo/hd hd
rm -rf dumps; mkdir -p dumps
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_CAPTURE_ROOM=30 HD_DUMP_SEQ=1 \
  HD_DUMP_DIR="$DIR/dumps" HD_TRACE_SKIP=1 HD_EXIT_AFTER=2200 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game \
  --boot-param=30 comi > run.log 2>&1 &
PID=$!
exec 3>"$FIFO"
sleep 10
printf 'dump\n' >&3
for v in 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
  printf 'entry 711 %s\n' "$v" >&3
done
for v in 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
  printf 'entry 710 %s\n' "$v" >&3
done
sleep 4
printf 'dump\n' >&3
sleep 3
exec 3>&-
wait $PID; echo "RC=$?"
