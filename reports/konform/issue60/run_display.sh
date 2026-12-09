#!/usr/bin/env bash
# Issue #60: tatsaechlich dargestelltes Fenster waehrend 30 -> 29 -> 30 per ffmpeg aufnehmen.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue60/display
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
cd "$RUN" || exit 1
rm -f "$FIFO" run.log; mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_ARM=1 HD_EXIT_AFTER=1000000 \
  timeout -k 5 200 "$BIN" --config="$INI" --path="$LANE/run/game" \
  --boot-param=30 comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; pkill -f 'ffmpeg.*x11grab' 2>/dev/null || true; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 4
exec 9<>"$FIFO" || exit 1
send(){ printf '%s\n\n' "$1" >&9; }
sleep 7
# 10 s bei 30 fps verlustfrei
DISPLAY=:99 timeout -k 2 10 ffmpeg -hide_banner -loglevel error -y -f x11grab \
  -framerate 30 -video_size 2560x1920 -i :99 -c:v ffv1 "$RUN/cap.mkv" >ffmpeg.log 2>&1 &
FPID=$!
sleep 2
echo ">>> room 29"; send "room 29"
sleep 3
echo ">>> room 30"; send "room 30"
sleep 4
wait $FPID 2>/dev/null
echo "frames video=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$RUN/cap.mkv" 2>/dev/null)"
grep -aE 'ROOM CHANGE' hd_state.log | tail -6
