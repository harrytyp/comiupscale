#!/bin/bash
# Issue29 Messlauf Raum44. $1 = Ausgabeverzeichnis (lane-lokal), $2 = zusaetzliche Env (optional, z.B. HD_NO_SHADOWBLEND=1)
set -u
OUT="/opt/data/worktrees/comi-b/$1"; EXTRA="${2:-}"
mkdir -p "$OUT/dumps"
FIFO=/opt/data/worktrees/comi-b/reports/konform/issue29/cmd.fifo
rm -f "$FIFO" && mkfifo "$FIFO"
pgrep -a scummvm && echo "WARN alter Prozess laeuft" || true
DISPLAY=:99 xdpyinfo >/dev/null 2>&1 && echo "DISPLAY :99 OK" || echo "DISPLAY :99 FAIL"
env DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_CAPTURE_ROOM=44 HD_DUMP_SEQ=1 HD_DUMP_DIR="$OUT/dumps" \
  HD_FIXED_DELTA=20 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=20 HD_EXIT_AFTER=110 $EXTRA \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game \
  --boot-param=44 comi > "$OUT/run.log" 2>&1
echo "rc=$?"
ls "$OUT/dumps" | head -20
