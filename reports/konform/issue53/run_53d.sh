#!/usr/bin/env bash
# Issue #53d: frisches Spiel (kein HD_LOAD_SLOT, kein --boot-param), Cutscene
# abwarten, dann Taste i / Klick / inv messen. Env-gated INVKEY-Logs sind auf main.
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue53/run_53d_fresh
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/dumps"
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log
mkfifo "$FIFO"

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_SKIP=1 HD_TRACE_INVKEY=1 \
  HD_DUMP_SEQ=1 HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=5 \
  HD_DUMP_DIR="$RUN/dumps" HD_EXIT_AFTER=1000000 \
  timeout -k 5 420 "$BIN" --config="$INI" \
  --path=/opt/data/local/comi-hd-repo/release/linux/game comi > run.log 2>&1 &
PID=$!
sleep 6
exec 9<>"$FIFO" || exit 1
sleep 4

cnt() { grep -ac 'INVKEY exec entry' hd_state.log 2>/dev/null || echo 0; }
lastline() { grep -a 'INVKEY exec entry' hd_state.log 2>/dev/null | tail -1; }

# Frisches Spiel aus dem Titel-/Schwierigkeitsbild (Raum 87) starten: Klick auf
# die Zeile bei virtuell (450,225). Das ist der Spielstart, nicht die Messung.
echo "START t=0 execs=$(cnt) last=[$(lastline)]"
printf 'click 450 225\n\n' >&9

# Cutscene abwarten: erst ein Stillstand der exec-entry-Zeilen (SMUSH-Video),
# dann wieder wachsende exec-entry-Zeilen mit userPut>0.
deadline=$((SECONDS+300))
last=-1; still=0; cutscene=0; grow=0
while [ $SECONDS -lt $deadline ]; do
  sleep 3
  c=$(cnt)
  if [ "$c" -eq "$last" ]; then
    still=$((still+1))
    grow=0
  else
    if [ "$still" -ge 3 ]; then cutscene=1; fi
    still=0
    if [ "$cutscene" -eq 1 ]; then
      grow=$((grow+1))
    fi
  fi
  ll=$(lastline)
  echo "WAIT t=$SECONDS execs=$c still=$still cutscene=$cutscene grow=$grow last=[$ll]"
  if [ "$cutscene" -eq 1 ] && [ "$grow" -ge 2 ] && echo "$ll" | grep -q 'userPut=1'; then
    echo "CUTSCENE_DONE t=$SECONDS execs=$c last=[$ll]"
    break
  fi
  last=$c
done
sleep 2

# Messkette: dump, keyh i, key i, dump, click 320 470, dump, inv, dump.
printf 'dump\n\n' >&9; sleep 2
key0=$(grep -ac 'INVKEY key ascii=105' hd_state.log 2>/dev/null || echo 0)
printf 'keyh i\n\n' >&9; sleep 1
printf 'key i\n\n' >&9; sleep 4
key1=$(grep -ac 'INVKEY key ascii=105' hd_state.log 2>/dev/null || echo 0)
if [ "$key1" -le "$key0" ]; then
  echo "KEY_RETRY (ascii=105 vorher $key0, nachher $key1)"
  printf 'keyh i\n\n' >&9; sleep 1
  printf 'key i\n\n' >&9; sleep 4
fi
printf 'dump\n\n' >&9; sleep 2
printf 'click 320 470\n\n' >&9; sleep 4
printf 'dump\n\n' >&9; sleep 3
printf 'inv\n\n' >&9; sleep 3
printf 'dump\n\n' >&9; sleep 3
exec 9>&-
kill $PID 2>/dev/null
wait $PID 2>/dev/null
echo "rc=$?"
echo "execs=$(cnt)"
echo "frames=$(ls "$RUN"/dumps/h*.ppm 2>/dev/null | wc -l)"
