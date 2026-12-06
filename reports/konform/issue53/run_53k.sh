#!/usr/bin/env bash
# Issue #53k: Erzeugt irgendeine Maus-Geste (untere Leiste, Rechtsklick,
# Klick bei offenem Brett) ein anderes Tupel als area=2 val=0 und oeffnet
# davon eine das Inventarbrett? Kopie von run_53j.sh.
# Ablauf: Slot 99 / Raum 14 laden, das beim Laden offene Brett per Taste i
# schliessen, linke Klicks auf die untere Leiste, Rechtsklicks, dann Brett per
# Taste i oeffnen und Klicks auf Brett/Objekt 114. Nach jedem Kandidaten wird
# die letzte INVBOARD-obj114- und FRAMESTATE-Zeile sowie jede neue
# INVKEY-input-Zeile ausgegeben.
# Aufruf: run_53k.sh [slot] [room]
set -u
LANE=/opt/data/worktrees/comi-b
SLOT=${1:-99}
ROOM=${2:-14}
RUN=$LANE/reports/konform/issue53/run_53k_slot$SLOT
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
# Alte Dumps/Logs nicht loeschen, sondern archivieren.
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

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_SKIP=1 HD_TRACE_INVKEY=1 \
  HD_TRACE_INVBOARD=1 \
  HD_LOAD_SLOT="$SLOT" HD_CAPTURE_ROOM="$ROOM" HD_DUMP_SEQ=1 HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1 \
  HD_CAPTURE_STEP=2 HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 \
  timeout -k 5 300 "$BIN" --config="$INI" \
  --path=/opt/data/local/comi-hd-repo/release/linux/game comi > run.log 2>&1 &
PID=$!
sleep 6
exec 9<>"$FIFO" || exit 1
sleep 6

cnt()  { grep -ac "$1" hd_state.log 2>/dev/null | head -1; }
lastline() { grep -a 'INVKEY exec entry' hd_state.log 2>/dev/null | tail -1; }
# Aktueller Brettzustand = letzte INVBOARD-obj114-Zeile, nicht kumulativ.
lastactive() {
  grep -a 'INVBOARD obj114' hd_state.log 2>/dev/null | tail -1 \
    | grep -o 'invActive=[01]' | tail -1 | cut -d= -f2
}
lastframe() { grep -a 'INVBOARD obj114' hd_state.log 2>/dev/null | tail -1 | grep -o 'frame=[0-9]*'; }
lastframestate() { grep -a 'FRAMESTATE' hd_state.log 2>/dev/null | tail -1; }
lastinvboard() { grep -a 'INVBOARD obj114' hd_state.log 2>/dev/null | tail -1; }

# Kandidat ausfuehren (kind=click|rclick), danach Zustand + neue INVKEY-Zeilen.
do_cand() {
  local kind=$1 x=$2 y=$3
  local mark
  mark=$(wc -l < hd_state.log 2>/dev/null || echo 0)
  echo "CAND $kind $x $y"
  printf '%s %s %s\n\n' "$kind" "$x" "$y" >&9
  sleep 3
  echo "AFTER_$kind x=$x y=$y active=$(lastactive) frame=$(lastframe)"
  echo "LAST_INVBOARD [$(lastinvboard)]"
  echo "LAST_FRAMESTATE [$(lastframestate)]"
  echo "NEW_INVKEY_BEGIN"
  tail -n +$((mark + 1)) hd_state.log 2>/dev/null | grep -a 'INVKEY input' || echo "(keine INVKEY input)"
  echo "NEW_INVKEY_END"
}

keytoggle() {
  local tag=$1
  echo "KEYTOGGLE $tag"
  printf 'keyh i\n\n' >&9; sleep 1
  printf 'key i\n\n' >&9; sleep 4
  echo "AFTER_KEY_$tag active=$(lastactive) frame=$(lastframe)"
  echo "LAST_FRAMESTATE [$(lastframestate)]"
}

# Brett vor einem Brett-Klick sicher offen halten: ein Linksklick ausserhalb
# der Brettflaeche schliesst es, daher ggf. per Rechtsklick (belegt in Phase 2)
# wieder oeffnen. So wird jeder Brett-Kandidat bei invActive=1 gemessen.
ensure_open() {
  local w
  for w in 1 2 3 4 5; do
    [ "$(lastactive)" = "1" ] && { echo "OPEN_OK active=1 frame=$(lastframe)"; return; }
    sleep 1
  done
  echo "REOPEN rclick 320 2"
  printf 'rclick 320 2\n\n' >&9
  sleep 3
  for w in 1 2 3 4 5; do
    [ "$(lastactive)" = "1" ] && break
    sleep 1
  done
  echo "REOPEN_DONE active=$(lastactive) frame=$(lastframe)"
}

# Auf userPut>0 warten (Lade-Cutscene endet).
deadline=$((SECONDS+90))
while [ $SECONDS -lt $deadline ]; do
  sleep 2
  ll=$(lastline)
  echo "WAIT t=$SECONDS last=[$ll]"
  if echo "$ll" | grep -q 'userPut=[1-9]'; then
    echo "USERPUT_GT0 t=$SECONDS last=[$ll]"
    break
  fi
done
sleep 2

echo "BASELINE active=$(lastactive) frame=$(lastframe) inv1=$(cnt 'FRAMESTATE .* inv=1') invboard=$(cnt 'inv-board')"
printf 'dump\n\n' >&9; sleep 2

# Bekannter Tastenpfad schliesst das beim Laden offene Brett (53i/53j).
keytoggle CLOSE
for w in 1 2 3 4 5; do
  [ "$(lastactive)" = "0" ] && break
  sleep 2
done
echo "CLOSED_CONFIRMED active=$(lastactive) frame=$(lastframe)"
printf 'dump\n\n' >&9; sleep 2

# Phase 1: linke Klicks auf die untere Leiste (y>225), Brett ist zu.
echo "== PHASE LOWBAR_LEFT =="
for Y in 460 470 478; do
  for X in 100 320 540; do
    do_cand click "$X" "$Y"
  done
done

# Phase 2: Rechtsklicks auf obere Kante, Mitte, untere Leiste (Brett zu).
echo "== PHASE RCLICK =="
for CAND in "320 2" "320 240" "320 470"; do
  set -- $CAND
  do_cand rclick "$1" "$2"
done

# Phase 3: Brett per Taste oeffnen, dann Klicks auf Brettflaeche/Objekt 114.
echo "== PHASE OPEN =="
keytoggle OPEN
for w in 1 2 3 4 5; do
  [ "$(lastactive)" = "1" ] && break
  sleep 2
done
echo "OPEN_CONFIRMED active=$(lastactive) frame=$(lastframe)"
printf 'dump\n\n' >&9; sleep 2

echo "== PHASE BOARD_CLICK =="
ensure_open
do_cand click 450 225
ensure_open
do_cand click 100 400
# Objekt 114: INVBOARD obj114 pos=(0,0) sz=640x472 (room=87); bei offenem
# Brett sw=378-407 sh=472 -> Mittelpunkt etwa (189,236).
ensure_open
do_cand click 189 236

echo "== SUMMARY =="
echo "DONE pathmouse=$(cnt 'path=mouse') mousescene=$(cnt 'path=mouseScene') mouseverb=$(cnt 'path=mouseVerb')"
echo "DONE area2=$(cnt 'area=2') area1=$(cnt 'area=1') area3=$(cnt 'area=3') area4=$(cnt 'area=4') mode1=$(cnt 'mode=1') mode2=$(cnt 'mode=2')"
echo "DONE invcall=$(cnt 'INVKEY call') invboard_overlay=$(cnt 'INVBOARD overlay') invboard_step=$(cnt 'inv-board')"
echo "DONE invActive1=$(cnt 'INVBOARD obj114 .*invActive=1') framestate_inv1=$(cnt 'FRAMESTATE .* inv=1')"
grep -aE 'INVKEY input|INVBOARD obj114 .*invActive=1|FRAMESTATE' hd_state.log | tail -60
exec 9>&-
kill $PID 2>/dev/null
wait $PID 2>/dev/null
echo "rc=$?"
echo "frames=$(ls "$RUN"/dumps/h*.ppm 2>/dev/null | wc -l)"
