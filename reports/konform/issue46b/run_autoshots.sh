#!/usr/bin/env bash
# Normalweg + vorhandener HD_AUTO_SHOTS-Pfad: Spielstand slot 0 per FIFO laden,
# Inventar ueber den Engine-Schalter schliessen, HD-Komposit und 8-Bit-Referenz je Frame.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue46b/run_autoshots
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
SLOT=${1:-0}
mkdir -p "$RUN"
ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
rm -f "$FIFO"; mkfifo "$FIFO"
rm -f "$RUN/run.log" "$RUN/hd_state.log"
cd "$RUN" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_AUTO_SHOTS=1 HD_CAPTURE_ROOM=25 \
  HD_EXIT_AFTER=320 HD_TRACE_ARM=1 \
  timeout -k 5 90 "$BIN" --config="$INI" --path=game comi > run.log 2>&1 &
PID=$!
sleep 2
exec 9>"$FIFO"
sleep 3
printf 'load %s\n' "$SLOT" >&9
sleep 5
printf 'inv close\n' >&9
sleep 20
exec 9>&-
wait $PID 2>/dev/null; echo "rc=$?"
