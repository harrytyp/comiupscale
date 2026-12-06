#!/usr/bin/env bash
# Issue #47i: comi.s16 (Melder-Savegame, Raum 26) mit voller HD-Zeichenspur
# und HD-/8-Bit-Dumps aufnehmen. Nur Messung, kein Eingriff in den Zeichenweg.
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue47i/run_room26
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
mkdir -p "$RUN/saves" "$RUN/dumps"
cp "$LANE/reports/konform/issue47i/comi_zip/comi.s16" "$RUN/saves/comi.s16"
cd "$RUN" || exit 1
rm -f hd_state.log run.log dumps/*.ppm
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; pgrep -a scummvm; exit 1; fi

DISPLAY=:99 HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 HD_LOAD_SLOT=16 \
  HD_CAPTURE_ROOM=26 HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 \
  HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=120 \
  timeout -k 5 220 "$BIN" --config="$INI" --savepath="$RUN/saves" \
    --path="$LANE/run/game" comi > run.log 2>&1

echo "EXIT=$?"
echo "h=$(ls dumps/h*.ppm 2>/dev/null | wc -l) r=$(ls dumps/r*.ppm 2>/dev/null | wc -l)"
