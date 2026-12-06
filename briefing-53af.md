# Auftrag: Issue #53 – Restfall vom 06.12. 11:55: HD-Inventarbrett liegt VOR Vordergrundobjekten

Lane: `/opt/data/worktrees/comi-c`, Branch `fix/lane-c53af` (von `origin/main` 8448a512).
Du bist einer von mehreren Agenten: nur im Lane-Verzeichnis arbeiten, auf dem Lane-Branch committen,
nicht pushen, nicht mergen, kein Issue oeffnen/schliessen. Zeitbudget 25 Minuten.

## Lage (belegt, nicht raten)

Melder George22x, 2026-12-06T11:55:45Z in #53:

> It worked in all the rooms tested, except for parts of rooms 15 and 14 (see screenshots). The
> inventory appeared in front of the little pirate in room 15 and in front of the "Welcome to
> Puerto Pollo" sign in room 14.

Heisst: Z-Ordnung. Das HD-Brett deckt Vordergrund zu, der im 8-Bit-Bild darueber liegt.

Codestellen auf main 8448a512 (selbst geprueft, Zeilennummern stimmen):
- `scummvm/fork/engines/scumm/gfx.cpp:5006-5013` Kommentar Issue #37: das Brett wird bewusst NACH
  Raumobjekten, Kostuemen und 8-Bit-UI gezeichnet, damit es nicht von einem spaeter gezeichneten
  HD-Raumobjekt uebermalt wird.
- `gfx.cpp:5014` `if (hdInvBoardDeferred && hdInvBoardSurf && hdInvBoardInBlast)` – das Brett-Komposit
  (Alpha >= 128 schreibt in `_hdComposite`).
- `gfx.cpp:3441` und `:3793-3821` – #52f-Signal (Blast-Eintrag 114). NICHT anfassen.
- `gfx.cpp:2489-2760` Schritt 2 des Komposits: 8-Bit-Vordergrund gegen saubere Vorlage;
  `hdFg8Map[sy * visW + sx]` wird bei `:2757` gesetzt (1 = Vordergrund). Diese Karte ist im
  Brett-Block danach noch verfuegbar. Ob das 8-Bit-Brett selbst in dieser Karte als Vordergrund
  steht, ist offen und muss gemessen werden, bevor du sie als Maske benutzt.

## Ein Ziel

Das HD-Brett soll Vordergrundobjekte (Schild Raum 14, Pirat Raum 15) NICHT mehr zudecken, ohne
#37 (Brett deckt Raumhintergrund) und #52f (Ladefall Slot 14 unterdrueckt) zu brechen.

Vorgehen:
1. Minute 0-6: Geruest-Commit (nur Briefing-Kopie + `reports/konform/BEFUND_53af.md` mit
   Ausgangsstand). Damit ist die Arbeit gesichert, auch wenn der Lauf stirbt.
2. Raum 14 messen: Lauf mit `HD_CAPTURE_ROOM=14`, Inventar per FIFO `inv` oeffnen, Dump-Paar
   h*.ppm / r*.ppm desselben Frames. Region des Schilds: Pixel zaehlen, die im 8-Bit sichtbar sind
   und im HD vom Brett (Alpha) bedeckt werden. Gleiche Formel vor und nach dem Fix.
3. Enger Fix, eine Aenderung. Wenn `hdFg8Map` das Brett selbst als Vordergrund fuehrt, such dir
   einen anderen Weg (z. B. Vordergrundmaske aus Schritt 2 vor dem Brett-Draw einfrieren) – aber
   nur mit Messbeleg, keine zweite Baustelle.
4. Gegenprobe nach dem Fix, dieselbe Region und zusaetzlich: Brett deckt weiter Hintergrund
   (Pixeldifferenz im Brett-Bereich gegen 8-Bit), Ladeabschnitt Slot 14 weiter 0 Brett-Zeilen.
   Beschriftetes VORHER/NACHHER-Bild (NEAREST-Zoom) nach `reports/konform/issue53/`.
5. Befund nach `reports/konform/BEFUND_53af.md`, Rohzahlen nach `reports/konform/issue53/`.
6. Wenn kein belegbarer enger Fix entsteht: Befund + Messung committen, Code unveraendert lassen
   und im Text sagen, was gemessen wurde und was nicht.

## Werkzeuge

Build im Lane-Verzeichnis (nie neues Build-Verzeichnis, keine Extra-Flags):
```
bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-c/scummvm/fork/build-x11
```
Lauf (Xvfb :99 laeuft bereits):
```
FIFO=/opt/data/tmp/jev_cmd_comi-c.fifo
rm -f $FIFO && mkfifo $FIFO
cd /opt/data/worktrees/comi-c/run
DISPLAY=:99 JEV_CMD_FIFO=$FIFO HD_CAPTURE_ROOM=14 HD_DUMP_SEQ=1 HD_DUMP_AT=8 HD_EXIT_AFTER=400 \
  /opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game \
  --boot-param=14 comi
```
Dumps landen in `/opt/data/projects/comi-hd/work/dumps/hd_seq/`: vorher wegraeumen (verschieben,
nicht loeschen), eigene Bilder nach `reports/konform/issue53/` kopieren.
FIFO-Kommandos: `inv`, `close`, `click x y`, `rclick`, `room N`, `dump`.

Stummer Ausstieg (rc=0, keine Ausgabe): erst `pgrep -a scummvm` und `DISPLAY=:99 xdpyinfo` pruefen.

## Randbedingungen

- Zwischendateien nur im Lane-Verzeichnis, nichts loeschen.
- Produktionspack `release/linux/game/hd` nicht anfassen, nur Testpack.
- Nur ein ScummVM-Prozess gleichzeitig.
- `scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat` ist im Arbeitsbaum fremd geaendert:
  nicht committen, nicht zuruecksetzen.
- Commit-Identitaet: `git -c user.name=harrytyp -c user.email=125975248+harrytyp@users.noreply.github.com`.
