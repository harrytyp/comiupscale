#!/usr/bin/env bash
# Issue #53c: Taste i -> checkExecVerbs -> runInputScript (env-gated INVKEY-Logs).
# Aufruf: run_53c.sh <slot> <room>
set -u
LANE=/opt/data/worktrees/comi-c
SLOT=${1:?slot fehlt}
ROOM=${2:?room fehlt}
RUN=$LANE/reports/konform/issue53/run_53c_slot$SLOT
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
rm -f "$FIFO"; mkfifo "$FIFO"
# Alte Dumps/Logs nicht loeschen, sondern in ein Archiv verschieben.
if ls "$RUN"/dumps/*.ppm >/dev/null 2>&1 || [ -f "$RUN/hd_state.log" ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S)
  mkdir -p "$ARCH"
  mv "$RUN"/dumps/*.ppm "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/dumps/cam.txt "$RUN"/dumps/frames.txt "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/hd_state.log "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/run.log "$ARCH"/ 2>/dev/null || true
fi
cd "$RUN" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_SKIP=1 HD_TRACE_INVKEY=1 \
  HD_LOAD_SLOT="$SLOT" HD_CAPTURE_ROOM="$ROOM" HD_DUMP_SEQ=1 HD_CAPTURE_INV=1 \
  HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=5 HD_DUMP_DIR="$RUN/dumps" \
  HD_EXIT_AFTER=5000 timeout -k 5 80 "$BIN" --config="$INI" --path=/opt/data/local/comi-hd-repo/release/linux/game comi > run.log 2>&1 &
PID=$!
sleep 4
exec 9<>"$FIFO" || exit 1
sleep 8
printf 'dump\n' >&9
sleep 2
printf 'keyh i\n' >&9
sleep 2
printf 'key i\n' >&9
sleep 6
printf 'dump\n' >&9
sleep 2
printf 'click 320 470\n' >&9
sleep 5
printf 'dump\n' >&9
sleep 3
exec 9>&-
kill $PID 2>/dev/null; wait $PID 2>/dev/null; echo "rc=$?"
echo "frames=$(ls "$RUN"/dumps/h*.ppm 2>/dev/null | wc -l)"
