#!/usr/bin/env bash
# Issue 46d: Sichtpaar Raum 25 aus einem Lauf mit geschlossenem Inventar.
# Slot 0 laden, Inventar ueber den Engine-Schalter schliessen, dann aufnehmen.
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue46d/run_invclose
DUMPS=/opt/data/projects/comi-hd/work/dumps/hd_seq
BIN=/opt/data/local/comi-hd-repo/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
SLOT=${1:-0}
mkdir -p "$RUN" "$DUMPS"
ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
rm -f "$FIFO"; mkfifo "$FIFO"
rm -f "$RUN/hd_state.log" "$RUN/run.log"
cd "$RUN" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" \
  HD_DUMP_SEQ=1 HD_DUMP_DIR="$DUMPS" HD_CAPTURE_ROOM=25 \
  HD_EXIT_AFTER=320 HD_TRACE_ARM=1 \
  timeout -k 5 120 "$BIN" --config="$INI" --path=game comi > run.log 2>&1 &
PID=$!
sleep 2
exec 9>"$FIFO"
sleep 5
printf 'load %s\n' "$SLOT" >&9
sleep 4
printf 'inv close\n' >&9
sleep 6
printf 'dump\n' >&9
sleep 1
exec 9>&-
wait $PID 2>/dev/null; echo "rc=$?"
echo "h=$(ls "$DUMPS"/h*.ppm 2>/dev/null | wc -l) r=$(ls "$DUMPS"/r*.ppm 2>/dev/null | wc -l)"
