#!/usr/bin/env bash
# Issue #52 Gegenprobe: Inventar wirklich mit Taste i oeffnen, dann messen,
# ob das HD-Brett weiterhin gezeichnet wird (invActive=1).
set -u
LANE=/opt/data/worktrees/comi-b
SLOT=${1:?slot fehlt}
TAG=${2:?tag fehlt}
RUN=$LANE/reports/konform/issue52/run_${TAG}_slot$SLOT
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
FIFO=$RUN/jev_cmd.fifo
mkdir -p "$RUN"
cd "$RUN" || exit 1
rm -f "$FIFO" hd_state.log run.log
mkfifo "$FIFO"
: > "$RUN/counts.txt"

DISPLAY=:99 JEV_CMD_FIFO="$FIFO" HD_STATE_LOG=1 HD_TRACE_INVBOARD=1 HD_TRACE_INVOPEN=1 HD_TRACE_INVKEY=1 \
  HD_LOAD_SLOT="$SLOT" HD_EXIT_AFTER=1000000 \
  timeout -k 5 200 "$BIN" --config="$INI" \
  --path=/opt/data/local/comi-hd-repo/release/linux/game comi > run.log 2>&1 &
PID=$!
sleep 4
exec 9<>"$FIFO" || exit 1

cnt() { grep -ac "$1" hd_state.log 2>/dev/null; }
cntre() { grep -aE "$1" hd_state.log 2>/dev/null | wc -l; }
snap() {
  local label="$1"
  local frm; frm=$(grep -a 'FRAMESTATE' hd_state.log | tail -1 | sed -E 's/.*t=([0-9]+).*/\1/')
  printf '%s frame=%s invboard_deferred=%s invboard_obj114=%s invActive1=%s inv=1_lines=%s framestate=%s keyi=%s drawn_lines=%s\n' \
    "$label" "${frm:-?}" "$(cnt 'INVBOARD overlay deferred=1')" "$(cnt 'INVBOARD obj114')" \
    "$(cnt 'invActive=1')" "$(cnt 'inv=1')" "$(cnt 'FRAMESTATE')" \
    "$(cntre 'INVKEY key ascii=105')" "$(cnt 'inv-board: deferred=1')" | tee -a "$RUN/counts.txt"
}

deadline=$((SECONDS+60))
while [ $SECONDS -lt $deadline ]; do
  if grep -aq 'HD_LOAD_SLOT=' run.log; then break; fi
  sleep 1
done
sleep 8
snap AFTER_LOAD

printf 'keyh i\n\n' >&9; sleep 1
printf 'key i\n\n' >&9; sleep 5
snap AFTER_KEY_I

printf 'dump\n\n' >&9; sleep 2
snap END
exec 9>&-
kill $PID 2>/dev/null
wait $PID 2>/dev/null
echo "rc=$? loglines=$(wc -l < hd_state.log)" | tee -a "$RUN/counts.txt"
