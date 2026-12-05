#!/usr/bin/env bash
# Issue 50: Raum 25 -> Buchraum 92 (room 92) -> Slot 0 (Raum 25) laden.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue50/run_bookload
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN"
ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
rm -f "$FIFO"; mkfifo "$FIFO"
rm -f "$RUN/hd_state.log" "$RUN/run.log"
cd "$RUN" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_TRACE_ARM=1 HD_EXIT_AFTER=180 \
  timeout -k 5 100 "$BIN" --config="$INI" --path=game --boot-param=25 comi > run.log 2>&1 &
PID=$!
sleep 2
exec 9>"$FIFO"
sleep 5
printf 'room 92\n' >&9
sleep 4
printf 'load 0\n' >&9
sleep 4
printf 'dump\n' >&9
sleep 1
exec 9>&-
wait $PID 2>/dev/null; echo "rc=$?"
