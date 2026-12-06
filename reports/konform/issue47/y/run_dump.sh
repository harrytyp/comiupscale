#!/usr/bin/env bash
# Issue #47y: kurze Bildfolge des neuen Melder-Savegames (comi.s16) in Raum 22,
# HD + 8-Bit-Referenz, plus Spur aller HD-Draws und Actor-Slots.
# Nur Messung, kein Eingriff in den Zeichenweg oder die Assets.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue47/y/run_dump
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
mkdir -p "$RUN/saves" "$RUN/dumps"
cp "$LANE/.agent-runs/new47b/comi/comi.s16" "$RUN/saves/comi.s16"
cd "$RUN" || exit 1
rm -f hd_state.log run.log dumps/*.ppm dumps/*.txt
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi

DISPLAY=:99 HD_STATE_LOG=1 HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 HD_LOAD_SLOT=16 \
  HD_CAPTURE_ROOM=22 HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 \
  HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=110 \
  timeout -k 5 200 "$BIN" --config="$INI" --savepath="$RUN/saves" \
    --path="$LANE/game" comi > run.log 2>&1

echo "EXIT=$?"
ls dumps | sed -n '1,6p'
echo "h=$(ls dumps/h*.ppm 2>/dev/null | wc -l) r=$(ls dumps/r*.ppm 2>/dev/null | wc -l)"
