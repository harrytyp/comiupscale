#!/usr/bin/env bash
# Issue #53x: I-Taste in einem geladenen Spielstand, 8-Bit und HD getrennt.
# Je Slot laden, 15 Frames warten, keyh i + key i ueber die FIFO, 20 Frames
# warten, Zustand/Dumps festhalten; danach Kontrolle per Rechtsklick.
# Nur Messung, kein Codefix. Aufruf: run_53x.sh <slot>
set -u
LANE=/opt/data/worktrees/comi-c
SLOT=${1:?slot fehlt}
PAD=$(printf '%02d' "$SLOT")
RUN=$LANE/reports/konform/issue53/x/dumps_slot$PAD
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN"
# Alte Bilder nicht loeschen, sondern in ein Archiv verschieben.
if ls "$RUN"/*.ppm >/dev/null 2>&1; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"
  mv "$RUN"/*.ppm "$RUN"/cam.txt "$RUN"/frames.txt "$ARCH"/ 2>/dev/null || true
fi
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log summary.txt frames_before.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVKEY=1 HD_TRACE_INVBOARD=1 \
  HD_TRACE_INVOPEN=1 HD_CAPTURE_INV=1 HD_LOAD_SLOT="$SLOT" HD_CAPTURE_ROOM=0 \
  HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=2 HD_DUMP_DIR="$RUN" \
  HD_EXIT_AFTER=1000000 \
  timeout -k 5 300 "$BIN" --config="$INI" --path="$LANE/game" comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 6
exec 9<>"$FIFO" || exit 1
sleep 6

send(){ printf '%s\n\n' "$1" >&9; }
lastentry(){ grep -a 'INVKEY exec entry' hd_state.log 2>/dev/null | tail -1; }
field(){ echo "$1" | sed -n "s/.*$2=\([0-9-]*\).*/\1/p"; }
maxframe(){ grep -a 'INVBOARD obj114' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*frame=\([0-9]*\).*/\1/p'; }
lastidx(){ D=$(ls h*.ppm 2>/dev/null | sort | tail -1); [ -n "$D" ] && basename "$D" .ppm | sed 's/^h//' || echo ""; }
lastinv(){ grep -a 'FRAMESTATE' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*inv=\([0-9]*\).*/\1/p'; }
waitframes(){ # waitframes <ziel> <maxsek>
  local ziel=$1 sek=$2 t=$((SECONDS+$2))
  while [ $SECONDS -lt $t ]; do
    local f; f=$(maxframe); [ -n "$f" ] && [ "$f" -ge "$ziel" ] && { echo "$f"; return 0; }
    sleep 1
  done
  maxframe; return 1
}
snap(){ # snap <label> <extra>
  local label=$1; shift
  local f inv idx entry area
  f=$(maxframe)
  inv=$(grep -a 'FRAMESTATE' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*inv=\([0-9]*\).*/\1/p')
  idx=$(lastidx)
  entry=$(lastentry)
  area=$(grep -a 'INVKEY input area' hd_state.log 2>/dev/null | tail -1)
  printf '%s frame=%s inv=%s idx=%s entry=[%s] lastarea=[%s] %s\n' \
    "$label" "${f:--}" "${inv:--}" "${idx:--}" "$entry" "$area" "$*" >> summary.txt
}

# 1) Laden abwarten.
deadline=$((SECONDS+70)); LOADED=0
while [ $SECONDS -lt $deadline ]; do
  sleep 2; LL=$(lastentry); RM=$(field "$LL" room)
  if [ -n "$RM" ] && [ "$RM" != "87" ] && echo "$LL" | grep -q 'userPut=[1-9]'; then LOADED=1; break; fi
done
[ "$LOADED" = 1 ] || { echo "RESULT slot=$SLOT n/a load"; snap load_na; exit 3; }
sleep 5
# Slot 99 laedt mit bereits offenem Brett (vgl. 53m: baseline_open=1). Fuer die
# Frage "oeffnet I?" erst schliessen, sonst misst man nur das Schliessen.
BASEINV=$(lastinv)
if [ "$BASEINV" = "1" ]; then
  # 53m: baseline_open -> per Taste i schliessen, dann erst die Testtaste.
  for ATT in 1 2 3 4; do
    send "key i"; sleep 4
    [ "$(lastinv)" = "0" ] && break
  done
  waitframes $(( $(maxframe) + 15 )) 30 >/dev/null || true
  snap closed_before_test
  sleep 2
fi
BF=$(maxframe); [ -z "$BF" ] && BF=0
snap loaded "baseline_frame=$BF"

# 2) 15 Frames warten, Zustand vor der I-Taste.
waitframes $((BF+15)) 30 >/dev/null || true
snap pre_key
PRE_IDX=$(lastidx)

# 3) keyh i + key i (wie run_53w) und 20 Frames warten.
send "keyh i"; sleep 1
send "key i"
waitframes $((BF+35)) 30 >/dev/null || true
sleep 2
snap post_key
POST_IDX=$(lastidx)

# 4) Kontrolle: Brett schliessen, dann Rechtsklick auf (320,2).
send "inv close"; sleep 3
waitframes $(( $(maxframe) + 15 )) 30 >/dev/null || true
snap pre_rclick
PRE_R_IDX=$(lastidx)
send "rclick 320 2"
waitframes $(( $(maxframe) + 20 )) 30 >/dev/null || true
sleep 2
snap post_rclick
POST_R_IDX=$(lastidx)

printf 'slot=%s pre_idx=%s post_idx=%s pre_r_idx=%s post_r_idx=%s\n' \
  "$SLOT" "$PRE_IDX" "$POST_IDX" "$PRE_R_IDX" "$POST_R_IDX" >> summary.txt
echo "RESULT slot=$SLOT pre=$PRE_IDX post=$POST_IDX pre_r=$PRE_R_IDX post_r=$POST_R_IDX" | tee -a summary.txt
