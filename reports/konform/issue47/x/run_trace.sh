#!/usr/bin/env bash
# Issue #47x: neues Melder-Savegame (comi.s15) laden und die HD-Zeichenaufrufe
# je Frame mitschreiben. Nur Messung, kein Codefix.
# HD_TRACE_DRAW=1 schreibt jede gezeichnete HD-Kostuemflaeche (nicht nur alle 30 Frames),
# HD_TRACE_ACTORS=1 zusaetzlich alle belegten Actor-Slots je Frame.
set -u
LANE=/opt/data/worktrees/comi-c
RUN=$LANE/reports/konform/issue47/x/run_trace
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
mkdir -p "$RUN/saves"
# Melder-Savegame unveraendert in den Lane-Speicherpfad legen (Produktion bleibt unberuehrt).
cp "$LANE/reports/konform/issue47/x/comi.s15" "$RUN/saves/comi.s15"
cd "$RUN" || exit 1
rm -f hd_state.log run.log
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi

DISPLAY=:99 HD_STATE_LOG=1 HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 \
  HD_LOAD_SLOT=15 HD_EXIT_AFTER=1200 \
  timeout -k 5 260 "$BIN" --config="$INI" --savepath="$RUN/saves" \
    --path="$LANE/game" comi > run.log 2>&1

echo "EXIT=$?"
grep -a 'HD_LOAD_SLOT=' run.log | tail -1
