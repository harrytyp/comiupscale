#!/usr/bin/env bash
# Issue #53ab: Inventar in Raum 29 aktiv, HD-Brett nicht sichtbar.
# Aufruf: run_ab.sh <room29|room14>
# Slot 99 laden (Raum 14, 4 Inventarobjekte). Fuer room29 per FIFO nach Raum 29
# wechseln, Inventar schliessen, dann Taste i und Rechtsklick messen. Dumps unter
# run_<modus>/dumps. Nur Messung, kein Verhaltensaenderung im Spielweg.
set -u
MODE=${1:?room29 oder room14}
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue53/ab/run_$MODE
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
# Vorhandene Belege nicht loeschen, sondern in ein Archiv verschieben.
if ls "$RUN"/dumps/*.ppm >/dev/null 2>&1 || [ -f "$RUN/hd_state.log" ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S)
  mkdir -p "$ARCH"
  mv "$RUN"/dumps/*.ppm "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/dumps/cam.txt "$RUN"/dumps/frames.txt "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/hd_state.log "$RUN"/run.log "$ARCH"/ 2>/dev/null || true
fi
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi

CAPROOM=14
[ "$MODE" = "room29" ] && CAPROOM=29
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVKEY=1 HD_TRACE_INVOPEN=1 \
  HD_TRACE_INVBOARD=1 HD_TRACE_SKIP=1 HD_LOAD_SLOT=99 HD_EXIT_AFTER=1000000 \
  HD_CAPTURE_ROOM="$CAPROOM" \
  HD_DUMP_SEQ=1 HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=3 \
  HD_DUMP_DIR="$RUN/dumps" \
  timeout -k 5 240 "$BIN" --config="$INI" --path="$LANE/game" comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 6
exec 9<>"$FIFO" || exit 1

send(){ printf '%s\n\n' "$1" >&9; }
state(){ grep -a "$1" hd_state.log 2>/dev/null | tail -1; }
# 1) Auf Slot 99 warten (Raum 14, Inventar count=4).
for i in $(seq 1 60); do
  if state 'JEV INVTICK: count=4' | grep -q 'room=14'; then break; fi
  sleep 1
done
state 'JEV INVTICK: count=4' > loaded.txt

if [ "$MODE" = "room29" ]; then
  # 2) Inventar schliessen, dann den gemeldeten Raum betreten.
  send "inv close"; sleep 3
  send "room 29"
  for i in $(seq 1 40); do
    if state 'INVBOARD obj114' | grep -q 'room=29'; then break; fi
    sleep 1
  done
  sleep 4
  state 'INVBOARD obj114' > before_key.txt
  # 3) I-Taste wie beim Melder (Inventar aktiv, Brett fehlt).
  send "keyh i"; sleep 1
  send "key i"; sleep 8
  state 'JEV INVTICK: count=' > after_key_inv.txt
  state 'INVBOARD obj114' > after_key_board.txt
  state 'INVBOARD blast obj114' > after_key_blast.txt
  state 'INVBOARD overlay' > after_key_overlay.txt
  grep -a 'INVBOARD obj114\|INVBOARD blast obj114\|INVBOARD overlay\|JEV INVTICK\|JEV HARNESS: INVENTORY' hd_state.log > board_trace_key.txt || true
  grep -a 'INVKEY input area=' hd_state.log > input_trace_key.txt || true
  # 4) Inventar schliessen, dann Rechtsklick (zweiter Melderpfad).
  send "inv close"; sleep 3
  send "rclick 320 2"; sleep 6
  state 'JEV INVTICK: count=' > after_rclick_inv.txt
  state 'INVBOARD obj114' > after_rclick_board.txt
  state 'INVBOARD blast obj114' > after_rclick_blast.txt
  state 'INVBOARD overlay' > after_rclick_overlay.txt
  grep -a 'INVBOARD obj114\|INVBOARD blast obj114\|INVBOARD overlay\|JEV INVTICK\|JEV HARNESS: RIGHT_CLICK' hd_state.log > board_trace_rclick.txt || true
else
  # Raum 14 bleibt geladen: Inventar oeffnen, #52-Gegenprobe.
  send "inv close"; sleep 3
  state 'JEV INVTICK: count=' > before_key.txt
  send "keyh i"; sleep 1
  send "key i"; sleep 8
  state 'JEV INVTICK: count=' > after_key_inv.txt
  state 'INVBOARD obj114' > after_key_board.txt
  state 'INVBOARD blast obj114' > after_key_blast.txt
  state 'INVBOARD overlay' > after_key_overlay.txt
  grep -a 'INVBOARD obj114\|INVBOARD blast obj114\|INVBOARD overlay\|JEV INVTICK' hd_state.log > board_trace_key.txt || true
fi
echo "MODE=$MODE frames=$(ls dumps/h*.ppm 2>/dev/null | wc -l)"
