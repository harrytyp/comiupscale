#!/usr/bin/env bash
# Vorlage: reports/konform/issue62/measure_final2.sh (unveraendert), fuer Lane comi-b angepasst.
# Ablauf: Save-Slot 3 -> Raum 9 -> setvar 65 109 + Taste m -> Klick Quit (262,283 Spiel)
# -> Ja/Nein-Rueckfrage fotografieren -> Maus bewegen -> Klick No (420,255 Spiel) schliesst Prompt.
set -u
TAG=${1:?tag}
DISP=${DISP:-:102}
export DISPLAY=$DISP
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue65b/$TAG
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=$LANE/reports/konform/issue65b/scummvm_issue65.ini
X=$LANE/reports/konform/issue65b/xtest.py
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/saves"; cp -n /opt/data/local/comi-hd-repo/release/linux/saves/comi.s03 "$RUN/saves"/ 2>/dev/null
cd "$RUN" || exit 1
ln -sfn /opt/data/local/comi-hd-repo/game game; ln -sfn /opt/data/local/comi-hd-repo/hd hd
rm -f hd_state.log run.log markers.txt "$FIFO"; mkfifo "$FIFO"
# Eigenes Xvfb, falls keins auf $DISP laeuft (nur dann am Ende beenden)
XVFB_PID=""
if ! DISPLAY=$DISP xdpyinfo >/dev/null 2>&1; then
  Xvfb $DISP -screen 0 2560x1920x24 -ac > xvfb.log 2>&1 &
  XVFB_PID=$!
  for i in $(seq 1 20); do DISPLAY=$DISP xdpyinfo >/dev/null 2>&1 && break; sleep 0.5; done
fi
DISPLAY=$DISP JEV_CMD_FIFO="$FIFO" HD_LOAD_SLOT=3 HD_EXIT_AFTER=1000000 \
  "$BIN" --config="$INI" --savepath="$RUN/saves" --path=game comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null; kill -9 $PID 2>/dev/null; wait $PID 2>/dev/null; [ -n "$XVFB_PID" ] && kill $XVFB_PID 2>/dev/null; }
trap cleanup EXIT
for i in $(seq 1 40); do grep -aq 'ROOM CHANGE: entering room 9' hd_state.log && break; sleep 1; done
sleep 3
WID=$(DISPLAY=$DISP xwininfo -root -tree | grep -o '0x[0-9a-f]* "The Curse of Monkey Island"' | head -1 | cut -d' ' -f1)
[ -n "$WID" ] || { echo "kein Fenster"; echo "XVFB_PID=$XVFB_PID PID=$PID" >> markers.txt; exit 1; }
exec 9<>"$FIFO"; send(){ printf '%s\n\n' "$1" >&9; }
python3 "$X" movewin "$WID" 0 0; python3 "$X" raise "$WID"; python3 "$X" focus "$WID"; sleep 1
mark(){ echo "$(date +%s.%N) $1 FRAMESTATE_COUNT=$(grep -ac FRAMESTATE hd_state.log 2>/dev/null) LAST_FRAMESTATE=$(grep -a FRAMESTATE hd_state.log 2>/dev/null | tail -1)" >> markers.txt; }
lastblit(){ grep -a CURSORBLIT run.log | tail -1; }
shot(){ ffmpeg -loglevel error -f x11grab -video_size 2560x1920 -i $DISP -frames:v 1 -y "$RUN/$1" >/dev/null 2>&1; }
mark START
send "setvar 65 109"; sleep 1; sleep 3
mark MENU; echo "MENU_LAST=$(lastblit)" >> markers.txt; shot menu.png
python3 "$X" keydown Control_L; python3 "$X" key q; python3 "$X" keyup Control_L; sleep 2.5
mark QUIT_PROMPT; echo "QUIT_LAST=$(lastblit)" >> markers.txt; shot quit_prompt.png
python3 "$X" move 1600 1200; sleep 1.5
mark MOVED; echo "MOVED_LAST=$(lastblit)" >> markers.txt; shot moved.png
sleep 4
mark MOVED_WAIT4
# No-Button: Spielkoord (420,255) -> X (1680,1020); schliesst Prompt ohne Quit
python3 "$X" click 1680 1020; sleep 3
mark AFTER_NO; echo "AFTERNO_LAST=$(lastblit)" >> markers.txt; shot after_no.png
sleep 3
mark AFTER_WAIT
echo "RUN_LOG_TAIL:" >> markers.txt; tail -20 run.log >> markers.txt
kill -9 $PID 2>/dev/null; wait $PID 2>/dev/null; echo "RC=$?" >> markers.txt
trap - EXIT; cleanup
cat markers.txt
