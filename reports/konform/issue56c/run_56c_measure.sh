#!/usr/bin/env bash
# Issue #56c Messlauf: echtes Inventarobjekt per Klick aufnehmen und auf den
# Moment warten, in dem setCursorFromImg wirklich feuert (CURSOR_SET img!=105).
# Erst dann Cursor auf freie Stelle + dump (HD-Komposit und 8-Bit-Referenz).
# Aufruf: run_56c_measure.sh <tag> [slot] [room]
#   tag = before | after | ...   -> reports/konform/issue56c/<tag>/
set -u
LANE=/opt/data/worktrees/comi-b
TAG=${1:-after}
SLOT=${2:-99}
ROOM=${3:-22}
RUN=$LANE/reports/konform/issue56c/$TAG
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
  HD_LOAD_SLOT="$SLOT" HD_CAPTURE_ROOM="$ROOM" HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_DUMP_CURSOR=1 \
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
lastset(){ grep -a 'CURSOR_SET img=' hd_state.log 2>/dev/null|tail -1; }
lastsetimg(){ lastset | sed -n 's/.*img=\([0-9]*\).*/\1/p'; }
lastcur(){ grep -a 'CURSOR_ITEM obj=' hd_state.log 2>/dev/null|tail -1; }
lastidx(){ D=$(ls "$DUMPS"/h*.ppm 2>/dev/null|sort|tail -1); [ -n "$D" ] && basename "$D" .ppm|sed 's/^h//' || echo ""; }
mark(){ printf '%-22s idx=%s inv=%s room=%s cur=[%s]\n' "$1" "$(lastidx)" "$(lastinv)" "$(lastroom)" "$(lastcur)" | tee -a summary.txt; }
waitinv(){ local z=$1 t=$((SECONDS+$2)); while [ $SECONDS -lt $t ]; do [ "$(lastinv)" = "$z" ] && return 0; sleep 1; done; return 1; }
waitpickup(){ local t=$((SECONDS+$1)); while [ $SECONDS -lt $t ]; do local I; I=$(lastsetimg); [ -n "$I" ] && [ "$I" != "105" ] && [ "$I" != "257" ] && return 0; sleep 1; done; return 1; }

for i in $(seq 1 45); do sleep 2; R=$(lastroom); [ -n "$R" ] && [ "$R" != "87" ] && break; done
mark loaded
sleep 3
if [ "$(lastinv)" != "1" ]; then send "key i"; waitinv 1 12 || true; sleep 2; fi
if [ "$(lastinv)" != "1" ]; then send "key i"; waitinv 1 10 || true; sleep 2; fi
mark inv_open
send "dump"; sleep 2
grep -a 'JEV INVTICK' hd_state.log | tail -1 | tee -a summary.txt
grep -a 'JEV INVPOS' hd_state.log | tail -6 | tee -a summary.txt

# Die vier HD-Leistenobjekte nacheinander anklicken, bis ein Cursor-Bild gesetzt ist.
POSES=$(grep -a 'JEV INVPOS' hd_state.log | tail -12)
while read -r P; do
  [ -z "$P" ] && continue
  O=$(echo "$P" | sed -n 's/.*obj=\([0-9]*\).*/\1/p')
  X=$(echo "$P" | sed -n 's/.*x=\([0-9]*\).*/\1/p')
  Y=$(echo "$P" | sed -n 's/.*y=\([0-9]*\).*/\1/p')
  [ -z "$O" ] && continue
  [ "$O" = "114" ] && continue
  CX=$((X+40)); CY=$((Y+28))
  if [ "$(lastinv)" != "1" ]; then send "key i"; waitinv 1 8 || true; sleep 1; fi
  send "gmove $CX $CY"; sleep 2
  send "click $CX $CY"; sleep 2
  echo "CLICK obj=$O x=$CX y=$CY set=[$(lastset)]" | tee -a summary.txt
  if waitpickup 10; then echo "PICKUP_SET obj=$O set=[$(lastset)]" | tee -a summary.txt; break; fi
done <<EOF
$POSES
EOF

# Notfall: bekannter Treffer aus Lauf 3 (280,180 -> img=118).
if ! waitpickup 1; then
  send "gmove 320 208"; sleep 2; send "click 320 208"; sleep 2
  waitpickup 15 || true
fi
mark pickup

# Cursor auf freie Stelle, dann mehrere Aufnahmen im Abstand.
send "gmove 340 240"; sleep 5
send "dump"; sleep 4
mark dump1
send "gmove 320 260"; sleep 4
send "dump"; sleep 4
mark dump2
# Laenger am selben Zustand halten, bis ein gemeinsamer absoluter Frame mit dem
# Vorher-Lauf (dort war F=283 der letzte Dump) sicher erreicht ist.
sleep 16
send "dump"; sleep 4
mark dump3
grep -a 'CURSOR_SET img=' hd_state.log | tail -6 | tee -a summary.txt
grep -a 'CURSOR_ITEM\|CURSOR_HD' hd_state.log | tail -8 | tee -a summary.txt
echo "frames=$(ls "$DUMPS"/h*.ppm 2>/dev/null|wc -l)" | tee -a summary.txt
