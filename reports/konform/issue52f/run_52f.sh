#!/usr/bin/env bash
# Issue #52f: eigener Lauf auf origin/main (306d00e2, enthaelt Fix b705a6c8)
# plus Signal-Fix: hdInvBoardDeferred haengt am 8-Bit-Blast-Eintrag 114.
# Raum 14 aus Savegame laden, 8 s warten, dann Inventar per Taste i oeffnen und
# wieder schliessen. Brett-Zeilen (INVBOARD overlay deferred=1) werden spaeter pro
# Frame gegen INV-BLAST obj=114 korreliert. Marker ueber FIFO "var 336/337/338"
# liefern die Frame-Grenzen der Abschnitte (nach_laden -> offen -> zu).
set -u
LANE=/opt/data/worktrees/comi-b
BASE=$LANE/reports/konform/issue52f
RUN=$BASE/run
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
SAVE=$LANE/reports/konform/issue47/savegame/comi.s14
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN/saves"
cp -f "$SAVE" "$RUN/saves/comi.s14"
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log counts.txt
mkfifo "$FIFO"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVKEY=1 HD_TRACE_INVBOARD=1 \
  HD_LOAD_SLOT=14 HD_EXIT_AFTER=1000000 \
  timeout -k 5 240 "$BIN" --config="$INI" --savepath="$RUN/saves" \
  --path=/opt/data/local/comi-hd-repo/release/linux/game comi > run.log 2>&1 &
PID=$!
cleanup(){ exec 9>&- 2>/dev/null || true; kill $PID 2>/dev/null; wait $PID 2>/dev/null; }
trap cleanup EXIT
sleep 4
exec 9<>"$FIFO" || exit 1

cnt(){ grep -ac "$1" hd_state.log 2>/dev/null; }
lastinv(){ grep -a '^FRAMESTATE' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*inv=\([0-9]*\).*/\1/p'; }
lastroom(){ grep -a 'ROOM CHANGE: entering room' hd_state.log 2>/dev/null | tail -1 | sed -n 's/.*room \([0-9]*\).*/\1/p'; }
send(){ printf '%s\n\n' "$1" >&9; }
snap(){
  printf '%-14s room=%s inv=%s overlay=%s blast114=%s step26c=%s framestates=%s invticks=%s\n' \
    "$1" "$(lastroom)" "$(lastinv)" "$(cnt 'INVBOARD overlay deferred=1')" \
    "$(cnt 'INV-BLAST obj=114 ')" "$(cnt 'step2.6c inv-board')" \
    "$(cnt '^FRAMESTATE')" "$(cnt 'INVTICK: count=')" | tee -a counts.txt
}
waitinv(){ local z=$1 t=$((SECONDS+$2)); while [ $SECONDS -lt $t ]; do [ "$(lastinv)" = "$z" ] && return 0; sleep 1; done; return 1; }
shot(){ ffmpeg -loglevel error -f x11grab -video_size 2560x1920 -i :99 -frames:v 1 -y "$RUN/shot_$1.png" </dev/null >/dev/null 2>&1; }

# Laden abwarten: Raum 14 muss erreicht sein.
deadline=$((SECONDS+90))
while [ $SECONDS -lt $deadline ]; do
  if [ "$(lastroom)" = "14" ]; then break; fi
  sleep 2
done
sleep 8
# Marker A: Ende Ladeabschnitt / Beginn Oeffnungsversuch.
send "var 336"
sleep 1
snap nach_laden
shot load

# Inventar per Taste i oeffnen (echte Oeffnung ueber die FIFO).
OPEN_OK=0
for ATT in 1 2 3 4; do
  send "key i"
  if waitinv 1 10; then OPEN_OK=1; break; fi
  sleep 2
done
sleep 3
shot offen
# Marker B: Ende Oeffnungsabschnitt.
send "var 337"
sleep 1
snap offen

# Inventar wieder schliessen (nur wenn es offen wurde).
if [ "$OPEN_OK" = "1" ]; then
  for ATT in 1 2 3 4; do
    send "key i"
    if waitinv 0 10; then break; fi
    sleep 2
  done
fi
sleep 3
shot zu
# Marker C: Ende Schliessabschnitt.
send "var 338"
sleep 1
snap zu

# Zusatzbefund: oeffnet der Engine-Schalter das Inventar, falls Taste i es nicht tat?
if [ "$OPEN_OK" = "0" ]; then
  send "inv open"
  sleep 6
  snap inv_switch
fi
echo "ERGEBNIS fertig open_ok=$OPEN_OK" | tee -a counts.txt
