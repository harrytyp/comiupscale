#!/usr/bin/env bash
# Ein-Bild-Laufbahn. Aufruf: tools/frame_runner.sh <raum> <slot> <frame> <ausgabe>
# Liefert <ausgabe> (HD) und <ausgabe>_8bit.ppm (8-Bit) plus <ausgabe>.log mit Zeiten.
# Umgebung: SCUMMVM_BIN, SCUMMVM_INI, SCUMMVM_GAME, FRAME_RUNNER_SAVES, DISPLAY.
set -eu
if [ "$#" -ne 4 ]; then
  echo "Aufruf: $0 <raum> <slot> <frame> <ausgabe>" >&2
  exit 2
fi
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 "$DIR/frame_runner.py" "$@"
