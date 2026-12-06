#!/usr/bin/env bash
# Issue #53aa Zusatztest: Raum 9 mit nicht-leerem Inventar.
# Slot 99 laden (Raum 14, 4 Inventarobjekte), dann per FIFO "room 9" wechseln
# und die I-Taste druecken. Nur Messung, kein Codefix.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue53/aa/run_room9_with_items
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN"
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVKEY=1 HD_TRACE_INVOPEN=1 HD_TRACE_INVBOARD=1 \
  HD_LOAD_SLOT=99 HD_EXIT_AFTER=1000000 \
  timeout -k 5 180 "$BIN" --config="$INI" --path="$LANE/game" comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 6
exec 9<>"$FIFO" || exit 1

send(){ printf '%s\n\n' "$1" >&9; }
state(){ grep -a "$1" hd_state.log 2>/dev/null | tail -1; }
# 1) Auf geladenes Slot 99 warten (Raum 14, Inventar count=4).
for i in $(seq 1 60); do
  if state 'JEV INVTICK: count=4' | grep -q 'room=14'; then break; fi
  sleep 1
done
state 'JEV INVTICK: count=4' > loaded.txt
# 2) Inventar ggf. schliessen, damit der I-Druck oeffnet statt schliesst.
send "inv close"; sleep 3
# 3) Raum 9 betreten; Inventar bleibt erhalten.
send "room 9"
for i in $(seq 1 40); do
  if state 'INVBOARD obj114' | grep -q 'room=9'; then break; fi
  sleep 1
done
sleep 3
state 'JEV INVTICK: count=' > before_key.txt
# 4) I-Taste wie in 53x.
send "keyh i"; sleep 1
send "key i"; sleep 8
state 'JEV INVTICK: count=' > after_key.txt
state 'INVBOARD obj114' > after_key_board.txt
grep -a 'runScript n=46 \|READ var=126 \|WRITE var=312 \|runScript n=52 \|startScript script=50 \|runScript n=50 ' hd_state.log > script46_trace.txt || true
grep -a 'INVBOARD obj114\|INVBOARD overlay' hd_state.log > board_trace.txt || true
grep -a 'INVKEY input area=' hd_state.log > input_trace.txt || true
