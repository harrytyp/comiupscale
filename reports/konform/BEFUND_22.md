# Befund Issue #22 – Magenta (SCUMM-Maske 255) in Objekt-/Layer-Texturen

Stand: Branch `fix/lane-b22` auf `origin/main` = `000c6f06`.
Gemessen am ausgelieferten HD-Pack. Produktionspfad im Auftrag:
`/opt/data/local/comi-hd-repo/hd` -> `comi-hd-final/hd`.
Der Spielstart laedt zusaetzlich ueber `--path=game` -> `release/linux/game`
deren `hd/`; beide Kopien wurden getrennt gemessen.

## 1. Messung im Pack

Kriterium (identisch zu `scripts/mask_index.py`): `r > 200`, `b > 150`,
`g < 60`, zusaetzlich deckend `alpha > 128`. Nur deckendes Magenta ist als
Bildinhalt sichtbar. Reproduzierbar mit:
`python3 scripts/count_opaque_magenta.py <ordner>`.

| Ordner | Dateien | deckendes Magenta | Datei(en) |
|---|---:|---:|---|
| `comi-hd-final/hd/objects` (Produktionspack) | 982 | 6726 | nur `0001_logo-logo-object_0000.png` |
| `comi-hd-final/hd/objects_layers` | 234 | 37890 | nur `0001_logo-logo-object_0000.png` |
| `release/linux/game/hd/objects` (geladener Pfad) | 982 | 35453 | nur `0001_logo-logo-object_0000.png` |
| `release/linux/game/hd/objects_layers` | 234 | 37890 | nur `0001_logo-logo-object_0000.png` |

`release/linux/hd/objects` und `release/windows/hd/objects` liefern dasselbe
Bild (jeweils 982 Dateien, 35453 deckende Magenta-Pixel, nur Logo).
In allen 981 uebrigen Objektdateien und 233 uebrigen Layerdateien ist der Wert
0; „Magenta inkl. Teilalpha“ ist ebenfalls 0, es gibt also keine halbtransparente
Restfahne.

Das Logo ist **keine** Maske: `scripts/mask_index.mask_index()` liefert fuer
`objects/0001_logo-logo-object_0000.png` aus
`/opt/data/dist/comi-original-assets.zip` `None` (kein Palettenindex in der
Magentafamilie beruehrt den Bildrand; das Magenta liegt innen und ist Grafik).
Die 0003-Quellen dagegen werden erkannt:
`0003_anchor-icon_0000` Index 255 Randanteil 1.00,
`0003_system-cursor-icon_0000` Index 255 Randanteil 1.00,
`0003_inventory-bg-object_0000` Index 255 Randanteil 0.76.

## 2. Pruefung der Issue-Zahl 912

Die 366 `0003_*`-Texturen (die im Issue als korrigierte Gruppe genannt sind)
haben im aktuellen Pack **0** deckende Magenta-Pixel:

```
python3 scripts/count_opaque_magenta.py \
  '/opt/data/local/comi-hd-repo/comi-hd-final/hd/objects/0003_*.png' \
  '/opt/data/local/comi-hd-repo/release/linux/game/hd/objects/0003_*.png'
# 366 Dateien, deckendes Magenta 0, Magenta inkl. Teilalpha 0
```

Die im Issue/`docs/release-hd-assets-1.0.5.md` genannte Zahl 912 war der
Reststand direkt nach dem v1.0.5-Lauf. Im heute ausgelieferten Stand ist auch
dieser Rest nicht mehr vorhanden; die Zahl laesst sich auf dem aktuellen Pack
nicht mehr nachrechnen, weil sie 0 ist. Das ist kein Widerspruch: #22 ist auf
Texturebene bereits geschlossen, die verbleibenden Magenta-Pixel gehoeren alle
zum Logo-Kunstwerk.

## 3. Reproduktion im Spiel

Eigener Lauf auf Display `:95`, Raum 9 (Kamera/Objekttexturen, HD-Hintergrund
vorhanden), FIFO-Inventar-Kommando nach 6 s:

```
DISPLAY=:95 JEV_CMD_FIFO=/opt/data/tmp/jev_cmd_comi-b.fifo \
  HD_CAPTURE_ROOM=9 HD_DUMP_SEQ=1 HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1 \
  HD_CAPTURE_STEP=10 HD_EXIT_AFTER=400 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=9 comi
```

Ergebnis: **0 deckende Magenta-Pixel** in allen belegten Aufnahmen. Belegt sind
die 15 Frames h00025 bis h00039 in `messung_frames.txt` (je 0), die drei
abgelegten Paare h00010/h00020/h00030 in `reports/konform/issue22/frames/`
(je 0) und das Sichtpaar h00090/r00090 (0). Das Inventar war waehrend der
Aufnahme geoeffnet. Die Gesamtzahl der Dumps und die Frame-Nummer des
Oeffnens stehen nicht im abgelegten Log, und das Dump-Verzeichnis ist beim
naechsten Lauf geleert worden; beides wird deshalb nicht mehr als Zahl
behauptet.

## 4. Code-Pfad

Da die Texturen bereits Alpha tragen, wird der Maskenindex nicht als Farbe
gezeichnet. Der Objektpfad in `gfx.cpp` behandelt Alpha korrekt:

- `scummvm/fork/engines/scumm/gfx.cpp:3243-3257`: `oa == 255` schreibt deckend,
  `oa > 0` blendet gegen das Ziel, `oa == 0` laesst das Ziel unveraendert.
- `scummvm/fork/engines/scumm/hd_object_manager.cpp:100-110`: nur ein
  3-Kanal-PNG wuerde mit `alpha = 0xFF` voll deckend geladen. Alle 982 Objekt-
  und 234 Layer-PNGs im Pack sind bereits RGBA (`PIL`-Moduspruefung), dieser
  Zweig greift also nicht.
- `hd_object_manager.cpp:118-121` (`removeWhiteFringe`, `hdFillAlphaHoles`)
  aendert nur Saum/Alpha-Loecher, nicht die deckende Maskenfarbe.

Ein Renderer-Fix ist damit nicht erforderlich und wurde nicht gemacht, um
#22 nicht mit #23/#24 zu vermischen. Der latente 3-Kanal-Fall bleibt bewusst
bei #23 (Extraktion schreibt die Maske als Alpha/tRNS).

## 5. Sichtpruefung

`bash /opt/data/projects/comi-hd/autopilot/sicht.sh 22 9 25` auf `:99`:
Paar `h00090.ppm/r00090.ppm`, Korrelation **0.859** (> 0.8), mittlere Differenz
18.97, `ausrichtung.txt` = `sicher`. Uebernommen nach `reports/sicht/22/`
(`8bit.png`, `hd.png`, `diff.png`, `messung.txt`, `ausrichtung.txt`,
`run.log`) und `meta.json`/`index.html` erzeugt.

Zusaetzlich im HD-Bild des Sichtpaars (`hd.png`, 1280x960) und in der 8-Bit-
Referenz (`8bit_nativ.png`, 640x480) mit demselben Kriterium gemessen:
0 deckende Magenta-Pixel.

## Ergebnis

Auf `origin/main` und im ausgelieferten Pack ist #22 auf Texturebene behoben.
Alle Objekt- und Layer-Texturen ausser dem Logo enthalten kein deckendes
Magenta; das Logo-Magenta ist per `mask_index` als Kunst belegt. Kein
Renderer-Fix, keine Aenderung am Produktionspack. Die Sichtpruefung liegt vor,
das Issue bleibt bis zur menschlichen Freigabe offen.
