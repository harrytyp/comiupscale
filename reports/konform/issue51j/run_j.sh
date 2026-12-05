#!/usr/bin/env bash
# Issue 51j, Lauf j: Raum 13 mit Kandidat 51i (Cel 67/57) im Testpack
# .variants/hd51jtest. Vorlage: issue51f/run_f.sh.
set -u
LANE=/opt/data/worktrees/comi-c
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
OUT=$LANE/reports/konform/issue51j
RUN=$OUT/run
DUMPDIR=$OUT/dumps
PACK=$LANE/.variants/hd51jtest
VARDIR=$LANE/.variants/hd51jtest-run
GLOBAL=/opt/data/projects/comi-hd/work/dumps/hd_seq

mkdir -p "$RUN" "$RUN/saves" "$DUMPDIR" "$VARDIR"
ln -sfn /opt/data/local/comi-hd-repo/game "$VARDIR/game"
ln -sfn "$PACK" "$VARDIR/hd"

# Das globale Dumpverzeichnis darf nicht beschrieben werden. Wir legen es nur
# an, falls es fehlt, und zaehlen vor/nach.
mkdir -p "$GLOBAL"
GLOBAL_BEFORE=$(find "$GLOBAL" -maxdepth 1 -type f 2>/dev/null | wc -l)

cd "$RUN" || exit 1
DISPLAY=:99 \
  HD_DUMP_SEQ=1 HD_CAPTURE_ROOM=13 HD_EXIT_AFTER=120 \
  HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1 \
  HD_TRACE_DRAW=1 \
  HD_DUMP_DIR="$DUMPDIR" \
  timeout -k 10 600 "$BIN" --config="$INI" --savepath="$RUN/saves" \
    --path="$VARDIR/game" --boot-param=13 comi > "$RUN/run.log" 2>&1
echo "rc=$?"

GLOBAL_AFTER=$(find "$GLOBAL" -maxdepth 1 -type f 2>/dev/null | wc -l)
echo "global_hd_seq files before=$GLOBAL_BEFORE after=$GLOBAL_AFTER"
echo "pack=$(readlink "$VARDIR/hd")"
echo "resolved_pack=$(readlink -f "$VARDIR/hd")"
echo "dumps=$(ls "$DUMPDIR"/h*.ppm 2>/dev/null | wc -l) frames=$(wc -l < "$DUMPDIR/frames.txt" 2>/dev/null)"
echo "state_lines=$(wc -l < "$RUN/hd_state.log" 2>/dev/null || echo 0)"
grep -a "HD path from game-dir sibling\|HD mode ENABLED\|HD_EXIT_AFTER\|raumeintritt room=13\|keine einzige" "$RUN/run.log" "$RUN/hd_state.log" | tail -10
