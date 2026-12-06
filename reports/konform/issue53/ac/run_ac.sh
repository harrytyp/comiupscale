#!/usr/bin/env bash
# Issue #53ac: Ist das Inventarbrett in Raum 22 mit dem gemergten Stand
# (5d5f62be) messbar sichtbar, und werden die Items gezeichnet?
# Vorlage: issue53/ab/run_ab.sh, auf Raum 22 umgestellt.
# Ablauf: Slot 99 laden (Raum 14, 4 Items), Brett dort schliessen, per FIFO
# nach Raum 22, dann Taste i und Rechtsklick 320 2 messen (Melderpfade).
# Nur Messung, keine Verhaltensaenderung im Spielweg.
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue53/ac
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
GAME=/opt/data/local/comi-hd-repo/release/linux/game
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
# Vorhandene Belege nicht loeschen, sondern in ein Archiv verschieben.
if ls "$RUN"/dumps/*.ppm >/dev/null 2>&1 || [ -f "$RUN/hd_state.log" ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S)
  mkdir -p "$ARCH"
  mv "$RUN"/dumps/*.ppm "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/dumps/cam.txt "$RUN"/dumps/frames.txt "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/hd_state.log "$RUN"/run.log "$RUN"/summary.txt "$ARCH"/ 2>/dev/null || true
fi
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVKEY=1 HD_TRACE_INVOPEN=1 \
  HD_TRACE_INVBOARD=1 HD_TRACE_SKIP=1 HD_LOAD_SLOT=99 HD_EXIT_AFTER=1000000 \
  HD_CAPTURE_ROOM=22 \
  HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=3 \
  HD_DUMP_DIR="$RUN/dumps" \
  timeout -k 5 300 "$BIN" --config="$INI" --path="$GAME" comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 6
exec 9<>"$FIFO" || exit 1

send(){ printf '%s\n\n' "$1" >&9; }
state(){ grep -a "$1" hd_state.log 2>/dev/null | tail -1; }
lastinv(){ grep -a 'FRAMESTATE' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*inv=\([0-9]*\).*/\1/p'; }
lastroom(){ state 'INVBOARD obj114' | sed -n 's/.*room=\([0-9]*\).*/\1/p'; }
lastact(){ state 'INVBOARD obj114' | sed -n 's/.*invActive=\([0-9]*\).*/\1/p'; }
lastdump(){ D=$(ls dumps/h*.ppm 2>/dev/null | tail -1); IDX=${D##*h}; printf '%s' "${IDX%.ppm}"; }
dump_now(){ send "dump"; sleep 2; lastdump; }
wait_inv_open(){
  for i in $(seq 1 30); do
    if [ "$(lastinv)" = 1 ] || [ "$(lastact)" = 1 ]; then return 0; fi
    sleep 1
  done
  return 1
}

# 1) Auf Slot 99 warten (Raum 14, Inventar count=4).
for i in $(seq 1 60); do
  if state 'JEV INVTICK: count=4' | grep -q 'room=14'; then break; fi
  sleep 1
done
state 'JEV INVTICK: count=4' > loaded.txt

# 2) Inventar in Raum 14 schliessen, dann den gemeldeten Raum betreten.
send "inv close"; sleep 3
send "room 22"
for i in $(seq 1 40); do
  if [ "$(lastroom)" = 22 ]; then break; fi
  sleep 1
done
sleep 4
PRE=$(dump_now)
printf 'pre_room22 dump=%s inv=%s active=%s room=%s\n' "$PRE" "$(lastinv)" "$(lastact)" "$(lastroom)" | tee -a summary.txt

# 3) I-Taste wie beim Melder (Inventar aktiv, Brett sichtbar?).
send "keyh i"; sleep 1
send "key i"
wait_inv_open; sleep 3
POSTK=$(dump_now)
state 'INVBOARD obj114' > after_key_board.txt
state 'INVBOARD blast obj114' > after_key_blast.txt
state 'INVBOARD overlay' > after_key_overlay.txt
grep -a 'INVBOARD obj114\|INVBOARD blast obj114\|INVBOARD overlay\|JEV INVTICK\|JEV HARNESS: INVENTORY' hd_state.log > board_trace_key.txt || true
printf 'key_i dump_before=%s dump_after=%s inv=%s active=%s room=%s\n' "$PRE" "$POSTK" "$(lastinv)" "$(lastact)" "$(lastroom)" | tee -a summary.txt

# 4) Inventar schliessen, dann Rechtsklick (zweiter Melderpfad).
for k in 1 2 3 4 5; do [ "$(lastinv)" = 0 ] && break; send "key i"; sleep 2; done
send "inv close"; sleep 3
send "rclick 320 2"
wait_inv_open; sleep 3
POSTR=$(dump_now)
state 'INVBOARD obj114' > after_rclick_board.txt
state 'INVBOARD blast obj114' > after_rclick_blast.txt
state 'INVBOARD overlay' > after_rclick_overlay.txt
grep -a 'INVBOARD obj114\|INVBOARD blast obj114\|INVBOARD overlay\|JEV INVTICK\|JEV HARNESS: RIGHT_CLICK' hd_state.log > board_trace_rclick.txt || true
printf 'rclick dump_before=%s dump_after=%s inv=%s active=%s room=%s\n' "$PRE" "$POSTR" "$(lastinv)" "$(lastact)" "$(lastroom)" | tee -a summary.txt

echo "DONE frames=$(ls dumps/h*.ppm 2>/dev/null | wc -l)"
