#!/usr/bin/env bash
# Issue #53u: Zeichenreihenfolge Brett/Items im geoeffneten HD-Inventar.
# Aufruf:
#   run_53u.sh            Hauptlauf (Raum 22, Feld 51, Rechtsklick oeffnet Brett)
#   run_53u.sh closed     Kontrolle geschlossenes Inventar (nur Laden + room 22)
#   run_53u.sh nortclick  Kontrolle: wie Hauptlauf, aber ohne finalen Rechtsklick
set -u
LANE=/opt/data/worktrees/comi-b
BASE=$LANE/reports/konform/issue53/run_53u
MODE=${1:-field}
if [ "$MODE" = closed ]; then RUN=$BASE/closed
elif [ "$MODE" = nortclick ]; then RUN=$BASE/nortclick
else RUN=$BASE; fi
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
if ls "$RUN"/dumps/*.ppm >/dev/null 2>&1 || [ -f "$RUN/hd_state.log" ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"
  mv "$RUN"/dumps/*.ppm "$ARCH"/ 2>/dev/null||true; mv "$RUN"/dumps/cam.txt "$RUN"/dumps/frames.txt "$ARCH"/ 2>/dev/null||true
  mv "$RUN"/hd_state.log "$RUN"/run.log "$RUN"/summary.txt "$ARCH"/ 2>/dev/null||true
fi
cd "$RUN" || exit 1; rm -f "$FIFO" hd_state.log run.log summary.txt; mkfifo "$FIFO"
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_SKIP=1 HD_TRACE_INVKEY=1 \
  HD_TRACE_INVBOARD=1 HD_TRACE_INVVERBS=1 HD_CAPTURE_INV=1 \
  HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=22 HD_DUMP_SEQ=1 HD_DUMP_REF=1 \
  HD_CAPTURE_STEP=2 HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 \
  timeout -k 5 300 "$BIN" --config="$INI" --path=/opt/data/local/comi-hd-repo/release/linux/game comi > run.log 2>&1 &
PID=$!; cleanup(){ exec 9>&- 2>/dev/null||true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }; trap cleanup EXIT
sleep 6; exec 9<>"$FIFO" || exit 1; sleep 6
lastinv(){ grep -a 'FRAMESTATE' hd_state.log 2>/dev/null|tail -1|sed -n 's/.*inv=\([0-9]*\).*/\1/p'; }
lastroom(){ grep -a 'INVBOARD obj114' hd_state.log 2>/dev/null|tail -1|sed -n 's/.*room=\([0-9]*\).*/\1/p'; }
lastact(){ grep -a 'INVBOARD obj114' hd_state.log 2>/dev/null|tail -1|sed -n 's/.*invActive=\([0-9]*\).*/\1/p'; }
for i in $(seq 1 40); do sleep 2; R=$(lastroom); [ -n "$R" ] && [ "$R" != 87 ] && break; done
echo "LOADED room=$R inv=$(lastinv) active=$(lastact)"; sleep 3

if [ "$MODE" = closed ]; then
  # Kontrolle #52: kein Brett, keine Inventareingabe. Nur room 22 und dumps.
  printf 'room 22\n\n' >&9
  for i in $(seq 1 30); do sleep 1; R=$(lastroom); [ "$R" = 22 ] && break; done
  echo "CLOSED room=$R inv=$(lastinv) active=$(lastact)"; sleep 6
  printf 'dump\n\n' >&9; sleep 2
  printf 'dump\n\n' >&9; sleep 2
  LAST=$(ls dumps/h*.ppm 2>/dev/null|tail -1)
  printf 'closed-only room=%s last_hd=%s inv=%s active=%s\n' "$R" "$(basename "$LAST" 2>/dev/null)" "$(lastinv)" "$(lastact)" | tee -a summary.txt
  exit 0
fi

# Brett noch in Raum 14 schliessen (dort funktioniert die Taste i).
for k in 1 2 3 4 5; do [ "$(lastinv)" = 0 ] && break; printf 'key i\n\n' >&9; sleep 2; done
echo "CLOSED14 inv=$(lastinv) active=$(lastact)"
printf 'room 22\n\n' >&9
for i in $(seq 1 30); do sleep 1; R=$(lastroom); [ "$R" = 22 ] && break; done
echo "JUMPED room=$R inv=$(lastinv) active=$(lastact)"; sleep 3
for k in 1 2 3 4 5; do [ "$(lastinv)" = 0 ] && break; printf 'key i\n\n' >&9; sleep 2; done
echo "CLOSED22 inv=$(lastinv) active=$(lastact)"
# Nur Feld 51 in Raum 22, exakt die Koordinaten aus 53s3/53s4/53t.
printf 'walk 380 420\n\n' >&9; sleep 6
printf 'dump\n\n' >&9; sleep 2
PRE=$(ls dumps/h*.ppm 2>/dev/null|tail -1); PRE_IDX=${PRE##*h}; PRE_IDX=${PRE_IDX%.ppm}
echo "FIELD 51 pos=380,420 pre=$PRE_IDX inv=$(lastinv) active=$(lastact) room=$(lastroom) ego=$(grep -a 'JEV EGO' hd_state.log|tail -1|sed 's/.*JEV EGO: //')"
if [ "$MODE" = nortclick ]; then
  # Kontrolle #52: Inventar ist geschlossen, kein Rechtsklick. Es darf kein
  # Brett-Overlay mehr gezeichnet werden.
  sleep 5
  printf 'dump\n\n' >&9; sleep 2
  POST=$(ls dumps/h*.ppm 2>/dev/null|tail -1); POST_IDX=${POST##*h}; POST_IDX=${POST_IDX%.ppm}
  printf 'nortclick pre=%s post=%s inv=%s active=%s room=%s\n' \
    "$PRE_IDX" "$POST_IDX" "$(lastinv)" "$(lastact)" "$(lastroom)" | tee -a summary.txt
  exit 0
fi
printf 'rclick 320 2\n\n' >&9; sleep 5
printf 'dump\n\n' >&9; sleep 2
POST=$(ls dumps/h*.ppm 2>/dev/null|tail -1); POST_IDX=${POST##*h}; POST_IDX=${POST_IDX%.ppm}
printf 'field=51 pos=380,420 pre=%s post=%s inv_after=%s active=%s room=%s\n' \
  "$PRE_IDX" "$POST_IDX" "$(lastinv)" "$(lastact)" "$(lastroom)" | tee -a summary.txt
