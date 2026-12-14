#!/usr/bin/env bash
# Zielraum mit geschlossenem Inventar ab dem ersten Frame starten (kein neuer Schalter).
#
# Aufruf (eine Zeile):  bash harness/start_room_inv0.sh <raum>     z.B. 41 oder 58
#
# Weg (alles Bestand in scumm.cpp, kein Code angefasst):
#   HD_LOAD_SLOT=16  laedt den Lane-Spielstand reports/konform/issue61/raum9_run/saves/comi.s16
#   HD_JUMP_ROOM=<raum> springt per startScene (Raumskript laeuft wie im Spiel,
#                    scumm.cpp:3383-3401) statt per --boot-param (Mitte des Raums,
#                    Oberflaeche bleibt offen, BEFUND_31d.md:105-109)
#   HD_HIDE_UI=1     setzt nach dem Sprung _userPut=0 (scumm.cpp:3399-3400), also genau
#                    das SO_USERPUT_OFF, das das Eingangsskript beim Normalweg setzt.
# Aufnahme wie check_inventory_normal_start.sh: HD_AUTO_SHOTS=1, timeout 20.
# Erfolg: hd_state.log nennt ausschliesslich invActive=0 und der Lauf schreibt
# mindestens 15 Frames des Zielraums nach hd_scan (gezahlt per Marker-Mtime).
# Laufverzeichnis (Log, Spielstand-Kopie) landet in _measure_archive/inv0/raum<raum>/.
set -u
ROOM=${1:?Raumnummer fehlt, z.B.: bash harness/start_room_inv0.sh 41}
REPO="$(cd "$(dirname "$0")/.." && pwd)"
BIN="$REPO/scummvm/fork/build-x11/scummvm"
[ -x "$BIN" ] || BIN="$REPO/scummvm/fork/scummvm"
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
SCAN=/opt/data/projects/comi-hd/work/dumps/hd_scan
RUN="$REPO/_measure_archive/inv0/raum$ROOM"
mkdir -p "$RUN/saves"
cp -f "$REPO/reports/konform/issue61/raum9_run/saves/comi.s16" "$RUN/saves/comi.s16"
ln -sfn /opt/data/local/comi-hd-repo/game "$RUN/game"
ln -sfn /opt/data/local/comi-hd-repo/hd "$RUN/hd"
rm -f "$RUN/hd_state.log" "$RUN/run.log"
touch "$RUN/marker"
if pgrep -x scummvm >/dev/null; then echo "FEHLER: scummvm laeuft schon"; exit 1; fi
cd "$RUN" || exit 1
DISPLAY=${DISPLAY:-:99} SDL_AUDIODRIVER=dummy HD_AUTO_SHOTS=1 \
  HD_LOAD_SLOT=16 HD_JUMP_ROOM="$ROOM" HD_HIDE_UI=1 \
  timeout 20 "$BIN" --config="$INI" --savepath="$RUN/saves" --path=game comi > run.log 2>&1
echo "--- Raum $ROOM: rc=$? (124 = timeout wie im Vergleichslauf) ---"
INV=$(grep -oE 'invActive=[0-9]' hd_state.log 2>/dev/null | sort -u | tr '\n' ' ')
echo "  invActive: $INV"
LASTROOM=$(grep -oE 'room=[0-9]+ hdRoom=[0-9]+' hd_state.log 2>/dev/null | tail -1)
echo "  Raum (letzte Meldung): $LASTROOM"
FRAMES=$(find "$SCAN" -name "*_raum${ROOM}_*.ppm" -newer marker 2>/dev/null | wc -l)
echo "  Frames Raum $ROOM: $FRAMES"
if [ "$INV" = "invActive=0 " ] && [ "$FRAMES" -ge 15 ]; then
  echo "INV0_OK raum=$ROOM frames=$FRAMES"
else
  echo "INV0_FEHLGESCHLAGEN raum=$ROOM inv='$INV' frames=$FRAMES"
  exit 1
fi
