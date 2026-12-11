#!/usr/bin/env bash
# Usage: RUN=.../run2 HD_66_FIX= bash run_seq.sh   (HD_66_FIX=1 for after-fix run)
set -u
DIR=${RUN:?RUN dir required}
FIFO=$DIR/cmd.fifo
mkdir -p "$DIR/dumps" "$DIR/saves"
rm -f "$FIFO"; mkfifo "$FIFO"
cd "$DIR" || exit 1
ln -sfn /opt/data/local/comi-hd-repo/game game
ln -sfn /opt/data/local/comi-hd-repo/hd hd
rm -f hd66.log hd_state.log run.log steps.txt
if pgrep -x scummvm >/dev/null; then echo "FEHLER scummvm laeuft schon"; exit 1; fi
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_CAPTURE_ROOM=30 HD_DUMP_SEQ=1 \
  HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1 HD_DUMP_MAX=2500 HD_DUMP_DIV=${HD_DUMP_DIV:-4} HD_DUMP_DIR="$DIR/dumps" \
  HD_TRACE_66=1 HD_STATE_LOG=1 HD_66_FIX=${HD_66_FIX:-0} \
  HD_EXIT_AFTER=1000000 SDL_AUDIODRIVER=dummy \
  timeout -k 5 170 /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game \
  --boot-param=30 comi > run.log 2>&1 &
PID=$!
exec 3>"$FIFO"
send(){ printf '%s\n\n' "$1" >&3; echo "$(date +%H:%M:%S) $1" >> steps.txt; }
sleep 12
send "dump"
send "act 7 711"; sleep 12; send "dump"
send "act 7 707"; sleep 10; send "dump"
send "click 300 400"; sleep 8; send "dump"
send "click 450 380"; sleep 8; send "dump"
send "click 180 260"; sleep 8; send "dump"
send "click 400 200"; sleep 8; send "dump"
send "act 6 711"; sleep 10; send "dump"
send "act 7 710"; sleep 30; send "dump"
exec 3>&-
wait $PID; echo "RC=$?" >> steps.txt
