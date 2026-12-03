# Befund Issue #16 – Schatzraum: Beutel, alter Diamant im Hintergrund

Lane: `/opt/data/worktrees/comi-b`, Branch `fix/lane-b16`, Basis `cd1a9e53`.
Datum: 2026-12-03. HD-Modus 4x, interner Komposit 2560x1920.

## Kurzfassung

- Der Issue-Text nennt **Raum 9**. In diesem Pack ist Raum 9 die Kanonenkammer
  (`0009_cannon.png`). Der Schatzraum mit Beutel und Diamant ist **Raum 12**
  (`0012_treasure.png`); dort liegen `343 nickel-bag` und `344 cursed-ring`.
- **Punkt 1 (Beutel)**: nicht reproduzierbar. Der 8-Bit-Beutel ist exakt die Roh-Cel
  `_0000` an `(168,320)` / `64x40`; HD zeichnet bei `hd=(672,1280)` / `256x160`,
  also exakt Faktor 4,00. HD-Komposit gegen HD-Asset: bester Versatz `(0,0)`.
- **Punkt 2 (Diamant)**: reproduziert und behoben. Im Diamant-Rechteck weichen nach dem
  Aufnehmen vorher **1627/2304** Pixel (`>25`) vom HD-Hintergrund ab, nachher **0/2304**.
- Ursache ist **nicht** der HD-Hintergrund und **nicht** eine eingebackene Layer-Datei,
  sondern `step2.5`: die HD-Textur eines aufgenommenen Raumobjekts wurde weiter gezeichnet,
  weil der lokale `ObjectData`-Eintrag mit `state & 0xF != 0` stehen bleibt.

## Raum und Objekte

`ROOM CHANGE: entering room 9` (Log `reports/konform/issue16/neu_before/run.log` bzw.
`hd_state.log`) listet für Raum 9 u.a. `275 cannon-treasure-door`, `284 cannon-door-keyhole`,
`280 hook-object`, `279 ramrod-object` – keinen Beutel, keinen Diamanten.

Der Schatzraum ist Raum 12; `ROOM OBJ` dort:

```
oi=11 obj=343 fl=0 state=1 pos=(168,320) sz=(64x40)  name=nickel-bag
oi=12 obj=344 fl=0 state=0 pos=(192,328) sz=(24x24)  name=cursed-ring
```

`object_map.json` (HD-Pack) fuehrt beide nur fuer Raum 12. Ein Beutel ist `nickel-bag`
(343), der "Diamant" ist der `cursed-ring` (344) mit Diamantfassung.

## Punkt 1 – Beutel: Lage und Massstab

Messung aus `neu_after` Frame 55 (`r00018` / `h00018`), Kamera `0,0`,
8-Bit-Rechteck `(168,320)-(232,360)`:

| Vergleich | MAD | exakt |
|---|---:|---:|
| 8-Bit-Rechteck vs. Roh-Cel `nickel-bag_0000` (Innenmaske 1392 px) | **0,00** | **1392/1392** |
| 8-Bit-Rechteck vs. Roh-Cel `nickel-bag_0001` (gleiche Maske) | 83,47 | 66/1392 |
| HD-Komposit vs. HD-Asset `0012_nickel-bag_0000.png` (2x, Maske 6536 px) | 3,18 | 334/6536 |

Versatzsuche HD-Asset gegen HD-Komposit: Minimum bei `dx=0, dy=0` (MAD 3,18);
jede Verschiebung wird schlechter. Position und Massstab:

```
8bit=(168,320) sz=64x40   hd=(672,1280) sz=256x160
Faktor x=4,00 y=4,00 w=4,00 h=4,00
```

Die Position setzt `gfx.cpp:2950`: `int64 hdX = (int64)xPos * hdW / MAX(1, visW);`
(und `hdY` analog). Die Zustandswahl laeuft ueber `hdPackState()` (`gfx.cpp:1777`,
COMI-Zustand 1 -> HD-Datei `_0000`), daher wird die richtige Beutel-Cel gezeichnet.
Ein Positions-/Skalierungsfehler des Beutels ist mit dem aktuellen Stand nicht belegbar;
die HD-Datei ist eine Neuzeichnung, keine Pixelkopie der Roh-Cel.

## Punkt 2 – Diamant nach dem Aufnehmen

Aufnehmen per FIFO: `act 7 343` (Beutel), danach `act 7 344` (Ring). Danach ist
`whereIsObject(344) = WIO_INVENTORY` (`JEV OBJSTATE ... where=0`).

Gemessen wird das 8-Bit-Rechteck des Rings `(192,328)-(216,352)` im HD-Komposit
gegen den HD-Hintergrund `bg_0012.png`, exakt wie der Dump mit 2x2-Mittelwert
verkleinert (`hdWriteCompositeShotScaled`, `gfx.cpp:1425`). Frame 451 (`h00150`),
Kamera `0,0`, beide Objekte im Inventar:

| | Abweichung >25 | Abweichung >60 | MAD |
|---|---:|---:|---:|
| VORHER (ohne Fix) | **1627/2304** | 1187/2304 | 139,71 |
| NACHHER (mit Fix) | **0/2304** | 0/2304 | 2,46 |

Reproduzierbar ueber die Spaetframes 130..153 (jeweils identisch).

Der HD-Hintergrund enthaelt den Diamanten nicht: `bg_0012.png` im Ring-Rechteck
gegen das HD-Ring-Asset ergibt MAD 150,44 ueber Alpha. `objects_layers/0012_cursed-ring_0000.png`
ist ein 2560x1920-RGBA-Vollbild-Cutout mit Alpha-Rechteck `(768,1312)-(864,1408)`
und nur 0,18 % deckenden Pixeln; der Lader liest zur Laufzeit nur `objects/`
(`hd_object_manager.cpp`, `buildObjectPath`/`getObjectSurface`), `objects_layers/`
wird nicht geladen.

## Ursache und Fix

`o6_pickupObject()` ruft `putState(obj, 1)` und haengt das Objekt ins Inventar; der
lokale `ObjectData`-Eintrag bleibt mit `state & 0xF != 0` stehen. `step2.5` mass
Sichtbarkeit am Zustand und zeichnete die alte HD-Textur jeden Frame erneut. Die
8-Bit-Maske in `renderHDComposite` konnte denselben Kasten ebenfalls als Vordergrund
ueber das HD-Bild legen.

Fix in `scummvm/fork/engines/scumm/gfx.cpp` (19 Zeilen):

- `renderHDComposite` (Maske), `gfx.cpp:2211`:
  `if (mod.fl_object_index == 0 && whereIsObject(mod.obj_nr) != WIO_ROOM) continue;`
- `step2.5` (HD-Textur), `gfx.cpp:2857`:
  `if (od.fl_object_index == 0 && whereIsObject(od.obj_nr) != WIO_ROOM) { ... continue; }`

Damit werden Raumobjekte, die nicht mehr im Raum liegen (aufgenommen, in einen anderen
Raum verschoben), weder maskiert noch als HD-Textur gezeichnet. FLOBJs (`fl_object_index != 0`)
und Inventarobjekte bleiben unberuehrt.

## Sichtpruefung

Der direkte Aufruf

```
SICHT_BIN=/opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  bash /opt/data/projects/comi-hd/autopilot/sicht.sh 16 9
```

wurde auf getrennten Displays (`:96` HD, `:97` 8-Bit) ausgefuehrt:
`8bit=(640,480)`, `hd=(1600,1200)`, Korrelation **0.126** (`unsicher`). Grund: der
HD-lose Lauf bringt den `boot-param` nicht in denselben Raum/Moment; das 8-Bit-Bild
zeigt nicht Raum 12. Deshalb stammt das abgelegte Paar aus einem Lauf, gleicher Frame
451, Kamera `0,0`: `h00150.ppm` (HD-Komposit) gegen `r00150.ppm` (8-Bit-Ebene), auf
`1280x960` skaliert, Korrelation **0.829** (>0,8). Das ist ein echtes Paar desselben
Moments, kein Ersatzbild. Details in `reports/sicht/16/meta.json` und `index.html`.

## Dateien

- `reports/konform/issue16/measure_issue16.py`, `messung_issue16.txt` – Messung
- `reports/konform/issue16/make_vergleich_issue16.py` – Bilder
- `reports/konform/issue16/vorher_nachher_diamant.png` – NEAREST-Zoom, VORHER/NACHHER
- `reports/konform/issue16/beutel_vergleich.png` – 8-Bit / HD-Komposit / HD-Asset
- `reports/konform/issue16/roh_cel/12_nickel-bag_*.png` – extrahierte Roh-Cels
- `reports/konform/issue16/neu_before/`, `neu_after/` – Logs und HD-Sequenz (h/r)
- `reports/sicht/16/` – meta.json, index.html, hd.png, 8bit.png, diff.png, messung.txt

## Nachrechnen

```
cd /opt/data/worktrees/comi-b
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue16/measure_issue16.py
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue16/make_vergleich_issue16.py
```
