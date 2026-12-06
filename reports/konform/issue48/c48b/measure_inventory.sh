#!/usr/bin/env bash
# Issue 48b Gegenprobe: Inventarobjekt als Cursor (slot 99, Raum 14).
# Aufruf: measure_inventory.sh <tag>
set -u
LANE=/opt/data/worktrees/comi-c
TAG=${1:-after_inventory}
RUN=$LANE/reports/konform/issue48/c48b/proof/$TAG
DUMPS=$RUN/hd_seq
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$DUMPS"
cd "$RUN" || exit 1
rm -f "$FIFO"; mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null 2>&1; then echo "FEHLER: scummvm laeuft"; exit 3; fi
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_TRACE_INVKEY=1 HD_TRACE_CURSOR=1 \
  HD_TRACE_CURSOR_RGB=1 HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=14 HD_DUMP_SEQ=1 \
  HD_DUMP_DIR="$DUMPS" HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=3 \
  HD_EXIT_AFTER=1000000 timeout -k 5 240 "$BIN" --config="$INI" \
  --path=/opt/data/local/comi-hd-repo/release/linux/game comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 6; exec 9<>"$FIFO" || exit 1; sleep 8
send(){ printf '%s\n\n' "$1" >&9; }
send "key i"; sleep 4
send "dump"; sleep 3
if ! grep -aq "FRAMESTATE.*inv=1" hd_state.log; then
  send "key i"; sleep 4
  send "dump"; sleep 3
fi
# Inventar-Icon anklicken (bekannter Treffer aus Issue #56c: img=118).
send "gmove 320 208"; sleep 2
send "click 320 208"; sleep 5
send "gmove 320 260"; sleep 6
send "dump"; sleep 4
grep -a 'CURSOR_SET img=' hd_state.log | tail -8 > cursor_set.txt
grep -a 'CURSOR_ITEM\|CURSOR_HD\|CURSOR_TRACE' hd_state.log | tail -12 > cursor_trace.txt
ls "$DUMPS"/h*.ppm 2>/dev/null | wc -l > dump_count.txt
cat cursor_set.txt
cat dump_count.txt
