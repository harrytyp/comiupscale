# Befund 55 – Verb-Coin wird vom Inventar verdeckt

Stand: Messung und Code-Analyse abgeschlossen, **kein Code-Fix** (Reproduktion des
Verb-Coin im Harness nicht gelungen). Branch `fix/lane-c55a`, Basis `origin/main` 79e7259e.

## Issue

GitHub #55: Der Verb-Coin liegt hinter dem Inventar statt davor und ist dadurch nicht
bedienbar; reproduzierbar in Raum 9 und laut Melder in allen Raeumen (Build 221).

## Ziel dieser Messung

Pro Frame belegen, in welcher Reihenfolge Verb-Coin und Inventar im HD-Pfad komponiert
werden, und die Z-Ordnung nur bei belegter Ursache korrigieren.

## Messaufbau

- Build `scummvm/fork/build-x11/scummvm` (unveraendert, kein Rebuild), Xvfb `:99`.
- Laeufe mit `HD_STATE_LOG=1`, `HD_TRACE_INVBOARD=1`, `HD_TRACE_INVVERBS=1`,
  `HD_TRACE_INVKEY=1`, `HD_TRACE_DRAW=1`, `HD_DUMP_SEQ=1`, `HD_CAPTURE_INV=1`,
  `HD_CAPTURE_ROOM=9`, `HD_CAPTURE_FRAME=1`, `HD_CAPTURE_STEP=1`.
- Inventar: entweder `inv`-Kommando der FIFO, oder `rclick`, oder Taste `i`.
- Verb-Coin: laut Auftrag `rclick`, zusaetzlich Links-Halten (`press`/`hold`/`release`,
  `VAR_LEFTBTN_HOLD`) und `press`/`hold` auf Ego.
- Skripte: `reports/konform/issue55/run_55a*.sh`; Rohlogs `reports/konform/issue55/run<N>.log`
  und `run<N>_hd_state.log`; Bilderfolgen in `archive_run<N>/`.

## Zahlen (je Lauf)

| Lauf | Aufbau | Frames | davon `inv=1` | `step2.6c` | `INVBOARD overlay` | `drawVerbBitmap:` | `step2.8*` | `drawVerb CALL` |
|---|---|---|---|---|---|---|---|---|
| run2 | Slot 99, Raum 9, `inv`, `rclick` | 794 | 43 | 2 | 44 | 0 | 0 | 0 |
| run3 | Slot 99, Raum 9, `inv`, Links-Halten | 811 | 0 | 0 | 0 | 0 | 0 | 0 |
| run4 | Slot 99, Raum 9, `inv`, Links-Halten | 1058 | 0 | 0 | 0 | 0 | 0 | 0 |
| run5 | `--boot-param=9`, `rclick`, Links-Halten | 266 | 0 | 0 | 0 | 0 | 0 | 0 |
| run6 | Slot 99, Raum 9, `rclick`, Links-Halten | 736 | 61 | 2 | 62 | 0 | 0 | 0 |
| run7 | Slot 99, Raum 9, Taste `i`, Links-Halten | 770 | 4 | 0 | 4 | 0 | 0 | 0 |
| run8 | Slot 99, Raum 9, Links-Halten auf Ego | 536 | 0 | 0 | 0 | 0 | 0 | 0 |

Ergebnis: Das Inventarbrett liess sich in mehreren Laeufen oeffnen (run2, run6, run7;
`inv=1` bis 61 Frames, `INVBOARD overlay deferred=1` bis 62 Frames). Der **Verb-Coin
liess sich in keinem Lauf oeffnen**: `drawVerb CALL` = 0, `drawVerbBitmap:` = 0,
`step2.8*` = 0, `FRAMESTATE ... verb=0x0` in allen Frames. Damit fehlt der direkte
Vorher-Beleg „beide gleichzeitig sichtbar“; ein Fix auf dieser Grundlage waere geraten.

Nebenbefund fuer die Reproduktion: Das `inv`-Kommando ist wirkungslos, solange
`VAR_INVENTORY_SCRIPT == 0`. Im Log steht dann
`F=<n> INVKEY call i=1 var=0 room=9` und `JEV HARNESS: INVENTORY 1 invScript=0`.
Das Brett erschien in run2/run6 erst durch `rclick`, in run7 durch Taste `i`.

## Belegte Zeichenreihenfolge im HD-Pfad (Code, Lane-Baum)

Die 8-Bit-Reihenfolge in `drawDirtyScreenParts()`:

1. `updateDirtyScreen(kVerbVirtScreen)`/`kTextVirtScreen` (`gfx.cpp:562` ff.)
2. `drawBlastObjects()` – hier liegt das Inventarbrett (Objekt 114)
3. `processUpperActors()` (`gfx.cpp:662`/`:670`) – V8-Sonderweg fuer Verb-Coin
4. `drawBlastTexts()`
5. `updateDirtyScreen(kMainVirtScreen)` und danach `renderHDComposite()` (`gfx.cpp:613` ff.)

`processUpperActors()` (`actor.cpp:2556`, Kommentar `actor.cpp:2554`) zeichnet genau die
Aktoren mit `_layer < 0` nach den Blast-Objekten. In `processActors()` (`actor.cpp:2362`)
werden dieselben Aktoren aus dem normalen Aktor-Durchlauf ausgeschlossen. Das ist der
8-Bit-Weg, der den Verb-Coin ueber die Inventartruhe legt.

Die HD-Komposition `renderHDComposite()` baut das Bild dagegen in dieser Reihenfolge neu:

- Step 2.6b (8-Bit-UI, `gfx.cpp:4888`): kopiert 8-Bit-Pixel aus der **Main**-VS in das
  HD-Komposit.
- Step 2.6c (verzoegertes Inventarbrett, `gfx.cpp:5008`/`:5014`): komponiert die
  HD-Brett-Textur **danach** deckend ueber das Komposit.
- Step 2.6d (`gfx.cpp:5043`): zeichnet die Inventaritems erneut ueber das Brett.
- Step 2.8/2.8b (`gfx.cpp:5105`/`:5125`): komponiert HD-Verb-Overlays
  (`_hdVerbSurface` bzw. `vst->hd_obj_nr`) – also HD-Verb-Coin **nach** dem Brett.

Daraus folgen zwei sich ausschliessende Faelle:

- Ist der Verb-Coin ein **HD-Verb** (`vst->hd_obj_nr > 0`, Textur vorhanden), wird er in
  2.8/2.8b **nach** dem Brett gezeichnet und liegt korrekt oben.
- Ist der Verb-Coin ein **Aktor mit `_layer < 0`** (der in `actor.cpp:2554` beschriebene
  8-Bit-Weg), wird sein HD-Kostuem in Step 2.6 gezeichnet; das verzoegerte Brett (2.6c)
  folgt danach und deckt ihn zu.

## Kandidaten (nicht als Ursache bewiesen)

1. **Oberste Prioritaet:** Step 2.6c (`gfx.cpp:5014`) komponiert das HD-Brett nach Step 2.6
   (Kostueme inkl. `_layer < 0`). Der HD-Pfad kennt den Vorrang aus `processUpperActors`
   (`actor.cpp:2554`) nicht. Fix-Ansatz: Kostueme mit `_layer < 0` erst nach 2.6c/2.6d
   zeichnen (Spiegel von `processUpperActors`), nicht das ganze Brett vor die Kostueme
   ziehen (sonst liegen normale Figuren ueber der Truhe).
2. **Falls der Verb-Coin kein HD-Kostuem hat:** Er wird als 8-Bit in die Main-VS gezeichnet
   und von 2.6b uebernommen; dann deckt 2.6c ihn ebenfalls zu. Dann muesste der 8-Bit-Anteil
   der oberen Aktoren (bzw. der Verb-VS) nach dem Brett erneut komponiert werden.
3. **Falls der Verb-Coin ein HD-Verb ohne Asset ist** (`hd_obj_nr == 0` oder
   `hasObject() == false`): `drawVerbBitmap` faellt auf 8-Bit zurueck; 2.8/2.8b bleiben leer
   (in allen Laeufen `step2.8* = 0`). Dann fehlt die HD-Textur, nicht die Reihenfolge.

## Was fuer den Fix noch fehlt (naechster Lauf)

Der Verb-Coin muss im Harness wirklich geoeffnet werden. Die reine
`press`/`hold`-Injektion (`VAR_LEFTBTN_HOLD`) hat ihn in run3/run4/run6/run7/run8 nicht
erzeugt. Naechster Schritt: echte SDL-Maus-Events auf dem Xvfb (XTest) statt
FIFO-Injektion, oder den Verb-Coin ueber den Spielweg (Inventartruhe/Klick auf Ego)
ausloesen und mit `drawVerb CALL` (derzeit nur bis `_hdFrameCount <= 600`) sowie
`drawVerbBitmap:`/`step2.6`/`step2.6c` die Reihenfolge je Frame zaehlen. Erst wenn
`drawVerb*` und `INVBOARD overlay deferred=1` im selben Frame auftreten, ist der
Vorher/Nachher-Pixelbeleg (Farbe im Brettbereich: Verb-Coin oder Brett) moeglich.

## Randbedingungen eingehalten

Keine Assets getauscht, nichts geloescht (alte Dumps nur verschoben), Produktionspack
nicht angefasst, kein Fix ohne belegte Ursache.
