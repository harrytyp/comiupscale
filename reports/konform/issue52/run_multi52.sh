#!/usr/bin/env bash
# Issue #52 (Lane comi-b): Messlauf ueber viele Raumwechsel ohne Spielerbefehl.
# Start per --boot-param=9, danach nur 'room N' ueber die FIFO. Niemals 'inv'
# oder die Taste i. Dumps werden lokal im Lane-Verzeichnis abgelegt
# (HD_DUMP_DIR), damit der geteilte hd_seq-Ordner anderer Laeufe unberuehrt bleibt.
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue52/run_multi52
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
GAME=/opt/data/local/comi-hd-repo/release/linux/game
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
if ls "$RUN"/dumps/*.ppm >/dev/null 2>&1 || [ -f "$RUN/hd_state.log" ]; then
  ARCH=$RUN/archive_$(date +%Y%m%d_%H%M%S); mkdir -p "$ARCH"
  mv "$RUN"/dumps/*.ppm "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/dumps/cam.txt "$RUN"/dumps/frames.txt "$ARCH"/ 2>/dev/null || true
  mv "$RUN"/hd_state.log "$RUN"/run.log "$RUN"/rooms.log "$ARCH"/ 2>/dev/null || true
fi
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log rooms.log
mkfifo "$FIFO"

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_SKIP=1 HD_TRACE_INVKEY=1 \
  HD_TRACE_INVBOARD=1 HD_TRACE_INVOPEN=1 HD_TRACE_ARM=1 \
  HD_CAPTURE_ROOM=0 HD_DUMP_SEQ=1 HD_CAPTURE_STEP=10 \
  HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 \
  timeout -k 5 400 "$BIN" --config="$INI" --path="$GAME" \
  --boot-param=9 comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT

sleep 5
exec 9<>"$FIFO" || { echo "fifo open failed"; exit 1; }

# Warten, bis der per boot-param angesprungene Raum 9 geladen und die Aufnahme scharf ist.
armed=0
for i in $(seq 1 30); do
  sleep 1
  if grep -aq 'hd_trace-arm: loaded room=9' run.log 2>/dev/null; then
    armed=1; break
  fi
done
sleep 3
PRE=$(ls dumps/h*.ppm 2>/dev/null | wc -l)
echo "BOOT room9 armed=$armed t=${i}s dumps=0..$PRE" | tee -a rooms.log

ROOMS="25 16 12 44 87 9 25 16 12 44 87 9 25 16 12 44 87 9"
n=0
for R in $ROOMS; do
  n=$((n+1))
  PRE=$(ls dumps/h*.ppm 2>/dev/null | wc -l)
  printf 'room %s\n\n' "$R" >&9
  # Warten, bis der Raum im Trace angekommen ist (max. 15 s), dann kurz nachlaufen lassen.
  ok=0
  for k in $(seq 1 15); do
    sleep 1
    if grep -aq "hd_trace-arm: loaded room=$R" run.log 2>/dev/null; then ok=1; break; fi
  done
  sleep 3
  POST=$(ls dumps/h*.ppm 2>/dev/null | wc -l)
  echo "LAND  $n room $R ok=$ok dumps=$PRE..$POST" | tee -a rooms.log
done

sleep 3
echo "FINAL shots=$(ls dumps/h*.ppm 2>/dev/null | wc -l) t=$SECONDS" | tee -a rooms.log
echo "COUNTS invboard=$(grep -ac 'INVBOARD obj114' hd_state.log) deferred=$(grep -ac 'INVBOARD overlay deferred' hd_state.log) drawn=$(grep -ac 'inv-board' hd_state.log) invopen_scripts=$(grep -ac 'INVOPEN runScript' hd_state.log) keyi=$(grep -ac 'INVKEY key ascii=105' hd_state.log)" | tee -a rooms.log
