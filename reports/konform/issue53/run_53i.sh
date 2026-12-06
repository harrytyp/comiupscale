#!/usr/bin/env bash
# Issue #53i: Kommt das HD-Inventarbrett im aktuellen main-Build wirklich auf
# den Schirm, wenn Taste i den Inventarzustand umschaltet? Kopie von run_53f.sh.
# Zusatz: HD_TRACE_INVBOARD=1 (invActive/overlay) und ein zweiter Tastendruck,
# damit aus dem beim Laden offenen Zustand erst geschlossen und dann wieder
# geoeffnet wird. Vorher = nach 1. Taste (zu), Nachher = nach 2. Taste (auf).
# Aufruf: run_53i.sh <slot> <room>
set -u
LANE=/opt/data/worktrees/comi-b
SLOT=${1:?slot fehlt}
ROOM=${2:?room fehlt}
RUN=$LANE/reports/konform/issue53/run_53i_slot$SLOT
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
# Alte Dumps/Logs nicht loeschen, sondern archivieren.
if ls "$RUN"/dumps/*.ppm >/dev/null 2>&1 || [ -f "$RUN/hd_state.log" ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S)
  mkdir -p "$ARCH"
  mv "$RUN"/dumps/*.ppm "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/dumps/cam.txt "$RUN"/dumps/frames.txt "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/hd_state.log "$RUN"/run.log "$ARCH"/ 2>/dev/null || true
fi
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log
mkfifo "$FIFO"

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_SKIP=1 HD_TRACE_INVKEY=1 \
  HD_TRACE_INVBOARD=1 \
  HD_LOAD_SLOT="$SLOT" HD_CAPTURE_ROOM="$ROOM" HD_DUMP_SEQ=1 HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1 \
  HD_CAPTURE_STEP=2 HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 \
  timeout -k 5 300 "$BIN" --config="$INI" \
  --path=/opt/data/local/comi-hd-repo/release/linux/game comi > run.log 2>&1 &
PID=$!
sleep 6
exec 9<>"$FIFO" || exit 1
sleep 6

cnt()  { grep -ac "$1" hd_state.log 2>/dev/null || echo 0; }
lastline() { grep -a 'INVKEY exec entry' hd_state.log 2>/dev/null | tail -1; }

# Auf userPut>0 warten (Lade-Cutscene endet).
deadline=$((SECONDS+90))
while [ $SECONDS -lt $deadline ]; do
  sleep 2
  ll=$(lastline)
  echo "WAIT t=$SECONDS last=[$ll]"
  if echo "$ll" | grep -q 'userPut=[1-9]'; then
    echo "USERPUT_GT0 t=$SECONDS last=[$ll]"
    break
  fi
done
sleep 2

echo "BASELINE inv1=$(cnt 'inv=1') invboard=$(cnt 'inv-board') framestate=$(cnt FRAMESTATE)"
printf 'dump\n\n' >&9; sleep 2

echo "PRE_KEY inv1=$(cnt 'inv=1') invboard=$(cnt 'inv-board')"
printf 'keyh i\n\n' >&9; sleep 1
printf 'key i\n\n' >&9; sleep 4
echo "AFTER_KEY1 inv1=$(cnt 'inv=1') invboard=$(cnt 'inv-board')"
printf 'dump\n\n' >&9; sleep 2
printf 'keyh i\n\n' >&9; sleep 1
printf 'key i\n\n' >&9; sleep 4
echo "AFTER_KEY2 inv1=$(cnt 'inv=1') invboard=$(cnt 'inv-board')"
printf 'dump\n\n' >&9; sleep 3

echo "DONE keyascii105=$(cnt 'INVKEY key ascii=105') pathkey=$(cnt 'path=key') area4=$(cnt 'area=4') invcall=$(cnt 'INVKEY call')"
grep -aE 'INVKEY (key ascii|keypost|input area=4)|inv-board|INVBOARD' hd_state.log | tail -50
exec 9>&-
kill $PID 2>/dev/null
wait $PID 2>/dev/null
echo "rc=$?"
echo "frames=$(ls "$RUN"/dumps/h*.ppm 2>/dev/null | wc -l)"
