# Befund 55g – Verb-Coin + offenes Inventar als Pixelpaar messen

Stand: 2026-12-07. Lane `comi-b`, Branch `fix/lane-b55g`, Basis `origin/main` `e554e43a`.
Fortsetzung von `reports/konform/BEFUND_55f.md`.

## Issue

GitHub #55: Der Verb-Coin erscheint hinter dem Inventar statt davor und ist dadurch nicht
bedienbar; reproduzierbar in Raum 9, laut Melder in allen Raeumen.

## Frage

Verdeckt das HD-Inventarbrett den bereits erzeugten Verb-Coin, und an welcher Stelle der
HD-Komposition (`gfx.cpp`) passiert das?

Teilfragen:

1. Laesst sich der Coin nach 55f (linke Taste auf der Szene, Inventar zu) erzeugen und im
   Bild bestaetigen, und bleibt er beim Oeffnen des Inventars in derselben Kamera sichtbar?
2. Welche Pixel/BBox aendern sich zwischen Coin-Frame und Coin+Inventar-Frame, und liegt
   die Coin-Flaeche innerhalb der vom HD-Brett neu geschriebenen Flaeche?
3. Wird der Coin im 8-Bit-Layer ueber oder unter dem Inventar gezeichnet?
4. An welcher Zeichenreihenfolge-Stelle (`file:line`) liegt die Verdeckung?

## Messaufbau (geplant)

- Build ueber den Wrapper, Xvfb `:99`, Slot 99, Raum 9, `HD_CAPTURE_STEP=1`,
  `HD_CAPTURE_FRAME=1`, HD-Framedumps nach `/opt/data/projects/comi-hd/work/dumps/hd_seq/`.
- Coin nach 55f: Cursor `(440,160)`, linke Taste auf der Szene bei geschlossenem Inventar.
- Danach Inventar oeffnen (`inv`/rechte Taste) und denselben Spielzustand mit/ohne Brett
  dumpen (diagnostischer Zwischenstand vor/nach Step 2.6c bei identischem Frame).
- Pixelvergleich: geaenderte Pixel, BBox, Brettkoordinaten; Gegenprobe im 8-Bit-Layer.
- Nur bei belegter Verdeckung: minimale Aenderung, die Coin-Actors im HD-Komposit nach
  Step 2.6c/2.6d zeichnet, danach dieselbe Messung erneut.

## Suchliste

| Ort | Was pruefen |
|---|---|
| `gfx.cpp` Step 2.6 | HD-Kostueme inkl. `_layer < 0` (Coin) |
| `gfx.cpp` Step 2.6b | 8-Bit-UI ueber den Kostuemen |
| `gfx.cpp` Step 2.6c | HD-Inventarbrett deckend ueber dem Komposit |
| `gfx.cpp` Step 2.6d | Inventaritems erneut ueber dem Brett |
| `gfx.cpp` Step 2.8/2.8b | HD-Verb-Overlays nach dem Brett |
| `actor.cpp` `processUpperActors()` | 8-Bit-Coin ueber der Inventartruhe |
| `gfx.cpp` `renderHDComposite()` | Reihenfolge der HD-Schritte |
