#!/usr/bin/env bash
set -u
TAG=${1:?tag}
DISP=${DISP:-:101}
export DISPLAY=$DISP
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue62/$TAG
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=$LANE/reports/konform/issue62/scummvm_issue62.ini
X=$LANE/reports/konform/issue62/xtest.py
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/saves"; cp -n /opt/data/local/comi-hd-repo/release/linux/saves/comi.s03 "$RUN/saves"/ 2>/dev/null
cd "$RUN" || exit 1
ln -sfn /opt/data/local/comi-hd-repo/game game; ln -sfn /opt/data/local/comi-hd-repo/hd hd
rm -f hd_state.log run.log markers.txt "$FIFO"; mkfifo "$FIFO"
DISPLAY=$DISP JEV_CMD_FIFO="$FIFO" HD_LOAD_SLOT=3 HD_EXIT_AFTER=1000000 \
  "$BIN" --config="$INI" --savepath="$RUN/saves" --path=game comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null; kill -9 $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
for i in $(seq 1 40); do grep -aq 'ROOM CHANGE: entering room 9' hd_state.log && break; sleep 1; done
sleep 3
WID=$(DISPLAY=$DISP xwininfo -root -tree | grep -o '0x[0-9a-f]* "The Curse of Monkey Island"' | head -1 | cut -d' ' -f1)
[ -n "$WID" ] || { echo "kein Fenster"; exit 1; }
exec 9<>"$FIFO"; send(){ printf '%s\n\n' "$1" >&9; }
python3 "$X" movewin "$WID" 0 0; python3 "$X" raise "$WID"; python3 "$X" focus "$WID"; sleep 1
mark(){ echo "$(date +%s.%N) $1" >> markers.txt; }
lastblit(){ grep -a CURSORBLIT run.log | tail -1; }
shot(){ ffmpeg -loglevel error -f x11grab -video_size 2560x1920 -i $DISP -frames:v 1 -y "$RUN/$1" >/dev/null 2>&1; }
send "setvar 65 109"; sleep 1; send "key m"; sleep 3
mark MENU; echo "MENU_LAST=$(lastblit)" >> markers.txt; shot menu.png
python3 "$X" click 1048 1132; sleep 2.5
mark QUIT; echo "QUIT_LAST=$(lastblit)" >> markers.txt; shot quit.png
python3 "$X" move 1600 1200; sleep 1.5
mark MOVED; echo "MOVED_LAST=$(lastblit)" >> markers.txt; shot moved.png
python3 "$X" click 880 1020
EXITED=0
for i in $(seq 1 20); do kill -0 $PID 2>/dev/null || { EXITED=1; break; }; sleep 0.5; done
[ $EXITED -eq 0 ] && kill -9 $PID 2>/dev/null
wait $PID; RC=$?
echo "EXITED=$EXITED RC=$RC" >> markers.txt
cat markers.txt
