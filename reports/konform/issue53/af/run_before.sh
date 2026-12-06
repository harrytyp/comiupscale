#!/usr/bin/env bash
# Issue #53af: Raum 14, Inventar per FIFO oeffnen, HD/8-Bit-Paare aufnehmen.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue53/af/before
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log; rm -f dumps/*.ppm dumps/cam.txt dumps/frames.txt
mkfifo "$FIFO"
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVBOARD=1 HD_TRACE_INVKEY=1 \
  HD_CAPTURE_INV=1 HD_CAPTURE_ROOM=14 HD_DUMP_SEQ=1 HD_DUMP_REF=1 \
  HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 \
  timeout -k 5 120 "$BIN" --config="$INI" --path=/opt/data/worktrees/comi-c/run/game --boot-param=14 comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null||true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 8
exec 9<>"$FIFO" || exit 1
sleep 4
# pre: geschlossen
printf 'dump\n\n' >&9; sleep 2
PRE=$(ls dumps/h*.ppm 2>/dev/null | tail -1)
echo "PRE=$PRE inv=$(grep -a 'INVBOARD' hd_state.log | tail -1)"
# Inventar oeffnen
printf 'inv\n\n' >&9
for i in $(seq 1 30); do sleep 1; grep -aq 'INVBOARD overlay deferred=1' hd_state.log && break; done
sleep 3
printf 'dump\n\n' >&9; sleep 2
OPEN=$(ls dumps/h*.ppm 2>/dev/null | tail -1)
echo "OPEN=$OPEN overlay=$(grep -ac 'INVBOARD overlay deferred=1' hd_state.log)"
echo "PRE=$PRE" > summary.txt
echo "OPEN=$OPEN" >> summary.txt
ls dumps/h*.ppm | wc -l >> summary.txt
