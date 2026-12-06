#!/usr/bin/env bash
# Issue #48f: Raum 87, Maus per HD_MOUSE_AT festhalten. Argument: tag vx vy frames.
set -u
LANE=/opt/data/worktrees/comi-c
TAG=$1; VX=$2; VY=$3; FR=${4:-80}
RUN=$LANE/reports/konform/issue48/f/$TAG
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
mkdir -p "$RUN/saves"; cd "$RUN" || exit 1
ln -sfn /opt/data/local/comi-hd-repo/game game; ln -sfn /opt/data/local/comi-hd-repo/hd hd
rm -f hd_state.log run.log
DISPLAY=:99 HD_MOUSE_AT=$VX,$VY HD_TRACE_CURSOR_RGB=1 HD_EXIT_AFTER=$FR \
  timeout -k 5 90 "$BIN" --config="$INI" --savepath="$RUN/saves" --path=game comi > run.log 2>&1
echo "tag=$TAG mouse_at=$VX,$VY rc=$?"
echo "CURSOR_SET img=105: $(grep -ac 'CURSOR_SET img=105' hd_state.log)  img=257: $(grep -ac 'CURSOR_SET img=257' hd_state.log)"
echo "mpos: $(grep -a FRAMESTATE hd_state.log | tail -1)"
echo "trace: $(grep -a CURSOR_TRACE hd_state.log | tail -1)"
echo "blits:"; grep -a CURSORBLIT run.log | sed 's/.* w=/w=/' | awk '{print $1,$2}' | sort | uniq -c
