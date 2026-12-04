#!/usr/bin/env bash
# Issue 46d: Load-Pfad (HD_LOAD_SLOT=0) plus danach HD_JUMP_ROOM=25 und
# HD_HIDE_UI=1, damit die Oberflaeche/Inventar das Raum-25-Bild nicht verdeckt.
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue46d/run_load_jump_hideui
DUMPS=/opt/data/projects/comi-hd/work/dumps/hd_seq
BIN=/opt/data/local/comi-hd-repo/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
mkdir -p "$RUN" "$DUMPS"
ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
rm -f "$RUN/hd_state.log" "$RUN/run.log"
cd "$RUN" || exit 1
DISPLAY=:99 HD_LOAD_SLOT=0 HD_JUMP_ROOM=25 HD_HIDE_UI=1 \
  HD_DUMP_SEQ=1 HD_DUMP_DIR="$DUMPS" HD_CAPTURE_ROOM=25 \
  HD_EXIT_AFTER=200 HD_TRACE_ARM=1 \
  timeout -k 5 120 "$BIN" --config="$INI" --path=game comi > run.log 2>&1
echo "rc=$?"
echo "h=$(ls "$DUMPS"/h*.ppm 2>/dev/null | wc -l) r=$(ls "$DUMPS"/r*.ppm 2>/dev/null | wc -l)"
