#!/usr/bin/env bash
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue63/run63
DUMPS=$RUN/dumps
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$DUMPS"
if ls "$DUMPS"/*.ppm >/dev/null 2>&1; then ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"; mv "$DUMPS"/*.ppm "$DUMPS"/cam.txt "$DUMPS"/frames.txt "$ARCH"/ 2>/dev/null || true; fi
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt; mkfifo "$FIFO"
pgrep -x scummvm >/dev/null && { echo "scummvm laeuft"; exit 1; }
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_ACTORS=1 HD_TRACE_DRAW=1 \
  HD_TRACE_LIMBS=1 HD_CAPTURE_ROOM=30 HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 \
  HD_DUMP_DIR="$DUMPS" HD_EXIT_AFTER=1000000 \
  timeout -k 5 200 "$BIN" --config="$INI" --path="$LANE/run/game" --boot-param=30 comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 8; exec 9<>"$FIFO" || exit 1; sleep 5
send(){ printf '%s\n\n' "$1" >&9; }
lastidx(){ D=$(ls "$DUMPS"/h*.ppm 2>/dev/null | sort | tail -1); [ -n "$D" ] && basename "$D" .ppm | sed 's/^h//' || echo ""; }
lastwhere(){ grep -a 'JEV OBJSTATE: obj=707' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*where=\([0-9]*\).*/\1/p'; }
lastsay(){ grep -a 'JEV SAY' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*charset=1 //p'; }
mark(){ printf '%-14s idx=%s where=%s say=%s\n' "$1" "$(lastidx)" "$(lastwhere)" "$(lastsay)" | tee -a summary.txt; }
sleep 2; send dump; sleep 2; mark baseline
send "useobj 707 7"; sleep 3; send dump; sleep 1; mark use7a
for i in $(seq 1 10); do sleep 3; send dump; mark "use7_$i"; [ "$(lastwhere)" = "4" ] && break; done
for i in $(seq 1 8); do sleep 3; send dump; mark "scene$i"; done
echo "RESULT idx_end=$(lastidx) where=$(lastwhere)" | tee -a summary.txt
