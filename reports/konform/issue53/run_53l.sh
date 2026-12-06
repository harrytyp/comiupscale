#!/usr/bin/env bash
# Issue #53l: Leitet ein Linksklick auf dasselbe offene Inventarbrett im
# 8-Bit-Lauf (ohne HD-Pack) anders weiter als im HD-Lauf? Kopie von run_53k.sh
# mit Modusschalter.
#
# Aufruf: run_53l.sh hd|8bit
#
# HD   : Produktions-ini, --path=.../release/linux/game (HD-Pack als Geschwister).
# 8bit : lane-lokale ini ohne hd_path und lane-lokaler Game-Symlinkordner, dessen
#        Geschwister *kein* hd/ hat (sonst greift der Sibling-Fallback im Engine-
#        Init und HD waere trotzdem an).
#
# Der 8-Bit-Lauf schreibt zuerst geschlossen.ppm/offen.ppm (X11-Screenshot des
# 640x480-Fensters) und leitet daraus die Klickpunkte ab; beide Modi klicken
# dieselben Punkte aus points.txt. hd_state.log wird per HD_LOG_FLUSH auch ohne
# renderHDComposite geschrieben (8-Bit), sonst bliebe der Puffer ungeflusht.
set -u
LANE=/opt/data/worktrees/comi-b
MODE=${1:?modus fehlt: hd|8bit}
case "$MODE" in
  hd)
    INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
    GAMEPATH=/opt/data/local/comi-hd-repo/release/linux/game
    EXTRA_ENV=""
    ;;
  8bit|8-bit)
    MODE=8bit
    INI=$LANE/reports/konform/issue53/run_53l/8bit.ini
    GAMEPATH=$LANE/reports/konform/issue53/run_53l/game8
    EXTRA_ENV="HD_LOG_FLUSH=1"
    # Lane-lokaler Game-Ordner ohne hd/-Geschwister: sonst findet der Engine-
    # Init den HD-Pack als Sibling von --path und HD bleibt an. Nur Symlinks
    # auf die Spieldaten, keine Kopie, keine Aenderung am Produktionspack.
    if [ ! -d "$GAMEPATH" ]; then
      mkdir -p "$GAMEPATH"
      for f in /opt/data/local/comi-hd-repo/release/linux/game/*; do
        b=$(basename "$f")
        [ "$b" = "hd" ] && continue
        ln -s "$f" "$GAMEPATH/$b"
      done
    fi
    ;;
  *) echo "unbekannter Modus: $MODE" >&2; exit 2 ;;
esac
SLOT=99
ROOM=14
BASE=$LANE/reports/konform/issue53/run_53l
RUN=$BASE/$MODE
POINTS=$BASE/points.txt
BIN=$LANE/scummvm/fork/build-x11/scummvm
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN"
# Alte Dumps/Logs nicht loeschen, sondern archivieren.
if ls "$RUN"/*.ppm >/dev/null 2>&1 || [ -f "$RUN/hd_state.log" ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S)
  mkdir -p "$ARCH"
  mv "$RUN"/*.ppm "$RUN"/hd_state.log "$RUN"/run.log "$ARCH"/ 2>/dev/null || true
fi
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log
mkfifo "$FIFO"

# Nur ein ScummVM gleichzeitig.
if pgrep -x scummvm >/dev/null 2>&1; then
  echo "FEHLER: es laeuft bereits ein scummvm-Prozess" >&2
  pgrep -a scummvm >&2
  exit 3
fi

env_args=(DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVKEY=1
          HD_TRACE_INVBOARD=1 HD_TRACE_INVVERBS=1
          HD_LOAD_SLOT="$SLOT" HD_CAPTURE_ROOM="$ROOM"
          HD_DUMP_SEQ=1 HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1
          HD_CAPTURE_STEP=2 HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000)
for kv in $EXTRA_ENV; do env_args+=("$kv"); done
env "${env_args[@]}" timeout -k 5 300 "$BIN" --config="$INI" \
  --path="$GAMEPATH" comi > run.log 2>&1 &
PID=$!
sleep 6
exec 9<>"$FIFO" || { echo "FIFO nicht offen" >&2; kill "$PID"; exit 1; }
sleep 6

cnt()  { grep -ac "$1" hd_state.log 2>/dev/null | head -1; }
lastline() { grep -a 'INVKEY exec entry' hd_state.log 2>/dev/null | tail -1; }
lastactive() {
  grep -a 'INVBOARD obj114' hd_state.log 2>/dev/null | tail -1 \
    | grep -o 'invActive=[01]' | tail -1 | cut -d= -f2
}
lastframe() { grep -a 'INVBOARD obj114' hd_state.log 2>/dev/null | tail -1 | grep -o 'frame=[0-9]*'; }
newkeys() { tail -n +$(($1 + 1)) hd_state.log 2>/dev/null | grep -a 'INVKEY input' || true; }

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

# Fenstergeometrie fuer die 8-Bit-Screenshots (nur dort noetig).
win_region() {
  DISPLAY=:99 xwininfo -root -tree 2>/dev/null \
    | grep -i 'The Curse of Monkey Island' | head -1 \
    | grep -oE '[0-9]+x[0-9]+\+[0-9]+\+[0-9]+' | head -1
}
cap() {
  local region xy size
  region=$(win_region)
  [ -n "$region" ] || { echo "CAP_FAIL keine Fenstergeometrie" >&2; return 1; }
  size=${region%%+*}; xy=${region#*+}; xy=${xy/+/,}
  ffmpeg -hide_banner -loglevel error -f x11grab \
    -video_size "$size" -i ":99.0+$xy" -frames:v 1 -y "$1"
}
imgdiff() {
  python3 - "$1" "$2" <<'PY'
import sys
from PIL import Image
import numpy as np
a=np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(int)
b=np.asarray(Image.open(sys.argv[2]).convert('RGB')).astype(int)
h=min(a.shape[0],b.shape[0]); w=min(a.shape[1],b.shape[1])
print(int((np.abs(a[:h,:w]-b[:h,:w]).sum(2)>30).sum()))
PY
}

echo "MODE=$MODE PID=$PID"
printf 'dump\n\n' >&9; sleep 2

if [ "$MODE" = "8bit" ]; then
  # Ausgangslage: nach dem Laden ist das Brett zu; zur Sicherheit einen
  # Linksklick auf die leere Brettmitte (schliesst ein offenes Brett, 53k),
  # dann geschlossenen Zustand fotografieren.
  printf 'click 520 300\n\n' >&9; sleep 3
  cap closed.ppm
  echo "CAP_CLOSED $(win_region)"
  # Brett per Rechtsklick oeffnen (in 53k belegt) und fotografieren.
  printf 'rclick 320 2\n\n' >&9; sleep 5
  cap open.ppm
  echo "CAP_OPEN $(win_region)"
  ND=$(imgdiff closed.ppm open.ppm)
  echo "PIXELDIFF ndiff=$ND"
  python3 - "$ND" <<'PY'
import sys
from PIL import Image
import numpy as np
n=int(sys.argv[1])
a=np.asarray(Image.open('closed.ppm').convert('RGB')).astype(int)
b=np.asarray(Image.open('open.ppm').convert('RGB')).astype(int)
d=(np.abs(a-b).sum(2)>30)
ys,xs=np.where(d)
if len(xs):
    print("DIFF_BBOX x0=%d y0=%d x1=%d y1=%d px=%d" % (xs.min(),ys.min(),xs.max(),ys.max(),int(d.sum())))
# Inventarobjekte aus der Engine-Spur: Blast-Objekte mit where=4.
# obj114 ist das Brett selbst, die uebrigen sind die sichtbaren Icons.
seen=set(); rows=[]
for line in open('hd_state.log', errors='replace'):
    if 'INVVERB blast obj=' not in line: continue
    import re
    m=re.search(r'obj=(\d+) x=(-?\d+) y=(-?\d+) w=(\d+) h=(\d+)',line)
    if not m: continue
    obj,x,y,w,h=map(int,m.groups())
    if obj==114 or obj in seen: continue
    # nur Icons, deren Rechteck im geaenderten Brettbereich liegt
    if w<=0 or h<=0 or w>200 or h>200: continue
    if len(xs) and not (x>=xs.min()-4 and x+w<=xs.max()+4 and y>=ys.min()-4 and y+h<=ys.max()+4):
        continue
    seen.add(obj); rows.append((obj,x,y,w,h))
rows.sort()
with open('../points.txt','w') as f:
    for obj,x,y,w,h in rows:
        cx,cy=x+w//2,y+h//2
        print("INVOBJ obj=%d rect=(%d,%d,%dx%d) center=(%d,%d)"%(obj,x,y,w,h,cx,cy))
        f.write("obj%d %d %d\n"%(obj,cx,cy))
    # Gegenprobe: Punkt auf dem Brett, aber ausserhalb der Icons.
    f.write("aussen 520 100\n")
    print("CONTROL point=(520,100) reason=leeres Brett ausserhalb der Icon-Rechtecke")
PY
  if [ "$ND" -lt 50000 ]; then
    echo "WARNUNG: Brett oeffnete nicht (ndiff=$ND)" >&2
  fi
  # Dieselben Punkte werden unten gemessen.
else
  # HD: Punkte stammen aus dem 8-Bit-Lauf.
  if [ ! -s "$POINTS" ]; then
    echo "FEHLER: $POINTS fehlt; zuerst run_53l.sh 8bit laufen lassen" >&2
    exec 9>&-; kill "$PID" 2>/dev/null; wait "$PID" 2>/dev/null; exit 4
  fi
  printf 'rclick 320 2\n\n' >&9; sleep 4
  echo "OPEN_INIT active=$(lastactive) frame=$(lastframe)"
fi

# Brett vor jedem Klick offen halten: im HD-Lauf ueber die INVBOARD-Spur,
# im 8-Bit-Lauf per Rechtsklick (oeffnet/erhaelt das Brett, 53k).
ensure_open() {
  local w
  if [ "$MODE" = "hd" ]; then
    for w in 1 2 3 4 5; do
      [ "$(lastactive)" = "1" ] && return 0
      sleep 1
    done
    printf 'rclick 320 2\n\n' >&9
    sleep 3
    for w in 1 2 3 4 5; do
      [ "$(lastactive)" = "1" ] && return 0
      sleep 1
    done
  else
    printf 'rclick 320 2\n\n' >&9
    sleep 3
  fi
}

echo "== PHASE CLICK =="
while read -r LABEL X Y; do
  [ -n "${LABEL:-}" ] || continue
  ensure_open
  BEFORE=$( [ "$MODE" = "hd" ] && echo "$(lastactive)" || echo "n/a" )
  MARK=$(wc -l < hd_state.log 2>/dev/null || echo 0)
  echo "CAND point=$LABEL x=$X y=$Y active_before=$BEFORE"
  printf 'click %s %s\n\n' "$X" "$Y" >&9
  sleep 3
  AFTER=$( [ "$MODE" = "hd" ] && echo "$(lastactive)" || echo "n/a" )
  echo "AFTER point=$LABEL active_after=$AFTER"
  KEYS=$(newkeys "$MARK")
  echo "NEW_INVKEY_BEGIN"
  if [ -n "$KEYS" ]; then echo "$KEYS"; else echo "(keine INVKEY input)"; fi
  echo "NEW_INVKEY_END"
  # Tupel-Zusammenfassung, direkt aus der neuen Zeile.
  TUP=$(echo "$KEYS" | grep -oE 'area=[0-9]+ val=[0-9]+ mode=[0-9]+ script=[0-9]+' | tail -1)
  echo "RESULT mode=$MODE point=$LABEL x=$X y=$Y tuple=[${TUP:-keine}]"
done < "$POINTS"

echo "== SUMMARY =="
echo "DONE pathmouse=$(cnt 'path=mouse') mousescene=$(cnt 'path=mouseScene') mouseverb=$(cnt 'path=mouseVerb')"
echo "DONE area2=$(cnt 'area=2') area3=$(cnt 'area=3') area4=$(cnt 'area=4') mode1=$(cnt 'mode=1') mode2=$(cnt 'mode=2')"
grep -a 'INVKEY input' hd_state.log | tail -40
exec 9>&-
kill "$PID" 2>/dev/null
wait "$PID" 2>/dev/null
echo "rc=$?"
echo "frames=$(ls "$RUN"/dumps/h*.ppm 2>/dev/null | wc -l)"
