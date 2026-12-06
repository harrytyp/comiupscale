#!/usr/bin/env bash
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue30b/regulaer44
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN"
ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
rm -f "$RUN/hd_state.log" "$RUN/run.log" "$RUN/writer.log" "$FIFO"
mkfifo "$FIFO"
cd "$RUN" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=14 \
  HD_EXIT_AFTER=420 HD_TRACE_ARM=1 HD_TRACE_INVBOARD=1 \
  timeout -k 5 90 "$BIN" --config="$INI" --path=game comi > run.log 2>&1 &
PID=$!
exec 3>"$FIFO"
sleep 9
printf 'room 44\n' >&3
printf 'WROTE room 44\n' > writer.log
sleep 12
exec 3>&-
wait $PID 2>/dev/null; echo "rc=$?"
