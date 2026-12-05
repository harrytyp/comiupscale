#!/usr/bin/env bash
# Issue 49e: Ausgangspfeil-Cursor vorher/nachher. Aufruf: run_49e.sh <tag> <raum> <x,y>
set -u
LANE=/opt/data/worktrees/comi-b
TAG=$1
ROOM=${2:-28}
MOUSE=${3:-104,56}
OUT=$LANE/reports/konform/issue49e/$TAG
FIFO=$LANE/run/jev_cmd_49e.fifo
SEQ=/opt/data/projects/comi-hd/work/dumps/hd_seq
mkdir -p "$OUT/dumps"
if [ -f "$LANE/run/hd_state.log" ]; then
    mv "$LANE/run/hd_state.log" "$LANE/reports/konform/issue49e/hd_state_alt_$(date +%s).log"
fi
rm -rf "$SEQ"; mkdir -p "$SEQ"
rm -f "$FIFO"; mkfifo "$FIFO"
(
  sleep 6
  echo 'inv close' > "$FIFO"
  sleep 8
  echo 'dump' > "$FIFO"
  sleep 3
  echo 'dump' > "$FIFO"
  sleep 30
) &
WRITER=$!
(
  cd "$LANE/run" || exit 1
  DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_DUMP_SEQ=1 HD_TRACE_CURSOR=1 \
    HD_DUMP_DIR="$OUT/dumps" HD_CAPTURE_ROOM="$ROOM" HD_MOUSE_AT="$MOUSE" \
    HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=30 HD_FIXED_DELTA=20 \
    HD_EXIT_AFTER_SHOTS=40 HD_EXIT_AFTER=1000000 \
    timeout -k 5 120 "$LANE/scummvm/fork/build-x11/scummvm" \
      --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
      --path=/opt/data/local/comi-hd-repo/release/linux/game --boot-param="$ROOM" comi \
      > "$OUT/run.log" 2>&1
  echo "rc=$?" > "$OUT/rc.txt"
)
wait $WRITER 2>/dev/null
if [ -f "$LANE/run/hd_state.log" ]; then
    mv "$LANE/run/hd_state.log" "$OUT/hd_state.log"
fi
# Dumps aus dem globalen Zielordner sichern (nicht loeschen).
if ls "$SEQ"/h*.ppm >/dev/null 2>&1; then
    cp "$SEQ"/h*.ppm "$SEQ"/r*.ppm "$OUT/dumps/" 2>/dev/null
fi
mv "$SEQ" "/opt/data/projects/comi-hd/work/dumps/hd_seq.49e_${TAG}_$(date +%Y%m%d-%H%M%S)"
mkdir -p "$SEQ"
echo "=== $TAG room=$ROOM mouse=$MOUSE ==="
cat "$OUT/rc.txt" 2>/dev/null
echo "h=$(ls "$OUT"/dumps/h*.ppm 2>/dev/null | wc -l) r=$(ls "$OUT"/dumps/r*.ppm 2>/dev/null | wc -l)"
grep -c "CURSOR_SET" "$OUT/hd_state.log" 2>/dev/null | sed 's/^/CURSOR_SET gesamt=/'
grep -o "CURSOR_SET img=[0-9]*" "$OUT/hd_state.log" 2>/dev/null | sort | uniq -c | sed 's/^/  /'
grep -o "CURSOR_ITEM obj=[0-9]*" "$OUT/hd_state.log" 2>/dev/null | sort | uniq -c | sed 's/^/  /'
grep -o "CURSOR_HD obj=[0-9]*" "$OUT/hd_state.log" 2>/dev/null | sort | uniq -c | sed 's/^/  /'
grep -o "CURSOR_HD_DROP obj=[0-9]*" "$OUT/hd_state.log" 2>/dev/null | sort | uniq -c | sed 's/^/  /'
