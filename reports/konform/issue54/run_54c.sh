#!/usr/bin/env bash
# Issue #54: Verschwindet das Fass in Raum 22 beim Oeffnen des Inventars?
# Slot 99 laden (Raum 14), Inventar schliessen, per FIFO `room 22` wechseln,
# ~15 Frames warten, Dump vorher; Inventar per Taste i oeffnen, 20 Frames warten,
# Dump nachher. HD- und 8-Bit-Bildfolge getrennt aufnehmen.
# Nur Messung, kein Codefix. Aufruf: bash run_54c.sh
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue54/run_54c
DUMPS=$RUN/dumps
GLOBAL=/opt/data/projects/comi-hd/work/dumps/hd_seq
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$DUMPS"
# Eigene Bilder nicht loeschen, sondern archivieren.
if ls "$DUMPS"/*.ppm >/dev/null 2>&1 || [ -f "$DUMPS/cam.txt" ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"
  mv "$DUMPS"/*.ppm "$DUMPS"/cam.txt "$DUMPS"/frames.txt "$ARCH"/ 2>/dev/null || true
fi
# Globale Bildfolge wegraeumen (verschieben, nicht loeschen), damit nur dieser Lauf zaehlt.
if ls "$GLOBAL"/*.ppm >/dev/null 2>&1 || [ -f "$GLOBAL/cam.txt" ]; then
  GARCH=$RUN/global_archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$GARCH"
  mv "$GLOBAL"/*.ppm "$GLOBAL"/cam.txt "$GLOBAL"/frames.txt "$GARCH"/ 2>/dev/null || true
fi
# Vorhandene Vergleichsvorlage nur kopieren (nicht anfassen); HD_DUMP_CLEAN legt
# fuer Raum 22 eine eigene ab.
CLEAN=/opt/data/projects/comi-hd/work/dumps/hd_clean_full.ppm
[ -f "$CLEAN" ] && cp -f "$CLEAN" "$RUN/hd_clean_full_before.ppm"
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVKEY=1 HD_TRACE_INVBOARD=1 \
  HD_TRACE_INVOPEN=1 HD_CAPTURE_INV=1 HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=0 \
  HD_TRACE_OBJ=1 HD_TRACE_DRAW=1 HD_DUMP_CLEAN=1 \
  HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 HD_DUMP_DIR="$DUMPS" \
  HD_DUMP_CLEAN=1 HD_DUMP_BG=1 HD_EXIT_AFTER=1000000 \
  timeout -k 5 260 "$BIN" --config="$INI" --path=/opt/data/local/comi-hd-repo/game comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 6
exec 9<>"$FIFO" || exit 1
sleep 6

send(){ printf '%s\n\n' "$1" >&9; }
lastentry(){ grep -a 'INVKEY exec entry' hd_state.log 2>/dev/null | tail -1; }
field(){ echo "$1" | sed -n "s/.*$2=\([0-9-]*\).*/\1/p"; }
lastinv(){ grep -a 'FRAMESTATE' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*inv=\([0-9]*\).*/\1/p'; }
lastidx(){ D=$(ls "$DUMPS"/h*.ppm 2>/dev/null | sort | tail -1); [ -n "$D" ] && basename "$D" .ppm | sed 's/^h//' || echo ""; }
lastroom(){ grep -a 'ROOM CHANGE: entering room' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*entering room \([0-9]*\).*/\1/p'; }
curroom(){ grep -a 'step2info:' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*curRoom=\([0-9]*\).*/\1/p'; }
mark(){ printf '%-20s idx=%s inv=%s room=%s cur=%s\n' "$1" "$(lastidx)" "$(lastinv)" "$(lastroom)" "$(curroom)" | tee -a summary.txt; }
waitinv(){ # waitinv <ziel> <maxsek>
  local z=$1 t=$((SECONDS+$2))
  while [ $SECONDS -lt $t ]; do [ "$(lastinv)" = "$z" ] && return 0; sleep 1; done
  return 1
}

# 1) Laden abwarten.
deadline=$((SECONDS+80)); LOADED=0
while [ $SECONDS -lt $deadline ]; do
  sleep 2; LL=$(lastentry); RM=$(field "$LL" room)
  if [ -n "$RM" ] && [ "$RM" != "87" ] && echo "$LL" | grep -q 'userPut=[1-9]'; then LOADED=1; break; fi
done
[ "$LOADED" = 1 ] || { echo "RESULT n/a load"; mark load_na; exit 3; }
mark loaded

# Slot 99 kommt ggf. mit offenem Inventar. Erst 6 s setzen lassen, dann schliessen.
if [ "$(lastinv)" = "1" ]; then
  sleep 6
  for ATT in 1 2 3 4; do
    send "key i"
    waitinv 0 8 && break
  done
  mark baseline_closed
fi

# 2) Raumwechsel per FIFO in Raum 22, dann ~15 Frames setzen lassen.
send "room 22"
deadline=$((SECONDS+30)); SWITCHED=0
while [ $SECONDS -lt $deadline ]; do
  sleep 1
  if [ "$(lastroom)" = "22" ] && [ "$(curroom)" = "22" ]; then SWITCHED=1; break; fi
done
[ "$SWITCHED" = 1 ] || { echo "RESULT n/a room22"; mark room22_na; exit 4; }
sleep 5
mark room22_ready

# 3) Dump vorher.
send "dump"; sleep 2
mark pre_open
PRE_IDX=$(lastidx); PRE_INV=$(lastinv)

# 4) Inventar per Taste i oeffnen, dann 20 Frames warten.
send "key i"
waitinv 1 15 || true
sleep 5
send "dump"; sleep 2
mark post_open
POST_IDX=$(lastidx); POST_INV=$(lastinv)

printf 'room=22 pre_idx=%s post_idx=%s pre_inv=%s post_inv=%s\n' \
  "$PRE_IDX" "$POST_IDX" "$PRE_INV" "$POST_INV" >> summary.txt
echo "RESULT room=22 pre=$PRE_IDX post=$POST_IDX pre_inv=$PRE_INV post_inv=$POST_INV"
