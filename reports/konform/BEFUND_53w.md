# BEFUND 53w – Rechtsklick-Pfad (Raum 9, Raum 22 Feld 51/52)

Branch `fix/lane-c53w`, Basis `origin/main` = `2aa08c66`. Build ueber
`build-lane.sh` (rc=0). Nur Messung, kein Engine-Fix. Laufscript
`reports/konform/issue53/w/run_53w.sh`, Rohlogs/PPMs ebenda.

## Ergebnis

| Pfad | Brett im 8-Bit (Pixel % / Objekt) | Brett im HD-Komposit | Verdikt |
|---|---|---|---|
| Raum 9, `rclick 173 318` (Guybrush), 4 Objekte | `obj114 vis=0` (0 %), `inv-board=0`, FRAMESTATE `inv=0` (215 Zeilen) | kein Bild, `invActive=0`, `inv-board=0` | 1 (Pfad/Raumzustand) |
| Raum 9, `rclick 100 400` (Boden) / `396 364` (Objekt) | ebenso 0 %, `inv=0` | kein Bild | 1 (Pfad/Raumzustand) |
| Raum 22 Feld 51, `rclick 380 420` | Brettflaeche 83,16 % >40 (`r00191`→`r00199`) | Brettflaeche 83,66 % >40, `invActive=1`, `overlay deferred=1` | 2 und 3 widerlegt |
| Raum 22 Feld 52, `rclick 600 380` | `inv=1` (`FRAMESTATE`), `invActive=1` (`F=776`) | Brett geoeffnet; kein eigener Dump (200er-Limit) | oeffnet, nicht separat pixelgemessen |

Die Raum-9-Rechtsklicks erreichen den Input-Skript-Pfad:
`F=152 INVKEY input area=2 val=0 mode=2 script=32 room=9 path=mouseScene zone=0 x=173 y=318`.
Das Skript nimmt mit den 4 Objekten (Slot 99, `JEV INV: count=4
objs=100,283,336,343`) sogar den Oeffnungszweig (`startScript script=46`,
`WRITE var=312 old=1 new=3`, `startScript script=50`), aber das 8-Bit-Bild
zeichnet kein Brett: `INVBOARD obj114 vis=0 ... invActive=0`, `inv-board=0`.
Nach dem Harness-Raumwechsel (`room 9`) fehlt also das Inventarhintergrund-
Objekt im Bild; das ist Pfad-/Raumzustand, kein HD-Kompositfehler.

In Raum 22 oeffnet derselbe Rechtsklick das Brett in beiden Ebenen. Die vier
Item-Kaesten sind im HD-Bild klar unterscheidbar: paarweise `mean_abs=36.34`,
gegen den leeren Slot `21.87/40.09/26.47/16.03`. Das Brett ist damit da **und**
hat Inhalt; Aussage 2 (HD laesst es weg) und Aussage 3 (nur ohne Inhalt) sind
widerlegt.

## Verdikt

Aussage 1: Der Rechtsklick-Pfad oeffnet in Raum 9 kein sichtbares Brett; das
liegt an Pfad-/Raumzustand (kein Inventarhintergrund nach dem Raumsprung), nicht
am Fork-Renderer. Kein HD-Zweig- und kein Item-Fix noetig. In Raum 22 oeffnet
Rechtsklick das Brett sichtbar in 8-Bit und HD, mit allen vier Gegenstaenden.

## Rohbelege (aus den genannten Logs)

```text
# room9 (trace2/hd_state.log), Slot 99 -> room 9
F=14  JEV INV: count=4 objs=100,283,336,343
F=152 INVKEY input area=2 val=0 mode=2 script=32 room=9 path=mouseScene zone=0 x=173 y=318
F=152 INVOPEN startScript script=46 flags=0 arg0=0 arg1=0 curslot=20 room=9
F=152 INVOPEN WRITE var=312 old=1 new=3 script=46 room=9
F=152 INVOPEN startScript script=50 flags=1 arg0=0 arg1=0 curslot=21 room=9
F=152 INVBOARD obj114 vis=0 sw=640 sh=472 need=75520 invActive=0 invOpen=0 room=9
inv-board-Zeilen: 0; FRAMESTATE: 215x inv=0

# room22 (run_53w/hd_state.log)
F=577 INVKEY input area=2 val=0 mode=2 script=32 room=22 path=mouseScene zone=0 x=380 y=420
F=577 INVBOARD obj114 vis=153376 sw=380 sh=472 need=44840 invActive=1 room=22
F=577 INVBOARD overlay deferred=1 surf=2560x1888 pos=(0,0) room=22
F=776 INVKEY input area=2 val=0 mode=2 script=32 room=22 path=mouseScene zone=0 x=600 y=380
F=776 INVBOARD obj114 vis=75840 sw=208 sh=472 need=24544 invActive=1 room=22
F=776 INVBOARD overlay deferred=1 surf=2560x1888 pos=(0,0) room=22

# Pixel (h00191 vor / h00199 nach, r00191/r00199)
HD Brettbereich (0,0)-(1280,944): 83,66 % Pixel >40, mean_abs 78,91
8-Bit Referenz y<472 (Kamera x=260): 83,16 % Pixel >40
HD Item-Paare: mean_abs 36,34; Item gegen leerer Slot: 21,87 / 40,09 / 26,47 / 16,03
```

`inv` als Kontrolle oeffnete nicht, weil in diesem Spielstand
`JEV VAR: 57 = 0` (`VAR_INVENTORY_SCRIPT`) ist; die Brettoeffnung laeuft ueber
Script 32/46/50. PPM-Paare: `reports/konform/issue53/w/h00191.ppm`,
`h00199.ppm`, `r00191.ppm`, `r00199.ppm`.
