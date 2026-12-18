#!/usr/bin/env bash
# Issue #36 Beweis: 8-Bit-Text (hdfontoff) unter offenem HD-Inventarbrett (obj 114, step 2.6c).
# Aufruf: run_inventory_open.sh <label> <fontoff:0|1> <hd-dir> [extra-env...]
set -u
LABEL=$1; FONTOFF=$2; HDDIR=$3; shift 3
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN="$HERE/run_$LABEL"
MAIN="${COMI_MAIN:-/opt/data/local/comi-hd-repo}"
BIN="${SCUMMVM_BIN:-/opt/data/worktrees/comi-build/scummvm/fork/build-x11/scummvm}"
INI="${SCUMMVM_INI:-$MAIN/release/linux/scummvm_video.ini}"
SAVE="$HERE/../issue61/raum9_run/saves/comi.s16"
rm -rf "$RUN"; mkdir -p "$RUN/dumps" "$RUN/saves"
[ -f "$SAVE" ] || SAVE="$MAIN/reports/konform/issue61/raum9_run/saves/comi.s16"
cp -f "$SAVE" "$RUN/saves/comi.s16"
ln -s "$MAIN/game" "$RUN/game"
ln -s "$HDDIR" "$RUN/hd"
python3 - "$INI" "$RUN/scummvm.ini" "$FONTOFF" <<'PY'
import sys
src,dst,fontoff=sys.argv[1],sys.argv[2],sys.argv[3]=='1'
out=[]; sec=None
for line in open(src,encoding='utf-8',errors='ignore'):
    s=line.strip()
    if s.startswith('[') and s.endswith(']'): sec=s[1:-1]
    if fontoff and sec in ('scummvm','comi') and s.startswith('hdfontoff='): continue
    out.append(line)
    if fontoff and s in ('[scummvm]','[comi]'): out.append('hdfontoff=true\n')
open(dst,'w',encoding='utf-8').write(''.join(out))
PY
FIFO="$RUN/jev_cmd.fifo"; mkfifo "$FIFO"
cd "$RUN"
env DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVKEY=1 HD_TRACE_INVBOARD=1 \
  HD_TRACE_INVOPEN=1 HD_TRACE_SKIP=1 HD_TRACE_DRAW=1 \
  HD_LOAD_SLOT=16 HD_CAPTURE_ROOM=9 HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=5 \
  HD_CAPTURE_INV=1 HD_DUMP_DIR="$RUN/dumps" \
  HD_EXIT_AFTER=1000000 SDL_AUDIODRIVER=dummy "$@" \
  timeout -k 5 90 "$BIN" --config="$RUN/scummvm.ini" --savepath="$RUN/saves" --path=game comi > run.log 2>&1 &
PID=$!
curroom(){ grep -a 'step2info:' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*curRoom=\([0-9]*\).*/\1/p'; }
lastinv(){ grep -a 'FRAMESTATE' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*inv=\([0-9]*\).*/\1/p'; }
sleep 5; exec 9<>"$FIFO"; send(){ printf '%s\n\n' "$1" >&9; }
for i in $(seq 1 25); do sleep 1; [ "$(curroom)" = "26" ] && break; done
send "room 9"
for i in $(seq 1 25); do sleep 1; [ "$(curroom)" = "9" ] && break; done
sleep 2; send "key i"
for i in $(seq 1 20); do sleep 1; [ "$(lastinv)" = "1" ] && break; done
sleep 2; send "gmove 140 208"; sleep 5
exec 9>&-
kill -TERM $PID 2>/dev/null; sleep 1; kill -KILL $PID 2>/dev/null; wait $PID 2>/dev/null
echo "$LABEL shots=$(ls dumps/h*.ppm 2>/dev/null | wc -l) room=$(curroom) inv=$(lastinv)"
