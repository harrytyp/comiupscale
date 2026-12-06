#!/usr/bin/env bash
# Issue #53v: Fass im Bild bei Feld 52 vor/nach dem Oeffnen des HD-Inventarbretts.
# Aufruf: run_53v.sh
#
# Ablauf: Spielstand 99, Brett in Raum 14 mit Taste i schliessen, room 22,
# Feld 52 (Nachbar rechts von Feld 51; Koordinate 600,380 aus run_53s2/53s3/53s4),
# dump (Brett zu), rclick 320 2, warten, dump (Brett offen). Danach in derselben
# Sitzung Brett mit i schliessen, Feld 51 (walk 380 420), dump, rclick, dump als
# Kontrolle der Items aus 53u.
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue53/run_53v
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
lastcam(){ grep -a '^#cam' dumps/cam.txt 2>/dev/null|tail -1; }
for i in $(seq 1 40); do sleep 2; R=$(lastroom); [ -n "$R" ] && [ "$R" != 87 ] && break; done
echo "LOADED room=$R inv=$(lastinv) active=$(lastact)"; sleep 3
# Brett noch in Raum 14 schliessen (dort funktioniert die Taste i).
for k in 1 2 3 4 5; do [ "$(lastinv)" = 0 ] && break; printf 'key i\n\n' >&9; sleep 2; done
echo "CLOSED14 inv=$(lastinv) active=$(lastact)"
printf 'room 22\n\n' >&9
for i in $(seq 1 30); do sleep 1; R=$(lastroom); [ "$R" = 22 ] && break; done
echo "JUMPED room=$R inv=$(lastinv) active=$(lastact)"; sleep 3
for k in 1 2 3 4 5; do [ "$(lastinv)" = 0 ] && break; printf 'key i\n\n' >&9; sleep 2; done
echo "CLOSED22 inv=$(lastinv) active=$(lastact)"

dump_pair(){
  # $1 = Zustand, $2 = Feld, $3 = x, $4 = y, $5 = Variablenname fuer Dumpindex
  printf 'dump\n\n' >&9; sleep 2
  D=$(ls dumps/h*.ppm 2>/dev/null|tail -1); IDX=${D##*h}; IDX=${IDX%.ppm}
  printf '%s field=%s pos=%s,%s dump=%s inv=%s active=%s room=%s ego=%s\n' \
    "$1" "$2" "$3" "$4" "$IDX" "$(lastinv)" "$(lastact)" "$(lastroom)" \
    "$(grep -a 'JEV EGO' hd_state.log|tail -1|sed 's/.*JEV EGO: //')" | tee -a summary.txt
  printf -v "$5" '%s' "$IDX"
}

# --- Feld 52: Nachbarplatz rechts von Feld 51 (Koordinate aus 53s2/53s3/53s4) ---
printf 'walk 600 380\n\n' >&9; sleep 6
dump_pair pre52 52 600 380 PRE52
printf 'rclick 320 2\n\n' >&9; sleep 5
dump_pair post52 52 600 380 POST52

# --- Kontrolle Feld 51: Items aus 53u muessen weiter sichtbar sein ---
for k in 1 2 3 4 5; do [ "$(lastinv)" = 0 ] && break; printf 'key i\n\n' >&9; sleep 2; done
echo "CLOSED52 inv=$(lastinv) active=$(lastact)"
printf 'walk 380 420\n\n' >&9; sleep 6
dump_pair pre51 51 380 420 PRE51
printf 'rclick 320 2\n\n' >&9; sleep 5
dump_pair post51 51 380 420 POST51
echo "DONE"
