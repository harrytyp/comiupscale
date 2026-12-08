#!/usr/bin/env bash
# Issue #60: Raumwechsel 30 -> 29 -> 30, HD-Bildfolge und 8-Bit-Referenz je Frame.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue60/run_switch1
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
cd "$RUN" || exit 1
if ls dumps/*.ppm >/dev/null 2>&1 || [ -f hd_state.log ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"
  mv dumps/*.ppm "$ARCH"/ 2>/dev/null || true
  mv dumps/cam.txt dumps/frames.txt hd_state.log run.log "$ARCH"/ 2>/dev/null || true
fi
rm -f "$FIFO"; mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_SKIP=1 HD_TRACE_ARM=1 \
  HD_CAPTURE_ROOM=30 HD_DUMP_SEQ=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1 \
  HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 \
  timeout -k 5 200 "$BIN" --config="$INI" --path="$LANE/run/game" \
  --boot-param=30 comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 4
exec 9<>"$FIFO" || exit 1
send(){ printf '%s\n\n' "$1" >&9; }
cnt(){ grep -ac "$1" hd_state.log 2>/dev/null; }
sleep 8
echo "VOR t=$SECONDS shots=$(ls dumps/h*.ppm 2>/dev/null|wc -l) roomchange=$(cnt 'ROOM CHANGE')"
send "dump"; sleep 1
echo ">>> room 29"; send "room 29"; sleep 7
echo "NACH29 t=$SECONDS shots=$(ls dumps/h*.ppm 2>/dev/null|wc -l) roomchange=$(cnt 'ROOM CHANGE')"
send "dump"; sleep 1
echo ">>> room 30"; send "room 30"; sleep 7
echo "NACH30 t=$SECONDS shots=$(ls dumps/h*.ppm 2>/dev/null|wc -l) roomchange=$(cnt 'ROOM CHANGE')"
send "dump"; sleep 1
echo "rc-wait"; sleep 1
echo "frames=$(ls dumps/h*.ppm 2>/dev/null|wc -l)"
grep -aE 'ROOM CHANGE|JEV HARNESS: ROOM|hd_trace-arm: loaded' hd_state.log | tail -20
