#!/usr/bin/env bash
# Issue #48f: welche Slots zeigen welchen Raum/Cursor? Kurzer Lauf je Slot.
set -u
LANE=/opt/data/worktrees/comi-c
BASE=$LANE/reports/konform/issue48/f/slotprobe
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
SRC=/opt/data/local/comi-hd-repo/release/linux/saves
mkdir -p "$BASE/saves"
cp -n "$SRC"/comi.s0* "$BASE/saves"/ 2>/dev/null
cd "$BASE" || exit 1
ln -sfn /opt/data/local/comi-hd-repo/game game
ln -sfn /opt/data/local/comi-hd-repo/hd hd
for slot in 0 1 2 3 4 5 6 7 8 9; do
  [ -f "$BASE/saves/comi.s0$slot" ] || continue
  R=$BASE/slot$slot
  mkdir -p "$R"; ln -sfn /opt/data/local/comi-hd-repo/game "$R/game"; ln -sfn /opt/data/local/comi-hd-repo/hd "$R/hd"
  ( cd "$R" || exit 1
    rm -f hd_state.log run.log
    DISPLAY=:99 HD_LOAD_SLOT=$slot HD_TRACE_CURSOR_RGB=1 HD_EXIT_AFTER=45 \
      timeout -k 5 60 "$BIN" --config="$INI" --savepath="$BASE/saves" --path=game comi > run.log 2>&1
    ROOM=$(grep -a 'ROOM CHANGE: entering room' hd_state.log | tail -1 | sed 's/.*entering room //;s/,.*//')
    CUR=$(grep -a 'CURSOR_SET' hd_state.log | tail -1)
    TR=$(grep -a 'CURSOR_TRACE' hd_state.log | tail -1)
    BL=$(grep -a 'CURSORBLIT' run.log | tail -3 | tr '\n' '|')
    echo "slot=$slot room=${ROOM:-?} | ${CUR:-kein CURSOR_SET} | ${TR:-kein TRACE}"
    echo "   blit: $BL"
  )
done
