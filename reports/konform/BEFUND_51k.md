# BEFUND 51k – die beiden uebrigen Flicker-Stellen in Raum 13

**Status:** Messung an den vorhandenen Dumps aus Issue 51j, kein Engine-Lauf, kein
Build, kein Tausch in `hd/`. Grundlage: `reports/konform/issue51j/dumps/` (120 x
`h*.ppm` 1280x960 Kandidatenpack, 120 x `r*.ppm` 640x480 8-Bit-Referenz), Hydra
`frames.txt` (Dump-Index -> Engine-Frame) und `run/hd_state.log` (DRAW-Zeilen).

Nachrechnen (eine Zeile, erzeugt alle Tabellen und das Sichtbild):

```
python3 reports/konform/issue51k/flicker_ab.py
```

Erzeugt `flicker_frames.csv` (alle 120 Frames), `flicker_ab.csv` (Top-5),
`flicker_ab.txt` und `nebel_vorher_nachher.png`.

## 1. Feste Rechtecke

Aus der zeitlichen |Delta|-Karte des h-Bildes (Blockmittel, aus den Dumps
gerechnet) liegen die beiden anderen starken Stellen hier; das zentrale
Nebelfenster `608..736 x 455..591` aus 51j wurde ausgespart.

| Stelle | h-Rechteck (1280x960) | r-Gegenprobe (640x480) |
|---|---|---|
| gesunkene Schiffe rechts | `(1100,650)-(1240,790)` | `(550,325)-(620,395)` |
| Stelle unten links | `(144,880)-(272,944)` | `(72,440)-(136,472)` |

Gegenprobe ist exakt halbiert (`x/2, y/2`); `r` und `h` sind beide 2:1 zueinander
(640x480 -> 1280x960). Gemessen wird je Frame das RGB-Mittel
`(R+G+B)/3` ueber das ganze Rechteck.

## 2. Messung je Stelle (120 Frames)

| Stelle | Bild | Mittel | Std | mean\|d\| | min | max |
|---|---|---:|---:|---:|---:|---:|
| rechts | h | 124,6667 | 1,4674 | 0,8938 | 123,1458 | 127,3926 |
| rechts | r | 124,6327 | 0,1432 | 0,0348 | 124,4332 | 124,8596 |
| unten links | h | 98,0264 | 1,3668 | 0,7031 | 96,5675 | 100,2107 |
| unten links | r | 97,6046 | 0,2360 | 0,1386 | 97,2982 | 98,0430 |

Top-5-Spruenge, jeweils Dump-Index -> Engine-Frame, mit dem Cel-Stand von
`actor=17 costume=0063` (gesunkenes Schiff/Nebel-Overlay) aus `hd_state.log`:

**rechts, h**

| Dump | Frames | Cel vor -> nach | Wert vor -> nach | \|d\| |
|---|---|---|---|---:|
| 100->101 | F101 -> F102 | 67 -> 19 | 127,3890 -> 123,3962 | 3,9928 |
| 4->5 | F5 -> F6 | 67 -> 19 | 127,3890 -> 123,3962 | 3,9928 |
| 52->53 | F53 -> F54 | 67 -> 19 | 127,3890 -> 123,3962 | 3,9928 |
| 57->58 | F58 -> F59 | 54 -> 52 | 123,2871 -> 127,1223 | 3,8352 |
| 9->10 | F10 -> F11 | 54 -> 52 | 123,2871 -> 127,1223 | 3,8352 |

**rechts, r (8-Bit-Gegenprobe)**

| Dump | Frames | Cel vor -> nach | Wert vor -> nach | \|d\| |
|---|---|---|---|---:|
| 116->117 | F117 -> F118 | 36 -> 37 | 124,7007 -> 124,4332 | 0,2675 |
| 68->69 | F69 -> F70 | 36 -> 37 | 124,7007 -> 124,4332 | 0,2675 |
| 20->21 | F21 -> F22 | 36 -> 37 | 124,7007 -> 124,4332 | 0,2675 |
| 47->48 | F48 -> F49 | 2 -> 80 | 124,5935 -> 124,8419 | 0,2484 |
| 95->96 | F96 -> F97 | 2 -> 80 | 124,5935 -> 124,8419 | 0,2484 |

**unten links, h**

| Dump | Frames | Cel vor -> nach | Wert vor -> nach | \|d\| |
|---|---|---|---|---:|
| 89->90 | F90 -> F91 | 77 -> 78 | 100,2107 -> 96,7504 | 3,4604 |
| 41->42 | F42 -> F43 | 77 -> 78 | 100,2107 -> 96,7504 | 3,4604 |
| 98->99 | F99 -> F100 | 72 -> 68 | 99,9598 -> 96,6980 | 3,2619 |
| 50->51 | F51 -> F52 | 72 -> 68 | 99,9598 -> 96,6980 | 3,2619 |
| 2->3 | F3 -> F4 | 72 -> 68 | 99,9598 -> 96,6980 | 3,2619 |

**unten links, r (8-Bit-Gegenprobe)**

| Dump | Frames | Cel vor -> nach | Wert vor -> nach | \|d\| |
|---|---|---|---|---:|
| 89->90 | F90 -> F91 | 77 -> 78 | 98,0176 -> 97,3991 | 0,6185 |
| 41->42 | F42 -> F43 | 77 -> 78 | 98,0176 -> 97,3991 | 0,6185 |
| 80->81 | F81 -> F82 | 64 -> 65 | 97,9668 -> 97,3724 | 0,5944 |
| 32->33 | F33 -> F34 | 64 -> 65 | 97,9668 -> 97,3724 | 0,5944 |
| 59->60 | F60 -> F61 | 51 -> 49 | 97,8470 -> 97,2982 | 0,5488 |

## 3. Zuordnung zu Cel-/Kostuemwechseln

`hd_state.log` zeichnet in Raum 13 pro Engine-Frame genau zwei Objekte:
`actor=17 costume=0063` (wechselnder Cel je Frame) und `actor=1 costume=0064`
(konstant `cel=22` und `cel=16`). Nur `0063` wechselt.

- **rechts:** Alle fuenf h-Spruenge fallen exakt mit einem Cel-Wechsel von
  `costume=0063` zusammen. Die drei groessten sind der Wechsel `67 -> 19`
  (F5->F6, F53->F54, F101->F102) — also genau der in #51 aufgehellte Cel 67.
  Die naechsten beiden sind `54 -> 52`. In `r` sind die drei 67->19-Wechsel
  exakt 0,0000 (keine Aenderung).
- **unten links:** Alle fuenf h-Spruenge fallen ebenfalls mit Cel-Wechseln von
  `costume=0063` zusammen, hier `77 -> 78`, `72 -> 68` und `36 -> 37`; Cel
  67/57 ist an dieser Stelle nicht unter den Top-Spruengen. Auch hier sind es
  ausschliesslich `0063`-Wechsel, kein anderes Objekt aendert sich.
- **Offene Spur:** Keine. Die Objektzuordnung ist ueber die DRAW-Zeilen
  eindeutig: die gemessenen Aenderungen stammen ausschliesslich aus dem
  wechselnden `0063`-Cel; ein Alpha-Mapping Cel-Pixel -> Bildschirm wurde dafuer
  nicht benoetigt.

## 4. Sichtbild

`reports/konform/issue51k/nebel_vorher_nachher.png`: Nebelflaeche
`608..736 x 455..591`, links VORHER (8-Bit `r`, 2x NEAREST hochskaliert),
rechts NACHHER (HD `h`, Kandidat 51i), Frame F=5 (`cel=67`), Beschriftung im
Bild. Erzeugt von `flicker_ab.py`.

## 5. Urteil

Die Stelle **rechts** flackert nur im HD-Bild: in 8-Bit ist sie bei den
groessten Spruengen konstant (|d|=0,0000), im HD-Bild springt sie um bis zu
3,99 Luma — das ist ein HD-Asset-/Upscale-Effekt (dieselben `0063`-Cels wie in
#51), kein Spielinhalt. Die Stelle **unten links** aendert sich auch in 8-Bit
(0,49–0,62 Luma), wird im HD-Bild aber etwa 5–6x staerker (bis 3,46 Luma);
dort ist Spielinhalt (Cel-Animation von `0063`) die Ursache, die das HD-Asset
verstaerkt.
