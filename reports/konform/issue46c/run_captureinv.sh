#!/usr/bin/env bash
# Issue 46c Zusatzlauf: wie run_normalweg.sh, aber HD_CAPTURE_INV=1, weil der
# Slot-0-Stand mit offenem Inventar zurueckkommt und HD_DUMP_SEQ sonst sperrt.
# Wie issue46b/run_normalweg.sh, Dumps in den globalen HD_DUMP_DIR (work/dumps/hd_seq).
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue46c/run
DUMPS=/opt/data/projects/comi-hd/work/dumps/hd_seq
ARCHIV=$LANE/reports/konform/issue46c/archive/hd_seq_vorher_$(date +%Y%m%d-%H%M%S)
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
SLOT=${1:-0}
mkdir -p "$RUN"
ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
if [ -d "$DUMPS" ] && [ -n "$(ls -A "$DUMPS" 2>/dev/null)" ]; then
  mkdir -p "$ARCHIV"
  mv "$DUMPS"/* "$ARCHIV"/
fi
mkdir -p "$DUMPS"
rm -f "$FIFO"; mkfifo "$FIFO"
rm -f "$RUN/hd_state.log" "$RUN/run.log"
cd "$RUN" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" \
  HD_DUMP_SEQ=1 HD_DUMP_DIR="$DUMPS" HD_CAPTURE_ROOM=25 HD_CAPTURE_INV=1 \
  HD_EXIT_AFTER=200 HD_TRACE_ARM=1 \
  timeout -k 5 120 "$BIN" --config="$INI" --path=game comi > run.log 2>&1 &
PID=$!
sleep 2
exec 9>"$FIFO"
sleep 5
printf 'load %s\n' "$SLOT" >&9
sleep 3
printf 'dump\n' >&9
sleep 1
exec 9>&-
wait $PID 2>/dev/null; echo "rc=$?"
echo "h=$(ls "$DUMPS"/h*.ppm 2>/dev/null | wc -l) r=$(ls "$DUMPS"/r*.ppm 2>/dev/null | wc -l)"
