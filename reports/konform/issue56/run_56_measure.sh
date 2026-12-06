#!/usr/bin/env bash
# Issue #56 Messlauf: Inventar oeffnen, Item per useobj anhaengen (Fallback:
# zwei Klicks), dann HD/8-Bit-Paar desselben Frames aufnehmen. Nur Messung.
set -u
LANE=/opt/data/worktrees/comi-b
SLOT=${1:-99}
ROOM=${2:-22}
RUN=$LANE/reports/konform/issue56
DUMPS=$RUN/dumps
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$DUMPS"
if ls "$DUMPS"/*.ppm >/dev/null 2>&1 || [ -f "$RUN/hd_state.log" ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"
  mv "$DUMPS"/*.ppm "$DUMPS"/cam.txt "$DUMPS"/frames.txt "$ARCH"/ 2>/dev/null || true
  mv "$RUN/hd_state.log" "$RUN"/run.log "$RUN"/summary.txt "$ARCH"/ 2>/dev/null || true
fi
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null 2>&1; then echo "FEHLER: scummvm laeuft"; exit 3; fi

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_SKIP=1 HD_TRACE_INVKEY=1 \
  HD_TRACE_INVBOARD=1 HD_TRACE_INVVERBS=1 HD_TRACE_CURSOR=1 HD_TRACE_CURSOR_RGB=1 \
  HD_LOAD_SLOT="$SLOT" HD_CAPTURE_ROOM="$ROOM" HD_DUMP_SEQ=1 HD_DUMP_REF=1 \
  HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=2 \
  HD_DUMP_DIR="$DUMPS" HD_EXIT_AFTER=1000000 \
  timeout -k 5 300 "$BIN" --config="$INI" \
  --path=/opt/data/local/comi-hd-repo/release/linux/game comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 6; exec 9<>"$FIFO" || exit 1; sleep 6
send(){ printf '%s\n\n' "$1" >&9; }
lastinv(){ grep -a 'FRAMESTATE' hd_state.log 2>/dev/null|tail -1|sed -n 's/.*inv=\([0-9]*\).*/\1/p'; }
lastroom(){ grep -a 'INVBOARD obj114' hd_state.log 2>/dev/null|tail -1|sed -n 's/.*room=\([0-9]*\).*/\1/p'; }
lastcur(){ grep -a 'CURSOR_ITEM obj=' hd_state.log 2>/dev/null|tail -1; }
lastidx(){ D=$(ls "$DUMPS"/h*.ppm 2>/dev/null|sort|tail -1); [ -n "$D" ] && basename "$D" .ppm|sed 's/^h//' || echo ""; }
mark(){ printf '%-22s idx=%s inv=%s room=%s cur=[%s]\n' "$1" "$(lastidx)" "$(lastinv)" "$(lastroom)" "$(lastcur)" | tee -a summary.txt; }
waitinv(){ local z=$1 t=$((SECONDS+$2)); while [ $SECONDS -lt $t ]; do [ "$(lastinv)" = "$z" ] && return 0; sleep 1; done; return 1; }

for i in $(seq 1 45); do sleep 2; R=$(lastroom); [ "$R" = "$ROOM" ] && break; done
mark loaded
sleep 3

# Inventar per FIFO-Kommando oeffnen (nicht Taste i). Nur bei inv=0 senden.
if [ "$(lastinv)" != "1" ]; then send "inv"; waitinv 1 10 || true; sleep 2; fi
mark inv_requested
send "dump"; sleep 2
mark inv_dump
grep -a 'JEV INVTICK' hd_state.log | tail -1 | tee -a summary.txt
grep -a 'JEV INVPOS' hd_state.log | tail -8 | tee -a summary.txt
grep -a 'JEV INVOBJ' hd_state.log | tail -8 | tee -a summary.txt

# Schritt 3: useobj fuer jedes Inventarobjekt, dann CURSOR_ITEM pruefen.
OBJS=$(grep -a 'JEV INVTICK' hd_state.log | tail -1 | sed -n 's/.*objs=//p' | tr ',' ' ')
echo "TRY_USE $OBJS" | tee -a summary.txt
for O in $OBJS; do
  send "useobj $O"; sleep 2
  C=$(lastcur)
  echo "USE obj=$O inv=$(lastinv) cur=[$C]" | tee -a summary.txt
  echo "$C" | grep -qE "CURSOR_ITEM obj=$O " && { echo "USE_HIT obj=$O"; break; }
done

# Schritt 4: Falls useobj nicht wirkt, genau zwei Klicks auf Brettfelder.
ATT=0
if ! echo "$(lastcur)" | grep -qE 'CURSOR_ITEM obj=(10[6-9]|1[1-9][0-9]|2[0-9][0-9]) '; then
  for P in "140 208" "320 208"; do
    ATT=$((ATT+1)); set -- $P; X=$1; Y=$2
    [ "$ATT" -gt 2 ] && break
    if [ "$(lastinv)" != "1" ]; then send "inv"; waitinv 1 8 || true; sleep 1; fi
    send "gmove $X $Y"; sleep 2
    send "click $X $Y"; sleep 3
    C=$(lastcur)
    echo "CLICK att=$ATT x=$X y=$Y inv=$(lastinv) cur=[$C]" | tee -a summary.txt
    grep -a 'CURSOR_SET img=' hd_state.log | tail -2 | tee -a summary.txt
    echo "$C" | grep -qE 'CURSOR_ITEM obj=(10[6-9]|1[1-9][0-9]|2[0-9][0-9]) ' && break
  done
fi

# Cursor an freie Stelle, damit das Item nicht auf dem Brett/Objekt klebt.
send "gmove 320 240"; sleep 3
send "dump"; sleep 3
mark final
grep -a 'CURSOR_ITEM\|CURSOR_HD' hd_state.log | tail -6 | tee -a summary.txt
echo "frames=$(ls "$DUMPS"/h*.ppm 2>/dev/null|wc -l)" | tee -a summary.txt
