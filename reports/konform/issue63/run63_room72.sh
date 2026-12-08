#!/usr/bin/env bash
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue63/run72
DUMPS=$RUN/dumps
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$DUMPS"
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt; mkfifo "$FIFO"
pgrep -x scummvm >/dev/null && { echo "scummvm laeuft"; exit 1; }
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_ACTORS=1 HD_TRACE_DRAW=1 \
  HD_TRACE_LIMBS=1 HD_CAPTURE_ROOM=72 HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 \
  HD_DUMP_DIR="$DUMPS" HD_EXIT_AFTER=1000000 \
  timeout -k 5 160 "$BIN" --config="$INI" --path="$LANE/run/game" --boot-param=72 comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 8; exec 9<>"$FIFO" || exit 1; sleep 5
send(){ printf '%s\n\n' "$1" >&9; }
lastidx(){ D=$(ls "$DUMPS"/h*.ppm 2>/dev/null | sort | tail -1); [ -n "$D" ] && basename "$D" .ppm | sed 's/^h//' || echo ""; }
mark(){ printf '%-10s idx=%s\n' "$1" "$(lastidx)" | tee -a summary.txt; }
sleep 2; send dump; sleep 2; mark baseline
for i in $(seq 1 8); do sleep 3; send dump; mark "f$i"; done
echo "RESULT idx_end=$(lastidx)" | tee -a summary.txt
