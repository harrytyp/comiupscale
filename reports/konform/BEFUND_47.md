# Befund #47 – Raum 14: Huhn-Zeichnungen und Doppelung

Stand 2026-12-05, Branch `fix/lane-b-verify`, Binary
`scummvm/fork/build-x11/scummvm` (Commit `25eb9f73`). Nur Messung, kein Fix.

## Messaufbau

Grundlage ist der Savegame-Anhang aus Issue #47 (`comi.zip`, enthaelt `comi.s14`,
Spielstandname `chickens`). Er wurde in einen eigenen Savepfad entpackt; die
Produktionsstaende unter `release/linux/saves` blieben unberuehrt.

```
reports/konform/issue47/savegame/comi.zip  ->  comi.s14
reports/konform/issue47/run_save47/saves/comi.s14
```

Aufnahme mit dem vorhandenen Trace-/Dump-Schalter `HD_TRACE_DRAW=1`, ohne
`HD_REF_WINDOW_ZERO` und ohne neue Debug-Flags:

```
cd reports/konform/issue47/run_save47
DISPLAY=:99 JEV_CMD_FIFO=$PWD/jev_cmd.fifo \
  HD_LOAD_SLOT=14 HD_TRACE_DRAW=1 HD_DUMP_SEQ=1 HD_DUMP_DIR=$PWD/dumps \
  HD_CAPTURE_ROOM=14 HD_EXIT_AFTER=400 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --savepath=$PWD/saves --path=game --boot-param=9 comi
```

`hd_state.log` umfasst die Frames `F=0..399`. Ausgewertet wurde ausschliesslich
dieser Lauf. Der Savegame-Ladevorgang liegt vor Frame 14; deshalb gibt es erst
ab `F=14` Huhn-Zeichnungen.

Hinweis zum Logformat: Die Kostuemplinen heissen tatsaechlich
`DRAW kostuem actor=.. costume=.. hd=(x,y) 8bit=(x,y) blit=..`. Die
Raumobjektlinien heissen `DRAW raumobj obj=..` (nicht `DRAW objekt`). Der
Eigentuemer einer Kostuemzeichnung ist das Feld `actor=`; dieses wurde als
HD-Objektkennung `K` gezaehlt.

## Zahlen

Nachrechnen:

```
python3 reports/konform/issue47/analyze_issue47.py \
  --state reports/konform/issue47/run_save47/hd_state.log \
  --costume 0070 \
  --csv reports/konform/issue47/zaehlung_0070.csv \
  --summary reports/konform/issue47/zusammenfassung_0070.txt
```

Ergebnis fuer Kostuem **0070**:

- 386 Frames mit Zeichnung (`F=14..399`, lueckenlos), 14 Frames vor dem Load ohne 0070.
- `N = 1` Zeichnung pro Frame in allen 386 Frames.
- `M = 1` verschiedene `hd=(x,y)`-Box pro Frame in allen 386 Frames.
- `K = 1` Akteur (immer `actor=24`) pro Frame in allen 386 Frames.
- 0 Frames mit doppelter Box, 0 Frames mit `N > K`.
- 0 Off-screen-Aufrufe fuer Kostuem 0070 in `run.log`.
- Ueber den ganzen Lauf gesehen 9 verschiedene HD-Boxen (Kamera/Animation),
  aber nie zwei davon im selben Frame.

Kontrollmessung ueber die Raum-14-Kostuemfamilie `0067..0070`:

```
python3 reports/konform/issue47/analyze_issue47.py \
  --state reports/konform/issue47/run_save47/hd_state.log \
  --all-chicken \
  --csv reports/konform/issue47/zaehlung_0067-0070.csv \
  --summary reports/konform/issue47/zusammenfassung_0067-0070.txt
```

| Kostuem | Frames mit Zeichnung | N pro Frame | M Boxen pro Frame | K Akteure pro Frame | doppelte Box | N > K |
|---|---:|---|---|---|---:|---:|
| 0067 | 386 | 1 | 1 | 1 (`actor=23`) | 0 | 0 |
| 0068 | 386 | 1 | 1 | 1 (`actor=22`) | 0 | 0 |
| 0069 | 386 | 2 | 2 | 2 (`actor=18,20`) | 0 | 0 |
| 0070 | 386 | 1 | 1 | 1 (`actor=24`) | 0 | 0 |

## Urteil

Fuer das Huhn-Kostuem 0070 gilt in jedem der 386 gezeichneten Frames
**N = M = K = 1**: eine Zeichnung, eine Box, ein Akteur. Es wird weder dasselbe
Kostuem zweimal an verschiedenen Stellen gezeichnet, noch gibt es mehr
Kostuemzeichnungen als zugrunde liegende Objekte.

Auch die Kontrollmessung zeigt keine Doppelung: Wo zwei Zeichnungen eines
Kostuems vorkommen (0069), sind es **zwei verschiedene Akteure** (`actor=18`
und `actor=20`) an **zwei verschiedenen Boxen**. Das ist der paarweise Fall
zweier echter Objekte, also Spielinhalt. Fuer `0067`, `0068` und `0070` ist es
jeweils genau ein Akteur.

Damit liefert dieser Savegame-Lauf keinen Beleg fuer einen Engine-/HD-Doppel-
Zeichenfehler bei den Huhn-Kostuemen. Aus dieser Messung folgt **kein Fix**.
Die im Issue sichtbare Doppelung ist in diesem Stand entweder Spielinhalt
(zwei verschiedene Akteure, insbesondere das 0069-Paar) oder liegt ausserhalb
der hier gezaehlten Kostuem-Zeichenaufrufe.

## Grenzen

- **8-Bit-Pixelvergleich fehlt.** Der Lauf schrieb 19 `h*.ppm`, aber **0
  `r*.ppm`**. In `gfx.cpp:5144` wird die Referenzbreite als
  `MIN(_screenWidth, vs->w - sdX)` berechnet; mit `sdX=856` (siehe
  `run_save47b/dumps/cam.txt`) entsteht keine positive Breite, deshalb keine
  8-Bit-Referenz. Die alten `r*.ppm` aus #41 wurden bewusst nicht verwendet.
  Die 8-Bit-Seite ist daher nur ueber die `8bit=(x,y)`-Felder des Zeichenlogs
  belegt (dort ebenfalls 1 verschiedene Box pro Frame fuer 0070), nicht ueber
  Pixel.
- **Positionstreue der HD-Assets nicht geprueft.** Gezaehlt wurden
  Zeichenaufrufe und deren Boxen. Ob das HD-Bild an der geloggten Box das
  richtige Costume-Cel zeigt, ist damit nicht entschieden.
- **`DRAW raumobj`** kommt nur in den 14 Frames vor dem Load vor (je 2 Objekte);
  nach dem Load werden Raumobjekte als verdeckt uebersprungen. Diese Linien
  sind Hintergrundobjekte und keine Eigentuemer der Huhn-Kostueme.

## Rohdaten

- Skript: `reports/konform/issue47/analyze_issue47.py`
- Zaehlung 0070: `reports/konform/issue47/zaehlung_0070.csv`
- Zaehlung 0067-0070: `reports/konform/issue47/zaehlung_0067-0070.csv`
- Zusammenfassungen: `reports/konform/issue47/zusammenfassung_0070.txt`,
  `reports/konform/issue47/zusammenfassung_0067-0070.txt`
- Logauszuege: `reports/konform/issue47/auszug_hd_state_0070.txt`,
  `reports/konform/issue47/auszug_hd_state_0067-0070.txt`
- Lauf: `reports/konform/issue47/run_save47/hd_state.log`,
  `reports/konform/issue47/run_save47/run.log`
- 8-Bit-Vergleichslauf: `reports/konform/issue47/run_save47b/` (19 HD-Dumps,
  0 Referenzdumps)
