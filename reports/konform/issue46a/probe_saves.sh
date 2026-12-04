#!/usr/bin/env bash
set -u
RUN=/opt/data/worktrees/comi-b/reports/konform/issue46a/probe_saves
mkdir -p "$RUN"; cd "$RUN" || exit 1
ln -sfn /opt/data/local/comi-hd-repo/game game
ln -sfn /opt/data/local/comi-hd-repo/hd hd
FIFO=/opt/data/tmp/jev_cmd_comi-b_46probe.fifo
rm -f "$FIFO"; mkfifo "$FIFO"
rm -f hd_state.log run.log writer.log
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_EXIT_AFTER=20000 \
  timeout -k 5 120 /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game comi > run.log 2>&1 &
PID=$!
sleep 2
exec 9>"$FIFO"
sleep 5
for s in "$@"; do
  printf 'load %s\n' "$s" >&9
  sleep 3
  printf 'dump\n' >&9
  sleep 1
done
sleep 1; exec 9>&-
wait $PID 2>/dev/null; echo "rc=$?"
