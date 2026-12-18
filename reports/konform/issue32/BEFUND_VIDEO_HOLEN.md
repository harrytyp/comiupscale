# Befund Issue #32 – `install.sh --holen` holt die HD-Videos mit

Stand 2026-12-18, Branch `issue32-video-holen` (Merge von `issue32-video-doku`
`bebcaeb6`, Merge-Commit `ee80c762`; Basis `origin/main` `e1adfbf1`).
Kein Build, keine Kompilierung, keine Emulation, keine echten Pack- oder Video-Downloads.
Fremde Aenderung `scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat` sowie
`opencode.json`/`run/` bleiben unberuehrt. Geaendert: `scripts/install.sh`,
`README.md` und dieser Bericht; `setup.sh` aus `issue32-video-doku` ist uebernommen.

## Quelle der Videos und Zielpfad

- archive.org-Eintrag aus `setup.sh:168-203` (Abschnitt Step 6): Quelle
  `https://archive.org/details/COMI_4k`, Download-Basis
  `https://archive.org/download/COMI_4k` (`setup.sh:176`), Liste per
  `curl -sL "$IA_BASE/"` und Regex auf `.mp4|.avi|.mkv` (`setup.sh:177-182`).
  Die `.ia.mp4`-Derivate werden seit `bebcaeb6` uebersprungen (`setup.sh:185-193`).
- Fuer den Installer wird dieselbe Quelle ueber die archive.org-Metadatenliste
  genutzt, wie im Launcher (`launcher/src/services/videos.rs:17-18`):
  `https://archive.org/metadata/COMI_4k` (Liste) und
  `https://archive.org/download/COMI_4k/<name>` (Datei). Der Launcher filtert
  bereits auf `source=original` und `<SAN>.mp4` (`videos.rs:104-125`).
- Zielpfad: `<ziel>/hd/videos/<SAN>.mp4` (`scripts/install.sh:292-296`) –
  genau der Pfad, den das Spiel sucht (`BEFUND.md` Abschnitt 2,
  `hd_video_player.cpp:103-125`). `pruefe_videos` zaehlt nur echte `*.mp4`
  und ignoriert `*.ia.mp4` (`scripts/install.sh:87-96`).

## Warum kein Eintrag in `scripts/assets_manifest.txt`

Das Manifest-Format ist fest auf GitHub-Release-ZIPs ausgelegt:
`Version | Dateiname | URL | Groesse in Bytes | enthaelt-Bausteine`
(`scripts/assets_manifest.txt:3-4,28-31`). Der Parser verlangt genau 5 Felder,
einen Tag `hd_assets_v*`, eine positive Groesse und eine ZIP-Quelle
(`scripts/generate_release_catalog.py:64-99`). Die Videos sind dagegen eine
dynamische archive.org-Liste ohne GitHub-Release-Tag; archive.org liefert je
Datei `size` und `md5` (kein SHA-256, keine feste Manifestzeile). Erfundene
Groessen oder Pruefsummen waeren falsch. Deshalb eigener Video-Schritt
`hole_videos` in `scripts/install.sh:240-363`, kein Manifest-Eintrag.

## Umsetzung

- `scripts/install.sh:29-30`: Metadaten- und Download-Basis fest hinterlegt.
- `scripts/install.sh:39-42`: `--help`/`-h` zeigt den Video-Pfad
  (`HD-Videos: <ziel>/hd/videos/<SAN>.mp4 (Quelle: https://archive.org/details/COMI_4k)`).
- `scripts/install.sh:87-96,119`: `pruefe_videos` als Baustein `videos` in
  `pruefe_alles`; bei `--aktualisieren` uebersprungen (`AKTUALISIEREN=1`),
  damit Kostueme/Videos/Musik unangetastet bleiben.
- `scripts/install.sh:240-363`: `hole_videos`:
  - holt die JSON-Liste per `curl` oder `wget` in eine Temp-Datei
    (`:242-259`), parst sie mit `python3` (`:260-286`);
  - filtert `source == "original"`, `<SAN>.mp4` (nur Grossbuchstaben/Ziffern,
    kein `.ia.mp4`, keine Derivate), positive `size`, optional 32-stellige
    `md5` (`:264-280`);
  - vorhandene Zieldateien mit passender Groesse werden uebersprungen
    (`:298-307`); vorhandene falsche Groesse bleibt unberuehrt und meldet
    Warnung/Fehler (`:303-305`);
  - `--trocken` zeigt nur Plan/URL/Groesse/MD5, kein Download (`:309-313`);
  - Download atomar in `$ziel.part`, danach Groessen- (`:328-334`) und
    MD5-Pruefung (`:335-353`), erst dann `mv -f` auf `<SAN>.mp4` (`:354`);
    Fehler entfernen `.part` bzw. lassen keine halbe Zieldatei zurueck.
    Bei vorhandenem `.part` wird per `-C -`/`wget -c` fortgesetzt.
- `scripts/install.sh:379-381`: `--holen` ruft `hole_videos` immer auf,
  ausser bei `--aktualisieren`; vorhandene gueltige Dateien werden dabei
  uebersprungen und fehlende ergaenzt.
- `README.md:202-213`: Ein-Befehl-Aussage wieder deckungsgleich (Pakete,
  Aenderungspakete und 4K-Cutscenes nach `hd/videos/<SAN>.mp4`, `.ia.mp4`
  uebersprungen; Wizard-express ruft denselben Installer).
- `README.md:250-258`: `--pruefen`-Liste enthaelt `hd/videos`; `--holen`
  holt nur fehlende Pakete/Videos.
- `README.md:275-281`: Manifest-Abgrenzung korrigiert; `--holen` holt fehlende
  Videos aus `COMI_4k`, prueft Groesse/MD5, ueberspringt Derivate und laesst
  vorhandene gueltige Dateien unberuehrt.
- `README.md:283-291`: Step 3 sagt, dass `setup.sh`, `install.sh --holen` und
  der express Wizard die Videos automatisch holen; ffmpeg-Hinweis bleibt.

## Proben ohne echten Download

Syntax und Hilfe:

```
$ bash -n scripts/install.sh
rc=0, keine Ausgabe

$ bash scripts/install.sh --help | grep -F 'HD-Videos:'
HD-Videos: <ziel>/hd/videos/<SAN>.mp4 (Quelle: https://archive.org/details/COMI_4k)
```

Parser-/Dry-Run-Probe mit lokaler Fixture (fake `curl` nur im Test-PATH,
kein Netz; Fixture: `BBSAN.mp4` original 10 Bytes mit MD5, `FG010GP.mp4`
original 6 Bytes ohne MD5, `BBSAN.ia.mp4` original, `BBSAN_h.264.mp4`
derivative, `COMI_4k.thumbs/BBSAN.jpg` derivative; Ziel mit allen anderen
Bausteinen, `hd/videos` leer):

```
$ PATH="$TEST/bin:$PATH" bash scripts/install.sh --holen --trocken --ziel "$TEST/ziel"
  Keine Manifest-Pakete noetig.
  wuerde holen: videos/BBSAN.mp4 (10 Bytes, MD5 781e5e245d69b566979b86e28d23f2c7)
    https://archive.org/download/COMI_4k/BBSAN.mp4
  wuerde holen: videos/FG010GP.mp4 (6 Bytes, MD5 unbekannt)
    https://archive.org/download/COMI_4k/FG010GP.mp4
  --trocken: 2 Video(s) geplant, nichts heruntergeladen.
== Aenderungspakete
  wuerde anwenden: hd_patch_v1.0.8.zip (hd_assets_v1.0.8, 9244 Bytes)
  wuerde anwenden: hd_patch_v1.0.9.zip (hd_assets_v1.0.9, 31416497 Bytes)
  wuerde anwenden: hd_assets_v1.0.10.zip (hd_assets_v1.0.10, 10696 Bytes)
== Pruefung nach dem Holen
...
fehlt  Videos (hd/videos)
fehlt: 1
rc=1   (erwartet: --trocken laedt nichts, Videos fehlen weiter)
```

Fake-Download-Probe gegen lokale Fixture (fake `curl` schreibt nur Fixture-
Bytes, kein Netz; `.patches` vorbelegt):
Erster Lauf: `BBSAN.mp4` und `FG010GP.mp4` landen atomar in `hd/videos`,
`pruefe_alles` meldet `ok Videos (hd/videos)`, `fehlt: 0`, rc=0. `.ia.mp4`
und Derivate werden weder geladen noch angelegt.
Zweiter Lauf nach Loeschen von `FG010GP.mp4`: `BBSAN.mp4` wird mit
`schon vorhanden` uebersprungen, nur `FG010GP.mp4` wird geladen, rc=0.

Gegenproben:

```
$ grep -c getenv scummvm/fork/engines/scumm/gfx.cpp
21          (unveraendert; keine neuen getenv-Schalter)
$ grep -n "video" scripts/assets_manifest.txt
(kein Treffer, Exit 1; kein Manifest-Eintrag)
```

## Pruefzeilen fuer die Build-Lane

Kein eigener Build/Download ausgefuehrt. Der Builder prueft:

```bash
bash -n scripts/install.sh                                    # Erwartung: Exit 0, keine Ausgabe
bash scripts/install.sh --help                                # Erwartung: Exit 0, enthaelt "HD-Videos: <ziel>/hd/videos/<SAN>.mp4"
bash scripts/install.sh --holen --trocken --ziel <frisches Ziel>
#   Erwartung: listet die Original-Videos aus archive.org/metadata/COMI_4k als "wuerde holen: videos/<SAN>.mp4";
#   keine .ia.mp4-Zeile, kein Download, rc=1 solange Videos fehlen.
bash scripts/install.sh --holen --ziel <Ziel>
#   Erwartung nach echtem Lauf: <Ziel>/hd/videos/<SAN>.mp4 vorhanden, keine *.ia.mp4,
#   exit 0 bei vollstaendiger Installation; zweiter Lauf ueberspringt vorhandene gueltige Dateien.
find <Ziel>/hd/videos -name '*.ia.mp4' | wc -l                # Erwartung: 0
bash scripts/install.sh --aktualisieren --trocken --ziel <Ziel>
#   Erwartung: Video-Schritt wird nicht aufgerufen, hd/videos bleibt unberuehrt.
grep -c getenv scummvm/fork/engines/scumm/gfx.cpp             # Erwartung: 21
grep -n "video" scripts/assets_manifest.txt                   # Erwartung: Exit 1 (kein Eintrag)
```

## Offene Frage (max. 5 Zeilen)

1. Soll `--holen` bei nicht erreichbarer archive.org-Metadatenliste weiterhin
   mit Exit 1 abbrechen, auch wenn in `hd/videos` bereits gueltige Videos
   liegen (dann koennen fehlende nicht geprueft/nachgeholt werden)? Aktuell
   bricht der Video-Schritt in diesem Fall mit Exit 1 ab.

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`:

```
# Score, Stand 2026-12-18T19:36:01Z
COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```

Score bleibt 12 offene Issues.
