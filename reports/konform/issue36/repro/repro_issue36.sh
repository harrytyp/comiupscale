#!/usr/bin/env bash
# Issue #36 Reproduktionslauf (fuer Builder; Rolle coder fuehrt keine Emulatorlaeufe aus).
# Erzeugt je Lauf frische HD/8-Bit-Frame-Dumps + hd_state.log unter
# reports/konform/issue36/repro/run_<label>/.
#
# Pflicht vor dem Lauf:
#   - Binary fuer aktuellen Branch bauen (build-lane.sh / vorhandener Build-Wrapper).
#   - SCUMMVM_BIN auf dieses Lane-Binary setzen.
# Optional:
#   ROOM=<raum>            Standard 87 (aus #32-Berichten; Titeltext ueber Objekt 1366)
#   FIFO_CMDS='4000:gmove 320 225;6000:gclick 320 225'
#                          optionale JEV_CMD_FIFO-Kommandos mit Verzoegerung in ms
#   FRAMES=<n>             HD_EXIT_AFTER, Standard 90
#   SUPPRESS_OBJ=<objnr>   erzeugt zusaetzlichen Lauf mit suppress=true nur fuer diese
#                          Objektnummer in einer temporaeren object_map-Kopie im Run-Ordner
#                          (Produktions-hd/ und config/ bleiben unberuehrt).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LANE="$(cd "$HERE/../../../../" && pwd)"
MAIN="${COMI_MAIN:-/opt/data/local/comi-hd-repo}"
BIN="${SCUMMVM_BIN:-$LANE/scummvm/fork/build-x11/scummvm}"
INI="${SCUMMVM_INI:-$MAIN/release/linux/scummvm_video.ini}"
ROOM="${ROOM:-87}"
FRAMES="${FRAMES:-90}"
FIFO_CMDS="${FIFO_CMDS:-}"
SUPPRESS_OBJ="${SUPPRESS_OBJ:-}"
DISPLAY_NUM="${DISPLAY:-:99}"

if [ ! -x "$BIN" ]; then
  echo "FEHLER: Lane-Binary fehlt: $BIN (erst bauen, dann SCUMMVM_BIN setzen)" >&2
  exit 2
fi

run_one() {
  local label="$1" fontoff="$2" hdlink="$3"
  local dir="$HERE/run_$label"
  rm -rf "$dir"
  mkdir -p "$dir/dumps"
  ln -s "$MAIN/game" "$dir/game"
  ln -s "$hdlink" "$dir/hd"
  # Config-Kopie im Run-Ordner; hdfontoff in beiden Sektionen wie in BEFUND_36h/E2.
  python3 - "$INI" "$dir/scummvm.ini" "$fontoff" <<'PY'
import sys
src,dst,fontoff=sys.argv[1],sys.argv[2],sys.argv[3]=='1'
out=[]; sec=None
for line in open(src,encoding='utf-8',errors='ignore'):
    s=line.strip()
    if s.startswith('[') and s.endswith(']'):
        sec=s[1:-1]
    if fontoff and sec in ('scummvm','comi') and s.startswith('hdfontoff='):
        continue
    out.append(line)
    if fontoff and s in ('[scummvm]','[comi]'):
        out.append('hdfontoff=true\n')
open(dst,'w',encoding='utf-8').write(''.join(out))
PY
  local fifo_env=()
  if [ -n "$FIFO_CMDS" ]; then
    mkfifo "$dir/cmd.fifo"
    python3 - "$dir/cmd.fifo" "$FIFO_CMDS" <<'PY' &
import sys,time
fifo,spec=sys.argv[1],sys.argv[2]
for token in spec.split(';'):
    token=token.strip()
    if not token: continue
    ms,cmd=token.split(':',1)
    time.sleep(int(ms)/1000.0)
    with open(fifo,'a',encoding='utf-8') as f:
        f.write(cmd.strip()+'\n')
PY
    fifo_env=(JEV_CMD_FIFO="$dir/cmd.fifo")
  fi
  (
    cd "$dir"
    rm -f hd_state.log hd_room.txt hd_fg.log hd_fg_region.log hd_col.log
    timeout -k 5 120 env DISPLAY="$DISPLAY_NUM" \
      HD_DUMP_SEQ=1 HD_DUMP_DIR="$dir/dumps" HD_CAPTURE_ROOM="$ROOM" \
      HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=3 HD_FIXED_DELTA=20 \
      HD_EXIT_AFTER_SHOTS="$FRAMES" HD_STATE_LOG=1 HD_TRACE_DRAW=1 \
      HD_TRACE_ARM=1 HD_SPY=1 "${fifo_env[@]}" \
      "$BIN" --config="$dir/scummvm.ini" --path=game --boot-param="$ROOM" comi \
      >run.log 2>&1
    echo "$label rc=$?"
  )
  rm -f "$dir/cmd.fifo"
}

run_one mit_8bit 1 "$MAIN/hd"
run_one hd_font 0 "$MAIN/hd"

if [ -n "$SUPPRESS_OBJ" ]; then
  # Temporäre HD-Verzeichniskopie im Run-Ordner: alle Unterordner symlinken,
  # object_map.json als Kopie mit suppress=true fuer SUPPRESS_OBJ.
  HDTMP="$HERE/hd_suppress_$SUPPRESS_OBJ"
  rm -rf "$HDTMP"; mkdir -p "$HDTMP"
  for e in "$MAIN"/hd/*; do
    b="$(basename "$e")"
    if [ "$b" = object_map.json ]; then continue; fi
    ln -s "$e" "$HDTMP/$b"
  done
  python3 - "$MAIN/hd/object_map.json" "$HDTMP/object_map.json" "$SUPPRESS_OBJ" <<'PY'
import json,sys
src,dst,obj=sys.argv[1],sys.argv[2],sys.argv[3]
d=json.load(open(src,encoding='utf-8'))
if obj in d:
    d[obj]['suppress']=True
else:
    d[obj]={'name':'suppress-by-issue36-repro','suppress':True,'rooms':{}}
json.dump(d,open(dst,'w',encoding='utf-8'),ensure_ascii=False)
PY
  run_one mit_8bit_ohne_obj 1 "$HDTMP"
fi

cat <<EOF
Fertig. Dumps:
  $HERE/run_mit_8bit/dumps
  $HERE/run_hd_font/dumps
EOF
