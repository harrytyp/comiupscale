#!/usr/bin/env bash
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
RUN=${RUN:-$HERE/run_zunge_neu}
SAVE=${SAVE:-/opt/data/cache/scratch/saves44/comi.s16}
BIN=${BIN:-/opt/data/local/comi-hd-repo/scummvm/fork/build-x11/scummvm}
INI=${INI:-/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini}
FIFO=$RUN/cmd.fifo
mkdir -p "$RUN/saves" "$RUN/dumps"
cp -f "$SAVE" "$RUN/saves/comi.s16"
cd "$RUN" || exit 1
ln -sfn /opt/data/local/comi-hd-repo/game game
ln -sfn /opt/data/local/comi-hd-repo/hd hd
rm -f "$FIFO" run.log hd_state.log steps.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_OBJ=1 HD_TRACE_DRAW=1 HD_LOAD_SLOT=16 \
  HD_CAPTURE_ROOM=30 HD_DUMP_SEQ=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1 HD_DUMP_DIV=1 \
  HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 HD_EXIT_AFTER_SHOTS=200 SDL_AUDIODRIVER=dummy \
  timeout -k 5 240 "$BIN" --config="$INI" --savepath="$RUN/saves" --path=game comi > run.log 2>&1 &
PID=$!
exec 9<>"$FIFO"
send(){ printf '%s\n\n' "$1" >&9; echo "$(date +%H:%M:%S) send: $1" >> steps.txt; }
shots(){ ls dumps/h*.ppm 2>/dev/null | wc -l; }
sleep 14
send "room 30"
for i in $(seq 1 40); do sleep 1; grep -aq 'ROOM CHANGE: entering room 30' hd_state.log && break; done
sleep 4
send "dump"
sleep 1
echo "before act shots=$(shots)" >> steps.txt
send "act 7 711"
echo "act7 shots=$(shots)" >> steps.txt
for i in $(seq 1 16); do sleep 5; send "dump"; done
echo "after shots=$(shots)" >> steps.txt
exec 9>&-
wait $PID
echo "RC=$?" >> steps.txt
