#!/usr/bin/env bash
# Issue #60: Raumwechsel 30 -> 29, HD-Bildfolge je Frame (STEP=1), 8-Bit-Referenz je Frame.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue60/run_seq_step1
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
cd "$RUN" || exit 1
rm -f "$FIFO"; mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_ARM=1 \
  HD_CAPTURE_ROOM=30 HD_DUMP_SEQ=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1 \
  HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 \
  timeout -k 5 120 "$BIN" --config="$INI" --path="$LANE/run/game" \
  --boot-param=30 comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 4
exec 9<>"$FIFO" || exit 1
send(){ printf '%s\n\n' "$1" >&9; }
sleep 8
echo "VOR t=$SECONDS shots=$(ls dumps/h*.ppm 2>/dev/null|wc -l) frames=$(grep -aoE 'F=[0-9]+' run.log | tail -1)"
send "room 29"
sleep 8
echo "NACH t=$SECONDS shots=$(ls dumps/h*.ppm 2>/dev/null|wc -l) frames=$(grep -aoE 'F=[0-9]+' run.log | tail -1)"
sleep 1
echo "frames=$(ls dumps/h*.ppm 2>/dev/null|wc -l)"
grep -aE 'ROOM CHANGE' hd_state.log | tail -10
