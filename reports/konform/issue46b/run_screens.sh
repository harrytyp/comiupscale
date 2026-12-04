#!/usr/bin/env bash
# Sichtpruefung Normalweg: Spielstand slot 0 per FIFO laden, Bildschirm aufnehmen.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue46b/run_screens
OUT=$LANE/reports/konform/issue46b/screens
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
SLOT=${1:-0}
mkdir -p "$RUN" "$OUT"
ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
rm -f "$FIFO"; mkfifo "$FIFO"
rm -f "$RUN/run.log" "$RUN/hd_state.log"
cd "$RUN" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_CAPTURE_ROOM=25 HD_TRACE_ARM=1 \
  timeout -k 5 60 "$BIN" --config="$INI" --path=game comi > run.log 2>&1 &
PID=$!
sleep 2
exec 9>"$FIFO"
sleep 3
printf 'load %s\n' "$SLOT" >&9
sleep 3
for i in 1 2 3; do
  DISPLAY=:99 ffmpeg -y -loglevel error -f x11grab -video_size 2560x1920 -i :99 -frames:v 1 "$OUT/s$i.png"
  sleep 2
done
printf 'inv close\n' >&9
sleep 3
for i in 4 5 6; do
  DISPLAY=:99 ffmpeg -y -loglevel error -f x11grab -video_size 2560x1920 -i :99 -frames:v 1 "$OUT/s$i.png"
  sleep 2
done
exec 9>&-
kill -9 "$PID" 2>/dev/null; wait "$PID" 2>/dev/null
echo done
