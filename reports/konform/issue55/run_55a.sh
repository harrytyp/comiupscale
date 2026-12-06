#!/usr/bin/env bash
# Issue #55a Messlauf: Raum 9, Inventar offen, dann Verb-Coin per rclick.
# Schreibt Logs nach reports/konform/issue55/, Dumps bleiben global in hd_seq.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue55
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=/opt/data/tmp/jev_cmd_comi-c.fifo
TAG="${1:-run}"
LOG=$RUN/${TAG}.log
DUMPS=/opt/data/projects/comi-hd/work/dumps/hd_seq
ARCH=$RUN/archive_${TAG}

# Alte Dumps verschieben, nicht loeschen.
mkdir -p "$ARCH"
if [ -d "$DUMPS" ]; then
  find "$DUMPS" -maxdepth 1 -type f -name '*.ppm' -exec mv {} "$ARCH"/ \; 2>/dev/null || true
fi
rm -f "$FIFO"; mkfifo "$FIFO"
cd "$LANE/run" || exit 1
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" \
  HD_TRACE_INVBOARD=1 HD_TRACE_INVVERBS=1 HD_DUMP_SEQ=1 HD_EXIT_AFTER=1000000 \
  timeout -k 5 150 "$BIN" --config="$INI" --path=game --boot-param=9 comi > "$LOG" 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 8; exec 9<>"$FIFO" || exit 1; sleep 6
send(){ printf '%s\n\n' "$1" >&9; }
send "dump"; sleep 3
send "inv"; sleep 6
send "dump"; sleep 2
send "rclick 320 236"; sleep 8
send "dump"; sleep 4
echo RUN_DONE
