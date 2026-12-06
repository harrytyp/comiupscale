# BEFUND Issue #53ac: Raum 22 – Inventar offen, HD-Brett sichtbar?

Lane `comi-b`, Branch `fix/lane-b53ac`, Basis `origin/main` = `5d5f62be`.
Messung mit dem vorhandenen Lane-Build (`HD_TRACE_INVBOARD=1`, `HD_LOAD_SLOT=99`,
`HD_DUMP_SEQ=1`, `HD_DUMP_REF=1`, Xvfb `:99`, ein ScummVM-Prozess).
Kein Umbau des Zeichenwegs, kein Rebuild: der Binaerstand vom 6.12. 10:48
enthaelt bereits `b58a3a63` (Heilung nimmt das Brett aus), `b705a6c8` (#52-Gate)
und `ee8da303` (#53u, Items nach dem Brett).

## Frage

Ist das Inventarbrett in Raum 22 mit dem gemergten Stand (`5d5f62be`) messbar
sichtbar (`vis > need`, `invActive=1`, `INVBOARD overlay deferred=1`) und werden
die Items im Brett gezeichnet? Antwort in Form 1, 2 oder 3 laut Auftrag.

## Statischer Stand (gegengeprueft, nicht neu hergeleitet)

- Heilung nimmt das offene Brett immer aus: `gfx.cpp:2144ff`, Gate
  `invBoardOpen = invVerbSlot > 0 || invStamp != 0 || boardMuster`.
- Deferred Brett nur bei Blast-Treffer `obj114`: gesetzt in `gfx.cpp:3786` im
  Durchlauf der Blast-Queue, ausgewertet in `gfx.cpp:4980`
  (`hdInvBoardDeferred && hdInvBoardSurf && hdInvBoardInBlast`).
- Items werden nach dem verzoegerten Brett neu gezeichnet: `gfx.cpp:5011ff`
  (`step2.6d`), Item-Rechtecke aus 2.5b.

Das reicht fuer ein Urteil nicht allein; deshalb der Lauf unten.

## Lauf

`reports/konform/issue53/ac/run_ac.sh`: Slot 99 laden (Raum 14, 4 Items), Brett
in Raum 14 per `inv close` schliessen, per FIFO `room 22`, dann **je ein**
Melderpfad: genau eine `key i` und danach `rclick 320 2`; nach jedem Pfad wird
gewartet, bis das Inventar offen ist, und ein Dump-Paar (`h`/`r`) geschrieben.
Belege unter `reports/konform/issue53/ac/`.

Hinweis zum ersten Lauf (`archive_20261206_110429`): `keyh i` + `key i` sind
zwei umschaltende Tastendruecke und schliessen das Brett sofort wieder. Der
gueltige Lauf sendet nur eine `key i`; die rclick-Messung war in beiden Laeufen
gleich.

## Messung

### Brett sichtbar – beide Melderpfade

Rohzeilen: `after_key_*.txt`, `after_rclick_*.txt`, `board_trace_key.txt`,
`board_trace_rclick.txt`.

```text
# key i (F=819..850, 32 Bilder mit Overlay)
F=849 INVBOARD obj114 vis=153376 sw=378 sh=472 need=44604 invActive=1 invOpen=0 room=22 userPut=1
F=849 INVBOARD blast obj114 idx=0 count=5 room=22
F=849 INVBOARD overlay deferred=1 surf=2560x1888 pos=(0,0) room=22

# rclick 320 2 (F=871..901; gesamt 82 Overlay-Bilder inkl. key-Fenster)
F=901 INVBOARD obj114 vis=153376 sw=378 sh=472 need=44604 invActive=1 invOpen=0 room=22 userPut=120
F=901 INVBOARD blast obj114 idx=0 count=5 room=22
F=901 INVBOARD overlay deferred=1 surf=2560x1888 pos=(0,0) room=22
```

- `vis=153376 > need=44604` (Faktor 3,4), `invActive=1`, `invOpen=0`.
- `INVBOARD overlay` und `INVBOARD blast obj114 idx=0` treten **paarweise**
  auf: key 32/32, rclick 82/82. Kein Overlay ohne Blast-Treffer; #52-Gate
  greift also nicht faelschlich.
- Vor dem Oeffnen (`F<819`, `F=18`): `vis=4672` bzw. `invActive=0`, kein
  Overlay. Das Brett kommt erst mit der Taste/Klick.

### Items gezeichnet

Spur im selben Lauf (`grep step2.6` in `hd_state.log`):

```text
F=840 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=840 step2.6d inv-items-over-board: items=4 drawn=93583
F=900 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=900 step2.6d inv-items-over-board: items=4 drawn=93583
```

Also 4 Items mit 93583 deckenden Pixeln **nach** dem Brett in beiden offenen
Fenstern (key F=840, rclick F=900).

### Pixelvergleich Brettflaeche HD gegen 8 Bit

`reports/konform/issue53/ac/analyse_ac.py` (Ausgabe `pixdiff.txt`). Der
HD-Dump (1280x960) deckt die vollen 640 logischen Spalten bei 2x ab, die
8-Bit-Referenz in Raum 22 nur den sichtbaren linken Fensterteil (378 Spalten).
Deshalb wird der HD-Dump auf die linken `378*2` Spalten beschnitten und die
8-Bit-Referenz darauf skaliert; ein unbeschnittenes Vollbild verglich zwei
verschiedene Breiten und war unbrauchbar.

```text
Brett zu_vor-oeffnen  idx=00018 mean_abs=7.07 pixels_gt40=4.3%
Brett offen_key-i     idx=00029 mean_abs=5.20 pixels_gt40=2.9%
Brett offen_rclick    idx=00046 mean_abs=5.18 pixels_gt40=2.9%
```

Mit Schwelle 40 liegen im offenen Brett nur 2,9 % der Pixel ueber der Schwelle
und die Abweichung ist kleiner als im geschlossenen Bild: das HD-Brett liegt
deckungsgleich auf der 8-Bit-Brettflaeche.

Item-Kaesten (aus 53u, `hd_x = 2*r_x`):

```text
HD paarweise (4 Items) min/avg/max = 25.8/36.3/46.1
HD Item gegen Leerslot      = 21.9 / 40.1 / 26.5 / 16.0
HD Item gegen 8-Bit-Item    =  6.8 / 13.1 /  8.7 / 59.6
```

Die drei linken Items stimmen eng mit den 8-Bit-Kaesten ueberein und heben
sich vom Leerslot ab. Der vierte Kasten (`r_x=370..450`) liegt ausserhalb der
378 breiten Referenz, daher der grosse Wert 59,6; er ist ueber die Spur
(`items=4`) und die HD-Paarwerte belegt, nicht ueber diesen Randvergleich.

## Urteil: Form 1

Das Brett ist in Raum 22 mit `5d5f62be` messbar sichtbar: in beiden
Melderpfaden `vis=153376 > need=44604`, `invActive=1`, `INVBOARD blast obj114
idx=0`, `INVBOARD overlay deferred=1`, und die Brettflaeche stimmt mit
`pixels_gt40=2,9 %` (Schwelle 40) mit 8 Bit ueberein. Die vier Items werden
nach dem verzoegerten Brett gezeichnet (`step2.6d items=4 drawn=93583`). Es
gibt keinen Ursachenbefund 2 und daher keinen Codefix in diesem Lauf.
