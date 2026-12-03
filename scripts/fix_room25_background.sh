#!/usr/bin/env bash
# Raum 25 (Riesiges Banjo): den richtigen Hintergrund erzeugen und einsetzen.
#
# Befund 2026-09-26: Im HD-Paket lag unter dem Namen, den die Engine fuer Raum 25 laedt
# (backgrounds/0025_banjo.png), eine Aussenlandschaft. Raum 25 ist innen die Holzbuehne mit dem
# riesigen Banjo. Folge im Bild: gruener Farbschleier um die Figur, Partikelrauschen und eine
# hell ausgewaschene Flaeche, wo der Hintergrund fehlte.
#
# Nachtrag 2026-12-03 (#31): Die damalige Quelle backgrounds/0060_bg.png aus dem Roharchiv ist
# NICHT Raum 25, sondern der Hotel-Hof von Raum 60 (bytegleich zur Extraktion von Raum 60). Im
# HD-Bild stand dadurch oben rechts ein Gesicht aus dem Hotel-Hof, waehrend die Banjo-Figur
# darunter gezeichnet wurde. Die richtige Quelle ist die Extraktion aus den Spieldaten
# (harness/extract_rooms.py, backgrounds/0025_bg.png, 1280x480). Sie wird mit dem dokumentierten
# Modell (realesrgan-x4plus-anime) vervierfacht und unter dem Namen eingesetzt, den die Engine
# laedt. Der alte Stand bleibt als .prev erhalten.
#
# Aufruf: bash scripts/fix_room25_background.sh
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/.venv-upscale/bin/python"
WORK="${WORK:-/tmp/raum25_bg}"
mkdir -p "$WORK/in" "$WORK/out"

EXTRACT_PY="${EXTRACT_PY:-/opt/data/local/comi-hd-repo/venv/bin/python}"
echo "=== Rohbild aus den Spieldaten extrahieren (Raum 25) ==="
"$EXTRACT_PY" "$ROOT/harness/extract_rooms.py" "$WORK/in" 25 2>&1 | tail -3
SRC="$WORK/in/backgrounds/0025_bg.png"
test -f "$SRC" || { echo "FEHLER: $SRC nicht erzeugt" >&2; exit 1; }

echo "=== Hochskalieren (4x, RealESRGAN_x4plus_anime_6B) ==="
"$PY" "$ROOT/scripts/upscale_esrgan.py" --input "$WORK/in/backgrounds" --output "$WORK/out" --pattern "*.png" 2>&1 | tail -3

echo "=== Einsetzen (alle vier Kopien) ==="
"$PY" - "$WORK/out/0025_bg.png" "$ROOT" <<'PYEOF'
import sys, os, shutil
from PIL import Image
src, root = sys.argv[1], sys.argv[2]
print("  neue Groesse:", Image.open(src).size)
for rel in ("release/linux/hd", "release/linux/game/hd", "release/windows/hd", "scummvm/fork/hd"):
    dst = os.path.join(root, rel, "backgrounds", "0025_banjo.png")
    if os.path.exists(dst):
        shutil.copyfile(dst, dst + ".prev")
    shutil.copyfile(src, dst)
    print("  %-24s gesetzt" % rel)
PYEOF
echo "fertig"
