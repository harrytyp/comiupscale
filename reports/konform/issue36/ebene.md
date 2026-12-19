# Issue #36 – 8-Bit-Hover-Text wieder ueber dem HD-Inventarbrett (Schritt 2.6c)

Rolle: coder. Kein Build, kein Emulator-/Sichtlauf in dieser Lane; Zahl und
Regress muss der Builder pruefen.

## Code-Ort

Nur `scummvm/fork/engines/scumm/gfx.cpp`:

- `gfx.cpp:820-824` / `:931` / `:950-974`: Vor `drawBlastTexts()` wird der
  8-Bit-Hauptpuffer (`_virtscr[kMainVirtScreen]`) in einen wiederverwendeten
  statischen Puffer kopiert (`hdPreBlastTextPixels`, Groesse `pitch * h`), und
  zwar nach `drawBlastObjects()` und `processUpperActors()`. Im
  `VAR_BLAST_ABOVE_TEXT`-Zweig bleibt das Merken aus (dort liegt Text unter dem
  Brett).
- `gfx.cpp:2754` / `:5681`: `hdInvBoardDrawn` merkt, dass 2.6c das HD-Brett in
  diesem Bild wirklich gezeichnet hat.
- `gfx.cpp:5845-5896`: Nach `drawCostumeEntries(true)` (Verb-Coin, entspricht
  der 8-Bit-Reihenfolge Brett -> Upper-Acts -> Text) und vor Schritt 2.7 wird
  der 8-Bit-Text im Brettkasten wieder in `_hdComposite` geschrieben:
  - Pixel werden nur geschrieben, wenn der aktuelle 8-Bit-Pixel vom Snapshot
    vor `drawBlastTexts()` abweicht. Dadurch wird ausschliesslich der nach dem
    Brett gemalte 8-Bit-Text (z. B. Hover-SAY bei `hdfontoff`) zurueckgeholt,
    nicht das 8-Bit-Brett (liegt bereits im Snapshot).
  - Der `_hdCleanValid`-Schutz, der Akteur-BBox-Schutz (`actorBBoxMask`,
    gfx.cpp:5547-5578, nun vor Schritt 2.6b gebaut) und die
    `hdAlphaMask`-Ausnahme (`hdAlphaMask[...] && !actorFlags.uiOverHd`) sind
    dieselben wie in Schritt 2.6b; HD-Objekte und -Kostueme bleiben in der
    Voreinstellung ueber der 8-Bit-UI.
  - Nur im Brettkasten (`bw/bh/bx0...by1`, wie 2.6c geklippt) anwenden.
  - Log `step2.6g inv-board-blast-text: restored=N rect=(...)` (nur alle 30
    Bilder ausgegeben), kein neuer `getenv`-Schalter.

Alternativ geprueft: Ein einfaches Rueckholbild wie in 2.5 ueber den ganzen
Brettkasten oder ein blosses Vorziehen von 2.6c vor 2.6b wurde verworfen. Beide
wuerden auch das 8-Bit-Inventarbrett ueber die HD-Bretttextur stempeln und
damit #37 neu brechen. Der Snapshot-Vergleich vermeidet genau das.

## Erwartete Zahl (Pruefung durch Builder)

Im selben Repro-Fall (Raum 9, offenes Inventar per `key i`, Hover-SAY
„Heliumballons", `hdfontoff=true`):

- Textpixel in HD-Box `(400,760)-(880,880)` sollen von **0 auf mindestens 640**
  steigen (8-Bit-Bbox `(225,407,388,435)` auf 1280x960 skaliert; Pixel bleiben
  ueber den Skalierungsblock erhalten, faktor ~4 ergibt ~2560 Pixel, nicht die
  HD-Schrift-Glyphe mit 2561 px, aber mindestens die 640 Rohpixel).
- Ohne Brett (obj 114 aus `rooms`/unterdrueckt) unveraendert **2561 Pixel**.
- HD-Brettinhalt ausserhalb der Textpixel bleibt unveraendert (Snapshot-Delta
  schreibt nur Textpixel; keine Aenderung an Alpha, Maske oder Textur).

Vom Builder ausserdem zu pruefen: `hd_state.log` enthaelt die neue Zeile
`step2.6g inv-board-blast-text: restored=...` auf dem offenen Hover-Bild. Wenn
`restored` dauerhaft 0 ist, greift die Anwendung nicht (z.B. weil der Text
bereits vor dem Snapshot im Puffer steht). Kostprobe: `restored` sollte grob
der Zahl der 8-Bit-Textpixel im Brettkasten entsprechen.

## Risiken

- Der Snapshot setzt voraus, dass zwischen dem Zeitpunkt vor `drawBlastTexts()`
  und `renderHDComposite()` nur `drawBlastTexts()` den 8-Bit-Hauptpuffer
  aendert. Das ist fuer den v6-v8-Pfad im derzeitigen Code so (Basis
  `origin/main`); spaetere Aenderungen an der Zeichenreihenfolge in diesem
  Fenster koennten die Differenz verfaelschen.
- `memcpy` liest `vs->pitch * vs->h` Bytes je Bild (typisch 640x480 ≈ 307 KB)
  plus ein Pixelvergleich ueber den Brettkasten. Kein sichtbares Verhalten,
  aber messbare Grundlast; statischer Puffer waechst bei Raumgroessenaenderung
  per `realloc` und gibt sich sonst nicht frei.
- Text, der ueber einem `hdAlphaMask`-HD-Objekt/-Kostuem liegt, wird wie in
  2.6b ueberdeckt; er wird nur dort zurueckgeholt, wo der 8-Bit-Text vorher
  (vor 2.6c) sichtbar war. Die zusaetzliche `actorBBoxMask`-Pruefung stellt
  sicher, dass 8-Bit-Text auch weiterhin nicht ueber ein gezeichnetes
  HD-Kostuem gestempelt wird. Diese Regel ist beabsichtigt und veraendert das
  bisherige Verhalten fuer andere HD-Objekte nicht.
- Sollte der Hover-Text unter `hdAlphaMask` eines anderen HD-Objekts liegen,
  bleibt er wie bisher verdeckt; das ist dann kein #36-Fall. Fuer den
  belegten Raum-9-Fall ist die Maske am Textort 0 (ohne Brett 2561 px sichtbar).
- Das Log `step2.6g` ist die einzige Neuerung in `hd_state.log`; kein neuer
  Schalter, keine Aenderung an `HD_LAYER_MODEL`/`HD_EBENEN_FIX`.
