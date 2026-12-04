#!/usr/bin/env bash
# Lane-C Kopie von harness/ab_sweep.sh fuer Issue #25 Befund 3.
# Faehrt genau einen hohen Raum mit HD_SCROLL_TEST/HD_AUTO_SHOTS.
# Aufruf: bash run_one.sh <raum> [timeout-sekunden]
set -u
HERE=/opt/data/worktrees/comi-c/reports/konform/issue25b
REPO=/opt/data/local/comi-hd-repo
BIN=/opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm
PY=/opt/data/local/comi-hd-repo/venv/bin/python3
DUMPS=/opt/data/projects/comi-hd/work/dumps
R=${1:?Raum fehlt}
TMO=${2:-25}
OUT="$HERE/room${R}b"
mkdir -p "$OUT" "$DUMPS"

if pgrep -x scummvm >/dev/null; then
    echo "ABBRUCH: scummvm laeuft bereits" | tee "$OUT/abbruch.txt"
    pgrep -a scummvm
    exit 2
fi

# Vorhandene Bilder wegräumen, nicht löschen.
if [ -n "$(ls -A "$DUMPS/hd_scan" 2>/dev/null)" ] || [ -n "$(ls -A "$DUMPS/hd_refscan" 2>/dev/null)" ]; then
    ARCH="$HERE/archiv/vor_room$R.$(date +%Y%m%d-%H%M%S)"
    mkdir -p "$ARCH"
    for d in hd_scan hd_refscan; do
        if [ -d "$DUMPS/$d" ]; then mv "$DUMPS/$d" "$ARCH/$d"; fi
    done
    echo "vorhandene Dumps nach $ARCH verschoben"
fi
rm -rf "$DUMPS/hd_scan" "$DUMPS/hd_refscan"
mkdir -p "$DUMPS/hd_scan" "$DUMPS/hd_refscan"

cd "$REPO/release/linux" || exit 1
CFG=scummvm_video.ini
: > "$OUT/stdout.log"
DISPLAY=:99 HD_SCROLL_TEST=1 HD_AUTO_SHOTS=1 timeout "$TMO" "$BIN" \
    --config="$CFG" --path=game --boot-param="$R" comi >> "$OUT/stdout.log" 2>&1
RC=$?
echo "raum=$R rc=$RC timeout=${TMO}s" | tee "$OUT/lauf.txt"
cp -f hd_state.log "$OUT/hd_state.log" 2>/dev/null
# Dumps in den Raumordner verschieben (Zuordnung eindeutig).
for d in hd_scan hd_refscan; do
    if [ -d "$DUMPS/$d" ]; then mv "$DUMPS/$d" "$OUT/$d"; fi
done
ls "$OUT/hd_scan" 2>/dev/null | wc -l | sed 's/^/hd_scan bilder: /' | tee -a "$OUT/lauf.txt"
ls "$OUT/hd_refscan" 2>/dev/null | wc -l | sed 's/^/hd_refscan bilder: /' | tee -a "$OUT/lauf.txt"
exit $RC
