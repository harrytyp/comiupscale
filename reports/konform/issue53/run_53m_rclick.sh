#!/usr/bin/env bash
# Issue #53m, zweiter Eingabepfad: Slot laden, im Raum warten, Zustand dumpen,
# Rechtsklick auf (320,2) wie in 53k/53l, danach erneut dumpen. Kein Zaehler-
# urteil, nur Dumps fuer den Rechteckvergleich. Aufruf: run_53m_rclick.sh <slot>
set -u
LANE=/opt/data/worktrees/comi-b
SLOT=${1:?slot fehlt}
PAD=$(printf '%02d' "$SLOT")
RUN=$LANE/reports/konform/issue53/run_53m_rclick_slot$PAD
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
if ls "$RUN"/dumps/*.ppm >/dev/null 2>&1 || [ -f "$RUN/hd_state.log" ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S)
  mkdir -p "$ARCH"
  mv "$RUN"/dumps/*.ppm "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/dumps/cam.txt "$RUN"/dumps/frames.txt "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/hd_state.log "$RUN"/run.log "$RUN"/summary.txt "$ARCH"/ 2>/dev/null || true
fi
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt
mkfifo "$FIFO"

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_SKIP=1 HD_TRACE_INVKEY=1 \
  HD_TRACE_INVBOARD=1 \
  HD_LOAD_SLOT="$SLOT" HD_CAPTURE_ROOM=0 HD_DUMP_SEQ=1 HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1 \
  HD_CAPTURE_STEP=3 HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 \
  timeout -k 5 300 "$BIN" --config="$INI" \
  --path=/opt/data/local/comi-hd-repo/release/linux/game comi > run.log 2>&1 &
PID=$!
cleanup() { exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 6
exec 9<>"$FIFO" || exit 1
sleep 6

lastentry(){ grep -a 'INVKEY exec entry' hd_state.log 2>/dev/null | tail -1; }
field()   { echo "$1" | sed -n "s/.*$2=\([0-9-]*\).*/\1/p"; }

deadline=$((SECONDS+60))
LOADCODE="?"
while [ $SECONDS -lt $deadline ]; do
  sleep 2
  if grep -aq 'hd_trace: HD_LOAD_SLOT=' run.log; then
    LOADCODE=$(grep -a 'hd_trace: HD_LOAD_SLOT=' run.log | tail -1 | sed -E 's/.*-> ([0-9-]+).*/\1/')
    break
  fi
done
if [ "$LOADCODE" != "0" ]; then echo "RESULT slot=$SLOT n/a loadcode=$LOADCODE"; exit 3; fi

deadline=$((SECONDS+60))
LOADED=0
while [ $SECONDS -lt $deadline ]; do
  sleep 2
  LL=$(lastentry)
  RM=$(field "$LL" room)
  if [ -n "$RM" ] && [ "$RM" != "87" ] && echo "$LL" | grep -q 'userPut=[1-9]'; then
    LOADED=1; break
  fi
done
if [ "$LOADED" != "1" ]; then echo "RESULT slot=$SLOT n/a userPut last=[$LL]"; exit 3; fi

ROOM=$(field "$LL" room)
sleep 5
INV=$(grep -a 'JEV INVTICK' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*count=\([0-9]*\).*/\1/p')
[ -z "$INV" ] && INV=$(grep -a 'JEV INV:' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*count=\([0-9]*\).*/\1/p')
[ -z "$INV" ] && INV="-"
printf 'dump\n\n' >&9; sleep 2
PRE_LAST=$(ls dumps/h*.ppm 2>/dev/null | tail -1)
PRE_IDX=$(basename "$PRE_LAST" .ppm); PRE_IDX=${PRE_IDX#h}
echo "PRE file=$PRE_LAST inv=$INV room=$ROOM"

printf 'rclick 320 2\n\n' >&9; sleep 4
printf 'dump\n\n' >&9; sleep 2
POST_LAST=$(ls dumps/h*.ppm 2>/dev/null | tail -1)
POST_IDX=$(basename "$POST_LAST" .ppm); POST_IDX=${POST_IDX#h}
echo "POST file=$POST_LAST"

grep -a 'JEV HARNESS: RIGHT_CLICK' hd_state.log | tail -1
printf 'slot=%s room=%s inv=%s pre=%s pre_idx=%s post=%s post_idx=%s\n' \
  "$SLOT" "$ROOM" "$INV" "$PRE_LAST" "$PRE_IDX" "$POST_LAST" "$POST_IDX" > summary.txt
cat summary.txt
