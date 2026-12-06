#!/usr/bin/env bash
# Issue #53j: Oeffnet ein Maus-Klick auf Slot 99 / Raum 14 das Inventarbrett
# genauso wie die Taste i? Kopie von run_53i.sh; die Tastendruecke werden durch
# FIFO-`click x y` ersetzt. Der bekannte Tastenpfad wird nur benutzt, um vor den
# Klick-Kandidaten den beim Laden offenen Brettzustand zu schliessen.
# Aufruf: run_53j.sh <slot> <room>
set -u
LANE=/opt/data/worktrees/comi-b
SLOT=${1:?slot fehlt}
ROOM=${2:?room fehlt}
RUN=$LANE/reports/konform/issue53/run_53j_slot$SLOT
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

cnt()  { grep -ac "$1" hd_state.log 2>/dev/null || echo 0; }
lastline() { grep -a 'INVKEY exec entry' hd_state.log 2>/dev/null | tail -1; }
active() { grep -ac 'INVBOARD obj114 .* invActive=1' hd_state.log 2>/dev/null || echo 0; }
inv1() { grep -ac 'FRAMESTATE .* inv=1' hd_state.log 2>/dev/null || echo 0; }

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

echo "BASELINE active=$(active) inv1=$(inv1) invboard=$(cnt 'inv-board')"
printf 'dump\n\n' >&9; sleep 2

# Bekannter Tastenpfad schliesst das beim Laden offene Brett (53i: 1. Paar zu).
printf 'keyh i\n\n' >&9; sleep 1
printf 'key i\n\n' >&9; sleep 4
echo "AFTER_KEY_CLOSE active=$(active) inv1=$(inv1)"
printf 'dump\n\n' >&9; sleep 2

# Klick-Kandidaten. Nach jedem Klick: Zustand aus dem Log.
# 320/640: obere Bildkante; 450,225: Brettflaeche (sw=378 sh=472, Raum14).
for CAND in "320 2" "320 20" "320 60" "640 2" "640 20" "640 60" "450 225"; do
  set -- $CAND
  X=$1; Y=$2
  echo "CAND click $X $Y"
  printf 'click %s %s\n\n' "$X" "$Y" >&9
  sleep 4
  echo "AFTER_CAND x=$X y=$Y active=$(active) inv1=$(inv1)"
  echo "LAST_MOUSE [$(grep -a 'path=mouse' hd_state.log | tail -1)]"
  grep -a 'JEV HARNESS: LEFT_CLICK' run.log | tail -1
  if [ "$(active)" -gt 0 ]; then
    echo "OPENED_BY_CLICK x=$X y=$Y active=$(active)"
    printf 'dump\n\n' >&9; sleep 2
    break
  fi
done

echo "DONE pathmouse=$(cnt 'path=mouse') mousescene=$(cnt 'path=mouseScene') mouseverb=$(cnt 'path=mouseVerb')"
echo "DONE area2=$(cnt 'area=2') area1=$(cnt 'area=1') area4=$(cnt 'area=4') invcall=$(cnt 'INVKEY call')"
grep -aE 'INVKEY input|INVBOARD obj114 .*invActive=1|inv-board|FRAMESTATE .*inv=1' hd_state.log | tail -40
exec 9>&-
kill $PID 2>/dev/null
wait $PID 2>/dev/null
echo "rc=$?"
echo "frames=$(ls "$RUN"/dumps/h*.ppm 2>/dev/null | wc -l)"
