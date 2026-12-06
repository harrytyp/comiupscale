#!/usr/bin/env bash
# Issue #54f: Koch-Oel in Raum 26 nach dem Schliessen des Inventars.
# Basis origin/main = c7d78fb9. Ein ScummVM-Prozess, Slot 99.
# Ablauf: Slot 99 laden, Inventar ggf. schliessen, per FIFO `room 26`,
# ~15 Frames warten, Dump inv=0; Taste i, warten bis inv=1, Dump; Taste i
# (Fallback `inv close`), warten bis inv=0, Dump. Je >=8 Frames Abstand.
# Nur Messung, kein Codefix. Aufruf: bash run_54f.sh
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue54/run_54f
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
# Saubere Vorlage (HD_DUMP_CLEAN) landet in einem festen Pfad und wird je Raum
# einmal neu geschrieben; nach jedem Raum hierher kopieren.
CLEAN=/opt/data/projects/comi-hd/work/dumps/hd_clean_full.ppm
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVKEY=1 HD_TRACE_INVBOARD=1 \
  HD_TRACE_INVOPEN=1 HD_CAPTURE_INV=1 HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=0 \
  HD_TRACE_OBJ=1 HD_TRACE_DRAW=1 HD_DUMP_CLEAN=1 \
  HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 HD_DUMP_DIR="$DUMPS" \
  HD_DUMP_CLEAN=1 HD_DUMP_BG=1 HD_EXIT_AFTER=1000000 \
  timeout -k 5 300 "$BIN" --config="$INI" --path=/opt/data/local/comi-hd-repo/game comi > run.log 2>&1 &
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
# Frames zwischen zwei Dump-Indizes (Bildfolge laeuft mit Schritt 3).
framegap(){ local a=$1 b=$2; echo $(( (10#$b - 10#$a) * 3 )); }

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
  for ATT in 1 2 3 4 5; do
    send "key i"
    waitinv 0 8 && break
  done
  mark baseline_closed
fi

# 2) Raumwechsel per FIFO in Raum 26.
send "room 26"
deadline=$((SECONDS+30)); SWITCHED=0
while [ $SECONDS -lt $deadline ]; do
  sleep 1
  if [ "$(lastroom)" = "26" ] && [ "$(curroom)" = "26" ]; then SWITCHED=1; break; fi
done
[ "$SWITCHED" = 1 ] || { echo "RESULT n/a room26"; mark room26_na; exit 4; }
# ~15 Frames setzen lassen.
sleep 5
cp -f "$CLEAN" "$RUN/hd_clean_room26.ppm" 2>/dev/null || true
mark room26_ready

# 3a) Raum 26, Inventar geschlossen (inv=0): Dump.
send "dump"; sleep 2
PRE26=$(lastidx); PRE26_INV=$(lastinv)

# 3b) Inventar per Taste i oeffnen, warten bis inv=1, >=8 Frames, Dump.
send "key i"
waitinv 1 15 || true
sleep 5
send "dump"; sleep 2
OPEN26=$(lastidx); OPEN26_INV=$(lastinv)
mark room26_open

# 3c) Inventar wieder schliessen (Taste i, Fallback `inv close`), warten bis inv=0, Dump.
CLOSEMETHOD=key_i
send "key i"
if ! waitinv 0 12; then
  CLOSEMETHOD="inv_close"
  send "inv close"
  waitinv 0 12 || true
fi
sleep 5
send "dump"; sleep 2
CLOSE26=$(lastidx); CLOSE26_INV=$(lastinv)
mark room26_closed

GAP_OPEN_CLOSE=$(framegap "$OPEN26" "$CLOSE26")
printf 'room=26 pre_idx=%s open_idx=%s close_idx=%s pre_inv=%s open_inv=%s close_inv=%s close_method=%s gap_open_close_frames=%s\n' \
  "$PRE26" "$OPEN26" "$CLOSE26" "$PRE26_INV" "$OPEN26_INV" "$CLOSE26_INV" "$CLOSEMETHOD" "$GAP_OPEN_CLOSE" >> summary.txt
echo "RESULT room26 pre=$PRE26 open=$OPEN26 close=$CLOSE26 pre_inv=$PRE26_INV open_inv=$OPEN26_INV close_inv=$CLOSE26_INV method=$CLOSEMETHOD gap=$GAP_OPEN_CLOSE"
