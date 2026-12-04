#!/usr/bin/env bash
# Candidate run for one room on display :96. hd is expected to point at hd_candidate44.
set -u
REPO=/opt/data/local/comi-hd-repo
ROOM=${1:?Raum fehlt}
OUT=$REPO/reports/konform/keyfill-pack/uebersicht/runs/candidate_room${ROOM}
BIN=$REPO/scummvm/fork/build-x11/scummvm
INI=$REPO/release/linux/scummvm_video.ini
mkdir -p "$OUT/dumps"
ln -sfn "$REPO/game" "$OUT/game"
ln -sfn "$REPO/hd" "$OUT/hd"
rm -rf "$OUT/dumps"; mkdir -p "$OUT/dumps"
rm -f "$OUT/hd_state.log" "$OUT/run.log"
cd "$OUT" || exit 1
DISPLAY=:96 timeout -k 5 120 env \
  HD_DUMP_SEQ=1 \
  HD_DUMP_DIR="$OUT/dumps" \
  HD_FIXED_DELTA=20 \
  HD_CAPTURE_FRAME=1 \
  HD_CAPTURE_STEP=10 \
  HD_CAPTURE_ROOM="$ROOM" \
  HD_EXIT_AFTER=160 \
  "$BIN" --config="$INI" --path=game --boot-param="$ROOM" comi > "$OUT/run.log" 2>&1
RC=$?
H=$(ls "$OUT/dumps"/h*.ppm 2>/dev/null | wc -l)
R=$(ls "$OUT/dumps"/r*.ppm 2>/dev/null | wc -l)
echo "pack=candidate room=$ROOM rc=$RC h=$H r=$R"
