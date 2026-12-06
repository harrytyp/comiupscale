#!/usr/bin/env bash
# Issue #52c: Nachfix-Gegenprobe. Slot 99 (Raum 14) laden, Inventar schliessen,
# dann im geschlossenen Zustand messen und mit Taste i oeffnen. Zaehlt die
# verzoegert gezeichneten Bretter (step2.6c inv-board) und die INVBOARD-Spur.
set -u
LANE=/opt/data/worktrees/comi-b
RUN=$LANE/reports/konform/issue52c/run_after
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN"
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log counts.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVKEY=1 HD_TRACE_INVBOARD=1 \
  HD_LOAD_SLOT=99 HD_EXIT_AFTER=1000000 \
  timeout -k 5 220 "$BIN" --config="$INI" \
  --path=/opt/data/local/comi-hd-repo/release/linux/game comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 4
exec 9<>"$FIFO" || exit 1

cnt(){ grep -ac "$1" hd_state.log 2>/dev/null; }
lastinv(){ grep -a 'FRAMESTATE' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*inv=\([0-9]*\).*/\1/p'; }
send(){ printf '%s\n\n' "$1" >&9; }
snap(){
  printf '%-14s room=%s inv=%s invboard_lines=%s invBoardInvActive1=%s framestates=%s\n' \
    "$1" "$(grep -a 'INVBOARD obj114' hd_state.log|tail -1|sed -n 's/.*room=\([0-9]*\).*/\1/p')" \
    "$(lastinv)" "$(cnt 'inv-board: deferred=1')" "$(cnt 'INVBOARD obj114 .*invActive=1')" \
    "$(cnt 'FRAMESTATE')" | tee -a counts.txt
}
waitinv(){ local z=$1 t=$((SECONDS+$2)); while [ $SECONDS -lt $t ]; do [ "$(lastinv)" = "$z" ] && return 0; sleep 1; done; return 1; }

# Laden abwarten
deadline=$((SECONDS+80))
while [ $SECONDS -lt $deadline ]; do
  if grep -aq 'ROOM CHANGE: entering room' hd_state.log && [ "$(grep -a 'ROOM CHANGE: entering room' hd_state.log|tail -1|sed -n 's/.*room \([0-9]*\).*/\1/p')" != "87" ]; then break; fi
  sleep 2
done
sleep 6
snap nach_laden

# Inventar schliessen, falls offen (Slot kann offen kommen)
if [ "$(lastinv)" = "1" ]; then
  sleep 3
  for ATT in 1 2 3 4; do send "key i"; waitinv 0 8 && break; done
fi
sleep 5
snap baseline_zu
BASE=$(cnt 'inv-board: deferred=1')
sleep 6
snap zu_6s
CLOSED=$(( $(cnt 'inv-board: deferred=1') - BASE ))

# Inventar wirklich oeffnen
send "key i"
waitinv 1 15 || true
sleep 5
snap offen
OPEN=$(( $(cnt 'inv-board: deferred=1') - BASE - CLOSED ))
printf 'ERGEBNIS brett_geschlossen_neue=%s brett_offen_neue=%s\n' "$CLOSED" "$OPEN" | tee -a counts.txt
