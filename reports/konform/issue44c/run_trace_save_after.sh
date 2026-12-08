#!/usr/bin/env bash
set -u
REPO=/opt/data/local/comi-hd-repo
RUN=$REPO/run
OUT=$REPO/reports/konform/issue44c
DUMPS=/opt/data/projects/comi-hd/work/dumps/issue44c_after_save
FIFO=/opt/data/tmp/jev_cmd_comi-b44c-save-after.fifo
SAVE=/opt/data/worktrees/comi-b/saves-issue44
rm -rf "$DUMPS"; mkdir -p "$DUMPS"
rm -f "$FIFO" "$RUN/hd_state.log"; mkfifo "$FIFO"
cd "$RUN" || exit 1
(
  # close inventory, then load the reporter save
  for i in $(seq 1 200); do
    f=$(grep -aoE '^F=[0-9]+' hd_state.log 2>/dev/null | tail -1 | cut -d= -f2)
    [ -n "$f" ] && [ "$f" -ge 40 ] && break
    sleep 0.1
  done
  printf 'inv close\n' > "$FIFO"
  for i in $(seq 1 200); do
    f=$(grep -aoE '^F=[0-9]+' hd_state.log 2>/dev/null | tail -1 | cut -d= -f2)
    [ -n "$f" ] && [ "$f" -ge 55 ] && break
    sleep 0.1
  done
  printf 'load 13\n' > "$FIFO"
) &
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_CAPTURE_ROOM=16 HD_CAPTURE_INV=1 HD_DUMP_SEQ=1 HD_DUMP_DIR="$DUMPS" \
  HD_EXIT_AFTER=400 HD_TRACE_DRAW=1 HD_TRACE_LIMBS=1 HD_TINT_8BIT=1 \
  timeout -k 5 240 "$REPO/scummvm/fork/build-x11/scummvm" \
  --config="$REPO/release/linux/scummvm_video.ini" --savepath="$SAVE" --path=game --boot-param=16 --debuglevel=1 comi \
  > "$OUT/run_after_save.log" 2>&1
rc=$?
echo "rc=$rc dumps_h=$(ls "$DUMPS"/h*.ppm 2>/dev/null | wc -l) dumps_r=$(ls "$DUMPS"/r*.ppm 2>/dev/null | wc -l)"
if [ -f "$RUN/hd_state.log" ]; then mv "$RUN/hd_state.log" "$OUT/hd_state_after_save.log"; fi
echo "state_lines=$(wc -l < "$OUT/hd_state_after_save.log" 2>/dev/null || echo 0)"
grep -a 'JEV HARNESS: LOAD' "$OUT/run_after_save.log" | tail -3
