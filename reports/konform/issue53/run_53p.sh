#!/usr/bin/env bash
# Issue #53m: Sweep ueber vorhandene Spielstaende.
# Je Slot laden, Zustand vor der Taste, Taste i, Zustand danach. Gemessen werden
# Inventar-Anzahl (bestehendes JEV INV/INVTICK-Log = getInventoryCount(VAR_EGO)),
# Raum, inv-Zustand und das HD-Brett (INVBOARD obj114 invActive / overlay).
# Kein Code- und kein Engine-Eingriff; die Taste wird ausschliesslich per FIFO
# gesendet. Aufruf: run_53m.sh <slot>
# Basisskript: reports/konform/issue53/run_53i.sh.
set -u
LANE=/opt/data/worktrees/comi-b
SLOT=${1:?slot fehlt}
PAD=$(printf '%02d' "$SLOT")
SUF=${HD_HEAL_SKIP_INV:+_on}
RUN=$LANE/reports/konform/issue53/run_53p_slot$PAD$SUF
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
# Alte Dumps/Logs nicht loeschen, sondern archivieren.
if ls "$RUN"/dumps/*.ppm >/dev/null 2>&1 || [ -f "$RUN/hd_state.log" ] || [ -f "$RUN/run.log" ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S)
  mkdir -p "$ARCH"
  mv "$RUN"/dumps/*.ppm "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/dumps/cam.txt "$RUN"/dumps/frames.txt "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/hd_state.log "$RUN"/run.log "$RUN"/summary.txt "$ARCH"/ 2>/dev/null || true
fi
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt
mkfifo "$FIFO"

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_SKIP=1 HD_TRACE_INVKEY=1 \
  HD_TRACE_INVBOARD=1 \
  HD_LOAD_SLOT="$SLOT" HD_CAPTURE_ROOM=0 HD_DUMP_SEQ=1 HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1 \
  HD_CAPTURE_STEP=3 HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 \
  timeout -k 5 300 "$BIN" --config="$INI" \
  --path=/opt/data/local/comi-hd-repo/release/linux/game comi > run.log 2>&1 &
PID=$!
cleanup() { exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 6
exec 9<>"$FIFO" || exit 1
sleep 6

cnt()     { grep -ac "$1" hd_state.log 2>/dev/null || true; }
lastentry(){ grep -a 'INVKEY exec entry' hd_state.log 2>/dev/null | tail -1; }
lastinv() { grep -a 'FRAMESTATE' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*inv=\([0-9]*\).*/\1/p'; }
field()   { echo "$1" | sed -n "s/.*$2=\([0-9-]*\).*/\1/p"; }

# 1) Auf den Ladeversuch warten (HD_LOAD_SLOT wird ab Bild 15 ausgeloest).
deadline=$((SECONDS+60))
LOADCODE="?"
while [ $SECONDS -lt $deadline ]; do
  sleep 2
  if grep -aq 'hd_trace: HD_LOAD_SLOT=' run.log; then
    LOADCODE=$(grep -a 'hd_trace: HD_LOAD_SLOT=' run.log | tail -1 | sed -E 's/.*-> ([0-9-]+).*/\1/')
    echo "LOAD_ATTEMPT t=$SECONDS code=$LOADCODE"
    break
  fi
  echo "WAIT_LOAD t=$SECONDS"
done

if [ "$LOADCODE" = "?" ] || [ "$LOADCODE" != "0" ]; then
  LL=$(lastentry)
  echo "RESULT slot=$SLOT n/a loadcode=$LOADCODE last=[$LL]"
  printf 'slot=%s n/a loadcode=%s room=- inv=- board=n/a invactive=0 overlay=0 last=[%s]\n' \
    "$SLOT" "$LOADCODE" "$LL" > summary.txt
  grep -a 'hd_trace: HD_LOAD_SLOT=' run.log | tail -1
  exit 3
fi

# 2) Auf userPut>0 im geladenen Raum warten (hoechstens 60 s).
deadline=$((SECONDS+60))
LOADED=0
while [ $SECONDS -lt $deadline ]; do
  sleep 2
  LL=$(lastentry)
  RM=$(field "$LL" room)
  echo "WAIT_USER t=$SECONDS last=[$LL]"
  if [ -n "$RM" ] && [ "$RM" != "87" ] && echo "$LL" | grep -q 'userPut=[1-9]'; then
    LOADED=1
    break
  fi
done

if [ "$LOADED" != "1" ]; then
  LL=$(lastentry)
  RM=$(field "$LL" room)
  INV=$(grep -a 'JEV INVTICK' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*count=\([0-9]*\).*/\1/p')
  [ -z "$INV" ] && INV=$(grep -a 'JEV INV:' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*count=\([0-9]*\).*/\1/p')
  echo "RESULT slot=$SLOT n/a userPut last=[$LL]"
  printf 'slot=%s n/a loadcode=%s room=%s inv=%s board=n/a invactive=0 overlay=0 last=[%s]\n' \
    "$SLOT" "$LOADCODE" "${RM:--}" "${INV:--}" "$LL" > summary.txt
  exit 3
fi

ROOM=$(field "$LL" room)
# Nach userPut>0 noch kurz setzen lassen: direkt nach dem Laden ist Script 32
# noch nicht bereit, sonst geht die erste Taste ins Leere (vgl. 53f: 2 s Ruhe).
echo "SETTLE 5s room=$ROOM"
sleep 5
INV=$(grep -a 'JEV INVTICK' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*count=\([0-9]*\).*/\1/p')
[ -z "$INV" ] && INV=$(grep -a 'JEV INV:' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*count=\([0-9]*\).*/\1/p')
[ -z "$INV" ] && INV="-"
BASEINV=$(lastinv)
echo "BASELINE slot=$SLOT room=$ROOM invcount=$INV inv=$BASEINV"

# Zustandsdump vor der Messung (nur Log, keine Aenderung).
printf 'dump\n\n' >&9; sleep 1

# 3) Brett vor der Testtaste schliessen, falls es beim Laden schon offen war.
if [ "$BASEINV" = "1" ]; then
  echo "CLOSE_BEFORE_TEST baseline_open=1"
  CLOSEDINV=1
  for ATT in 1 2 3 4; do
    printf 'key i\n\n' >&9; sleep 4
    CLOSEDINV=$(lastinv)
    echo "CLOSE_ATTEMPT n=$ATT inv=$CLOSEDINV"
    [ "$CLOSEDINV" = "0" ] && break
  done
  printf 'dump\n\n' >&9; sleep 1
fi

# 4) Genau eine Taste i als Test, Fenster davor/danach abgrenzen.
PRE_LINES=$(wc -l < hd_state.log)
PRE_H_NUM=$(ls dumps/h*.ppm 2>/dev/null | wc -l)
PRE_LAST=$(ls dumps/h*.ppm 2>/dev/null | tail -1)
INV_BEFORE=$(lastinv)
echo "TEST_KEY inv_before=$INV_BEFORE pre_lines=$PRE_LINES pre_dumps=$PRE_H_NUM"
printf 'key i\n\n' >&9; sleep 4
POST_LINES=$(wc -l < hd_state.log)
tail -n +$((PRE_LINES+1)) hd_state.log > window.txt
INVACTIVE=$(grep -ac 'INVBOARD obj114 .*invActive=1' window.txt 2>/dev/null || true)
OVERLAY=$(grep -ac 'INVBOARD overlay deferred=1' window.txt 2>/dev/null || true)
INV1WIN=$(grep -ac 'inv=1' window.txt 2>/dev/null || true)
AFTERINV=$(lastinv)
# Nachlauf: das letzte Bild nach der Taste ist der stabile Nachher-Zustand.
printf 'dump\n\n' >&9; sleep 2
POST_LAST=$(ls dumps/h*.ppm 2>/dev/null | tail -1)
echo "AFTER_KEY inv_after=$AFTERINV invactive=$INVACTIVE overlay=$OVERLAY inv1_in_window=$INV1WIN post_file=$POST_LAST"

# 5) Pixelbeleg (Formel wie 53i): letzter Dump vor der Taste gegen letzten
#    Dump nach der Taste. Zusaetzlich dieselbe Zahl im 8-Bit-Referenzbild.
PIXDIFF="-"; PIXTOTAL="-"; PIXFRAC="-"; SDPIXDIFF="-"; SDPIXFRAC="-"
if [ -n "$PRE_LAST" ] && [ -f "$POST_LAST" ]; then
  PRE_IDX=$(basename "$PRE_LAST" .ppm); PRE_IDX=${PRE_IDX#h}
  POST_IDX=$(basename "$POST_LAST" .ppm); POST_IDX=${POST_IDX#h}
  R_PRE=$(printf '%s/dumps/r%s.ppm' "$RUN" "$PRE_IDX")
  R_POST=$(printf '%s/dumps/r%s.ppm' "$RUN" "$POST_IDX")
  PIXOUT=$(python3 - "$PRE_LAST" "$POST_LAST" "$R_PRE" "$R_POST" <<'PY'
import sys, os
from PIL import Image
import numpy as np
def diff(a, b):
    a = np.asarray(Image.open(a).convert("RGB")).astype(int)
    b = np.asarray(Image.open(b).convert("RGB")).astype(int)
    d = np.any(a != b, axis=2)
    return int(d.sum()), int(d.size), 100.0 * d.sum() / d.size
n, t, f = diff(sys.argv[1], sys.argv[2])
if os.path.exists(sys.argv[3]) and os.path.exists(sys.argv[4]):
    sn, st, sf = diff(sys.argv[3], sys.argv[4])
else:
    sn, st, sf = -1, -1, -1.0
print(n, t, "%.2f" % f, sn, st, "%.2f" % sf)
PY
)
  PIXDIFF=$(echo "$PIXOUT" | awk '{print $1}')
  PIXTOTAL=$(echo "$PIXOUT" | awk '{print $2}')
  PIXFRAC=$(echo "$PIXOUT" | awk '{print $3}')
  SDPIXDIFF=$(echo "$PIXOUT" | awk '{print $4}')
  SDPIXFRAC=$(echo "$PIXOUT" | awk '{print $6}')
fi

if [ "$INVACTIVE" -gt 0 ] || [ "$OVERLAY" -gt 0 ]; then
  BOARD=yes
elif [ "$AFTERINV" = "1" ] && [ "$INV1WIN" -gt 0 ]; then
  BOARD="yes(inv)"
else
  BOARD=no
fi

printf 'dump\n\n' >&9; sleep 1
KEYEVENTS=$(grep -ac 'INVKEY key ascii=105' hd_state.log 2>/dev/null || true)
echo "RESULT slot=$SLOT room=$ROOM inv=$INV board=$BOARD inv_before=$INV_BEFORE inv_after=$AFTERINV invactive=$INVACTIVE overlay=$OVERLAY pixdiff=$PIXDIFF pixfrac=$PIXFRAC sdpixdiff=$SDPIXDIFF sdpixfrac=$SDPIXFRAC keyevents=$KEYEVENTS"
printf 'slot=%s room=%s inv=%s board=%s inv_before=%s inv_after=%s invactive=%s overlay=%s pixdiff=%s pixtotal=%s pixfrac=%s sdpixdiff=%s sdpixfrac=%s keyevents=%s loadcode=%s\n' \
  "$SLOT" "$ROOM" "$INV" "$BOARD" "${INV_BEFORE:--}" "${AFTERINV:--}" "$INVACTIVE" "$OVERLAY" \
  "$PIXDIFF" "$PIXTOTAL" "$PIXFRAC" "$SDPIXDIFF" "$SDPIXFRAC" "$KEYEVENTS" "$LOADCODE" > summary.txt
cat summary.txt
