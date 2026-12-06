#!/usr/bin/env bash
# Issue #53w: Rechtsklick-Pfad. Spielstand 99 (4 Objekte) laden, Brett schliessen,
# nach Raum 9 wechseln (nichtleeres Inventar wie im Melderfall), dort inv-Kontrolle
# und drei Rechtsklicks; danach Raum 22 Feld 51/52. Nur Messung, kein Code.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue53/w
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
if ls "$RUN"/dumps/*.ppm >/dev/null 2>&1 || [ -f "$RUN/hd_state.log" ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"
  mv "$RUN"/dumps/*.ppm "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/dumps/cam.txt "$RUN"/dumps/frames.txt "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/hd_state.log "$RUN"/run.log "$RUN"/summary.txt "$RUN"/steps.txt "$ARCH"/ 2>/dev/null || true
fi
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt steps.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_SKIP=1 HD_TRACE_INVKEY=1 \
  HD_TRACE_INVBOARD=1 HD_CAPTURE_INV=1 HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=0 \
  HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=2 HD_DUMP_DIR="$RUN/dumps" \
  HD_EXIT_AFTER=1000000 \
  timeout -k 5 300 "$BIN" --config="$INI" --path="$LANE/game" comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 6
exec 9<>"$FIFO" || exit 1
sleep 6
field(){ echo "$1" | sed -n "s/.*$2=\([0-9-]*\).*/\1/p"; }
lastentry(){ grep -a 'INVKEY exec entry' hd_state.log 2>/dev/null | tail -1; }
lastinv(){ grep -a 'FRAMESTATE' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*inv=\([0-9]*\).*/\1/p'; }
lastroom(){ grep -a 'INVBOARD obj114' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*room=\([0-9]*\).*/\1/p'; }
lastidx(){ D=$(ls dumps/h*.ppm 2>/dev/null | tail -1); [ -n "$D" ] && basename "$D" .ppm | sed 's/^h//'; }
mark(){ printf '%-22s idx=%s inv=%s room=%s ego=%s\n' "$1" "$(lastidx)" "$(lastinv)" "$(lastroom)" \
  "$(grep -a 'JEV EGO' hd_state.log|tail -1|sed 's/.*JEV EGO: //')" | tee -a summary.txt; }
send(){ printf '%s\n\n' "$1" >&9; }

# Ladeversuch abwarten
deadline=$((SECONDS+70)); LOADED=0
while [ $SECONDS -lt $deadline ]; do
  sleep 2; LL=$(lastentry); RM=$(field "$LL" room)
  if [ -n "$RM" ] && [ "$RM" != "87" ] && echo "$LL" | grep -q 'userPut=[1-9]'; then LOADED=1; break; fi
done
[ "$LOADED" = 1 ] || { echo "RESULT n/a load"; mark load_na; exit 3; }
mark loaded
send "var 57"; sleep 1; send "dump"; sleep 2; mark loaded_dump
send "inv close"; sleep 4; mark closed14
send "room 9"; sleep 6; mark room9
send "var 57"; sleep 1; send "dump"; sleep 2; mark room9_dump

# 1) inv-Kontrolle in Raum 9
send "inv"; sleep 4; send "var 57"; sleep 1; mark inv_open
send "inv close"; sleep 5; mark inv_close

# 2) drei Rechtsklicks (Brett vorher jeweils zu)
send "rclick 173 318"; sleep 4; mark rclick_guybrush
send "inv close"; sleep 4; mark after_guybrush
send "rclick 100 400"; sleep 4; mark rclick_boden
send "inv close"; sleep 4; mark after_boden
send "rclick 396 364"; sleep 4; mark rclick_objekt_hook
send "inv close"; sleep 4; mark after_objekt

# 3) Raum 22, Feld 51 und 52
send "room 22"; sleep 7; mark room22
send "click 380 420"; sleep 5; mark feld51_click
send "rclick 380 420"; sleep 4; mark feld51_rclick
send "inv close"; sleep 4
send "rclick 320 2"; sleep 4; mark feld51_rclick_top
send "dump"; sleep 2; mark feld51_dump
send "inv close"; sleep 4
send "click 600 380"; sleep 5; mark feld52_click
send "rclick 600 380"; sleep 4; mark feld52_rclick
send "inv close"; sleep 4
send "rclick 320 2"; sleep 4; mark feld52_rclick_top
send "dump"; sleep 2; mark feld52_dump
send "inv close"; sleep 3
echo DONE | tee -a summary.txt
