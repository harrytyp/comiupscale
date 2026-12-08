# Befund Issue #61 – 8-Bit-Bild hinter dem offenen Inventar

Lane `comi-b`, Branch `fix/lane-b61`, Basis `origin/main` = `b71c6522`.
Frage: Woher kommt das 8-Bit-Bild hinter dem offenen Inventar, und laesst es
sich mit einer kleinen Aenderung an der Inventar-Stelle beheben?

## Ergebnis kurz

Das 8-Bit-Bild kommt nicht vom Inventar-Gate `gfx.cpp:3843` (dort werden nur
HD-Item-Texturen aus der Blast-Queue verworfen), sondern vom Zusammenspiel aus

- **Step 2** (`gfx.cpp:2646`, `renderHDComposite`): die 8-Bit-Ebene wird als
  Vordergrund ueber den HD-Hintergrund geschrieben, auch im Bereich des
  Inventarbretts (Objekt 114), und
- **Step 2.6c** (`gfx.cpp:5043`): das HD-Brett wird nur fuer Texelpixel mit
  Alpha >= 128 gezeichnet. Die durchsichtigen Randpixel des HD-Bretts bleiben
  deshalb auf dem in Step 2 eingetragenen, hochskalierten 8-Bit-Bild stehen.

Das HD-Brett-Asset (`hd/objects/0003_inventory-bg-object_0000.png`,
2560x1888) ist zu **14,19 %** seiner Flaeche durchsichtig (Rand/Kanten). Genau
dort war das Bild 8-Bit, obwohl im HD-Remake der Raumhintergrund sichtbar sein
sollte. Das ist mit einer kleinen Aenderung in Step 2.6c behoben: fuer
durchsichtige Brettpixel wird der HD-Hintergrund aus demselben Ausschnitt wie in
Step 1 eingesetzt, aber nur dort, wo noch der 8-Bit-Palettenwert steht (damit
bereits gezeichnete HD-Objekte/-Kostueme erhalten bleiben).

## Beleg am Code

- `gfx.cpp:3843` (`if (inventar && !hdInventoryActiveThisFrame && !hdInvBoardInBlast)`)
  ist das Gate aus `53447ea1`: es ueberspringt **Inventar-Item-Texturen** in
  Step 2.5b. Es schreibt keinen Hintergrund und ist fuer #61 nicht die Ursache.
- `gfx.cpp:2646` Step 2: `isForeground` (Diff gegen `_hdCleanBackground`,
  `hdMissingMask`) wird als 8-Bit-Farbe in `_hdComposite` geschrieben, ohne
  Ausnahme fuer den Brettbereich.
- `gfx.cpp:5043` Step 2.6c: `hdInvBoardSurf` wird nur bei
  `((pix >> 24) & 0xFF) >= 128` geschrieben; sonst bleibt der Pixel, wie ihn
  Step 2 hinterlassen hat.

Stufenbeleg (Raum 26, offen; `reports/konform/issue61/run26_before/step_open02_*.ppm`,
jeweils gegen `bg_0026.png` und 2x-8-Bit):

| Stufe | Brett-Rand vs HD-Bg | Brett-Rand vs 8-Bit |
|---|---:|---:|
| 1_hintergrund | 0,00 | 7,12 |
| 2_vordergrund | 6,60 | 1,87 |
| 3_objekte / 4_kostueme | 6,77 | 2,05 |

Step 1 ist reiner HD-Hintergrund; Step 2 macht den Rand zum 8-Bit-Bild; die
spaeteren Stufen (inkl. 2.6c) aendern den Rand nicht mehr.

## Messung vorher/nachher

Raum 26 (`bchclub`), Slot 16 laedt direkt dorthin, Inventar per FIFO `key i`.
Randflaeche des HD-Bretts = 174.320 Pixel der 1280x960-Komposition (= 14,19 %).

| Lauf | Rand vs HD-Bg | Rand vs 8-Bit(2x) | Rand exakt 8-Bit (<=2) |
|---|---:|---:|---:|
| VORHER (`run26_before`, h00010) | 7,32 | 0,24 | 99,5 % |
| NACHHER (`run26_steps`, h00009) | 1,16 | 7,63 | 29,2 % |

Der Rand ist nach dem Fix also HD-Hintergrund statt hochskaliertem 8-Bit; die
deckende Brettflaeche bleibt unveraendert (vs HD-Bg 91,47 -> 91,54, vs 8-Bit
9,01 -> 8,86). Die verbleibenden 29,2 % sind flache Stellen, an denen 8-Bit und
HD-Bg ohnehin fast gleich sind.

Nachrechnen:

```bash
cd /opt/data/worktrees/comi-b/reports/konform/issue61
/opt/data/local/comi-hd-repo/venv/bin/python analyse_61.py
# -> analysis_61.txt, BILD_61_vorher_nachher.png
```

Neu aufnehmen (Xvfb :99, kein zweiter ScummVM):

```bash
bash /opt/data/worktrees/comi-b/reports/konform/issue61/run61_steps.sh
```

Das Skript legt `run26_steps/dumps/` und `summary.txt` neu an und archiviert
alte ppm-Dumps im selben Verzeichnis.

## Fix

Eine Stelle, nur dieses Issue (`gfx.cpp` Step 2.6c): im `else` zu
`Alpha >= 128` wird der HD-Hintergrund aus `_hdBackgroundSurface` an
`(srcBgX + mx, srcBgY + my)` geschrieben, wenn an dieser Stelle noch der
8-Bit-Palettenwert steht. Der Palettenwert wird aus `vs`/`_currentPalette`
gelesen, damit ein dort gezeichnetes HD-Objekt oder -Kostuem nicht ueberschrieben
wird.

Eine erste Variante mit `hdAlphaMask` als Schutz hat nicht gegriffen: Step 2.5b
markiert fuer das Inventarbrett (114) den ganzen Kasten in `hdAlphaMask`
(`gfx.cpp:3948`), inklusive der durchsichtigen Randpixel. Sie wurde verworfen;
messen liess sie den Rand nur von 7,32 auf 6,77 sinken. Die Zahlen oben sind die
Endfassung.

## Offen / Grenzen

- Nur Raum 26 gemessen, ein Zustandspaar. Raum 14/22 wurden nicht neu
  aufgenommen; der Mechanismus (Brett-Alpha, Step 2, 2.6c) ist raumunabhaengig,
  die Randform ist es nicht.
- Liegt hinter dem durchsichtigen Brettrand tatsaechlich ein HD-Objekt oder
  -Kostuem, bleibt es durch den Palettenwert-Vergleich stehen. Ein reiner
  8-Bit-Rest (kein HD-Bild) wird dagegen durch HD-Hintergrund ersetzt; das ist
  fuer dieses Issue gewollt, kann aber ein 8-Bit-only-Objekt am Rand entfernen.
- Kein Test auf anderen Brettern/Inventarzustaenden (z. B. Raum 3).
