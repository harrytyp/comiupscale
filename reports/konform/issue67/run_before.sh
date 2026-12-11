#!/usr/bin/env bash
set -u
cd /opt/data/worktrees/comi-b/run || exit 1
export FIFO=/opt/data/worktrees/comi-b/reports/konform/issue67/cmd_b67.fifo
rm -f "$FIFO" && mkfifo "$FIFO"
# keep stdout (debug(1) HDDBG LIMB) and hd_state.log (hdPrintf) separate
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" \
HD_CAPTURE_ROOM=19 HD_CAPTURE_MS=25000 HD_CAPTURE_TIME=1 HD_DUMP_SEQ=1 HD_DUMP_REF=1 \
HD_DUMP_DIR=/opt/data/worktrees/comi-b/reports/konform/issue67/run_before/dumps \
HD_TRACE_DRAW=1 HD_TRACE_LIMBS=1 HD_STATE_LOG=1 \
HD_EXIT_AFTER=3000 \
/opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=19 --debuglevel=1 comi \
  > /opt/data/worktrees/comi-b/reports/konform/issue67/run_before/run.log 2>&1
echo "rc=$?"
