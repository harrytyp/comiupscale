#!/usr/bin/env bash
# Issue #47y: comi.s16 direkt in Raum 26 (bchclub) laden und HD+8-Bit-Bilder
# sowie alle HD-Draws aufnehmen.  Prueft, ob der HD-Zeichenweg in Raum 26
# ueberhaupt ein Cabana-Kostuem/-Objekt zeichnet.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue47/y/run_room26
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
mkdir -p "$RUN/saves" "$RUN/dumps"
cp "$LANE/.agent-runs/new47b/comi/comi.s16" "$RUN/saves/comi.s16"
cd "$RUN" || exit 1
rm -f hd_state.log run.log dumps/*.ppm dumps/*.txt
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi

DISPLAY=:99 HD_STATE_LOG=1 HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 HD_LOAD_SLOT=16 \
  HD_CAPTURE_ROOM=26 HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 \
  HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=90 \
  timeout -k 5 200 "$BIN" --config="$INI" --savepath="$RUN/saves" \
    --path="$LANE/game" comi > run.log 2>&1

echo "EXIT=$?"
echo "h=$(ls dumps/h*.ppm 2>/dev/null | wc -l) r=$(ls dumps/r*.ppm 2>/dev/null | wc -l)"
