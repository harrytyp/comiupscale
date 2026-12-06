#!/usr/bin/env bash
# Issue #57: Cursor an den oberen Bildrand. Maus per HD_MOUSE_AT festhalten.
# Aufruf: run_edge.sh <tag> <x> <y> [frames] [dumpdir]
set -u
LANE=/opt/data/worktrees/comi-c
TAG=$1; VX=$2; VY=$3; FR=${4:-60}; DUMP=${5:-}
RUN=$LANE/reports/konform/issue57/raw/$TAG
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
case "$DUMP" in /*) ;; "") ;; *) DUMP="$LANE/$DUMP" ;; esac
mkdir -p "$RUN/saves"; cd "$RUN" || exit 1
ln -sfn /opt/data/local/comi-hd-repo/game game; ln -sfn /opt/data/local/comi-hd-repo/hd hd
rm -f hd_state.log run.log
if [ -n "$DUMP" ]; then
  mkdir -p "$DUMP"
  if ls "$DUMP"/*.ppm >/dev/null 2>&1; then
    ARCH="$DUMP/archive_$(date +%Y%m%d_%H%M%S)"; mkdir -p "$ARCH"
    mv "$DUMP"/*.ppm "$ARCH"/ 2>/dev/null || true
  fi
fi
EXTRA=()
if [ -n "$DUMP" ]; then
  EXTRA=(HD_DUMP_SEQ=1 HD_DUMP_DIR="$DUMP" HD_CAPTURE_ROOM=87 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=10 HD_TRACE_ARM=1)
fi
env DISPLAY=:99 HD_MOUSE_AT=$VX,$VY HD_TRACE_CURSOR_RGB=1 HD_EXIT_AFTER=$FR "${EXTRA[@]}" \
  timeout -k 5 90 "$BIN" --config="$INI" --savepath="$RUN/saves" --path=game comi > run.log 2>&1
RC=$?
if [ $RC -ge 128 ]; then SIG=$((RC-128)); else SIG=0; fi
echo "tag=$TAG mouse_at=$VX,$VY rc=$RC signal=$SIG frames=$FR"
echo "letzte FRAMESTATE: $(grep -a FRAMESTATE hd_state.log | tail -1)"
echo "letzte CURSOR_HD:  $(grep -a CURSOR_HD hd_state.log | tail -1)"
echo "letzte CURSORTRACE:$(grep -a CURSORTRACE run.log | tail -1)"
echo "letzte CURSORDUMP: $(grep -a CURSORDUMP run.log | tail -1)"
grep -a "HD_EXIT_AFTER" run.log | tail -1
