# BEFUND 66 – Raum 30: SD-Hintergrund-Flackern beim Erscheinen der Voodoo Lady

**Status:** Reproduziert, Code-Stelle belegt, env-gated Fix gemessen.
Vorher: 2 SD-Hintergrund-Frames in 923 Aufnahmen. Nachher (`HD_66_FIX=1`):
0 in 945 Aufnahmen, dieselbe Sequenz.

Lane: `/opt/data/worktrees/comi-b`, Branch `fix/lane-b66`, Basis `origin/main` (`fc9e33dc`).

## 1. Reproduktion

Laufskript `reports/konform/issue66/run_seq.sh` (ein ScummVM-Prozess,
`--boot-param=30`, FIFO), Build über
`bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-b/scummvm/fork/build-x11`:

```
RUN=/opt/data/worktrees/comi-b/reports/konform/issue66/run4 bash reports/konform/issue66/run_seq.sh
RUN=/opt/data/worktrees/comi-b/reports/konform/issue66/run5 HD_66_FIX=1 bash reports/konform/issue66/run_seq.sh
```

Die Sequenz (Abstände wie im Entdeckungslauf `run1/`): `act 7 711`,
`act 7 707`, Klicks, `act 6 711`, `act 7 710`. Danach erscheint die
Voodoo Lady in ihrem Stuhl (rechtes Bilddrittel) und der Dialog mit ihr
startet (`JEV SAY` im `hd_state.log`, z. B. „Wer bist du und wie konntest
du einfach so erscheinen?“). Genau in dieser Übergangsphase flackert der
Hintergrund zweimal kurz hintereinander.

Glitch-Paar (Vorher-Lauf `run4`, Dump-Index 605):

```
reports/konform/issue66/bilder/h00605.ppm   HD-Komposit (DIV=4, 640x480)
reports/konform/issue66/bilder/r00605.ppm   8-Bit-Referenz desselben Frames
```

`run4/dumps/cam.txt`: `00605 ... fg=98.3 clean=1 heal=25 mask=1 maskpx=302080`
(und identisch `00608`). Trace `run4/hd66.log`:

```
66A frame=605 room=30 fg=302080 fgPct=98.33 mask=1 maskPx=302080 heal=25 ...
66MASK frame=605 room=30 obj=114 state=0 pack=0 rx=0 ry=0 w=640 h=472 fl=3
66MASK frame=608 room=30 obj=114 state=0 pack=0 rx=0 ry=0 w=640 h=472 fl=3
```

## 2. Messung (nachrechenbar)

```
python3 reports/konform/issue66/measure66.py reports/konform/issue66/run4 605 606 607 608 609 610
python3 reports/konform/issue66/measure66.py reports/konform/issue66/run4 --all
python3 reports/konform/issue66/measure66.py reports/konform/issue66/run5 --all
```

Gemessen wird im reinen Hintergrundbereich (Spiel x 8..120, y 8..72):
`diffHR_bg` = mittlere |h−r|-Differenz je Kanal. SD-Rückfall heißt
`diffHR_bg = 0` (HD-Komposit im Hintergrund pixelgenau die SD-Ebene).

```
frame  dump   fg%  diffHR_bg  diffHH1_bg  diffHR_aktor
  605   604   24.2       3.42        0.00          7.57
  606   605   98.3       0.00        3.42          2.93
  607   606   24.2       3.42        3.42          8.07
  608   607   24.4       3.42        0.00          8.97
  609   608   98.3       0.00        3.42          4.78
  610   609   24.3       3.42        3.42          8.73
```

Alle Frames gezählt (`--all`, `diffHR_bg < 0.1`):

- Vorher (`run4`, ohne Fix): `frames=923 sd_bg_frames(diffHR_bg<0.1)=2 [(606, 605, 0.0), (609, 608, 0.0)]`
- Nachher (`run5`, `HD_66_FIX=1`): `frames=945 sd_bg_frames(diffHR_bg<0.1)=0 []`

Im Nachher-Lauf ist der Dialogzustand erreicht (1284 `JEV SAY`-Zeilen,
`fg` steigt auf 23,6 % wie im Vorher-Lauf), nur die zwei Vollbild-Frames
fehlen. Sichtbilder (NEAREST, beschriftet) unter `issue66/bilder/`:
`vorher_glitch_h00605.png`, `vorher_normal_h00604.png`,
`referenz_r00605.png`, `nachher_h00619.png`, `zoom_bg.png`
(Hintergrund-Ausschnitt: links SD-blockig, rechts HD).

## 3. Ursache (Code-Stelle)

Der HD-Hintergrund wird in diesen Frames nicht „vergessen“, sondern in
Schritt 2 (8-Bit-Vordergrund) komplett mit der SD-Ebene übermalt:

1. Maskenschleife `renderHDComposite`
   (`scummvm/fork/engines/scumm/gfx.cpp:2596`): Objekte ohne HD-Fläche
   bekommen eine Maske; alle Maskenpixel gelten in Schritt 2 zwingend als
   Vordergrund und werden in SD-Palettenfarbe auf den HD-Hintergrund
   gemalt. HD-Objekte (2.5) und HD-Kostüme (2.6) malen danach darüber —
   darum bleiben Guybrush, Alligator, Voodoo Lady und das Puppenstück
   scharf, während nur der Hintergrund SD wird.
2. Betroffen ist Objekt 114 (`inventory-bg-object`, 640x472, `fl=3`).
   Die HD-Prüfung dort benutzt den aktuellen Raum:
   `getObjectSurface(114, _currentRoom=30, pack(0))` baut den Pfad
   `objects/0030_inventory-bg-object_0000.png`
   (`hd_object_manager.cpp:67` `buildObjectPath`, `:389`
   `getObjectSurface`). Die Textur existiert nur als
   `0003_inventory-bg-object_0000.png` (Objekt 114 ist in
   `object_map.json` nur für Raum 3 geführt) — die Prüfung meldet
   außerhalb von Raum 3 also immer „keine HD-Fläche“.
3. Normalerweise schützt die Sichtbarkeitsprobe (ab `gfx.cpp:2606`):
   geschlossenes Inventar unterscheidet sich nur an ~640 Pixeln von der
   sauberen Vorlage, die Probe verwirft das Objekt. Beim Erscheinen der
   Voodoo Lady plus Dialogbox weicht das Virt-Bild auf ~24–25 % der
   Fläche von der Vorlage ab (`heal=25`); streift die Probe die
   25-%-Schwelle, gilt das geschlossene Inventarbrett als „sichtbar“ und
   seine Maske (302080 px = 640x472) malt den ganzen Schirm in SD.
   Nach dem Übergang liegt die Abweichung stabil bei 23,6 % unter der
   Schwelle — darum genau zwei Frames kurz hintereinander (im
   Entdeckungslauf `run1` die Frames 702 und 705, gleiche Signatur).

## 4. Fix

Env-gated, eine Stelle (`gfx.cpp:2579`): mit `HD_66_FIX=1` überspringt
die Maskenschleife Objekt 114. Das Inventarbrett wird nicht über diese
Maske gezeichnet, sondern über die eigenen Pfade (verzögertes Brett
2.6c, Blast-Queue 2.5b) — die Maske war für 114 nie der Zeichenweg,
sondern nur ein Fehlalarm der allgemeinen Probe. Ohne die Variable ist
das Verhalten unverändert.

Das ist bewusst kein Umbau der Komposit-Reihenfolge und keine
Änderung an Assets. Die generelle Schwäche (Probe kann fremde
Großflächen wie eine Dialogbox dem Objekt zuschreiben) bleibt für
andere Objekte bestehen; hier ist nur der belegte Vollbild-Fall
abgeriegelt.

## 5. Ergebniszahlen

| Lauf | Bedingung | Frames | SD-Hintergrund-Frames |
|---|---|---|---|
| `run4` | ohne Fix | 923 | 2 (Dump 605, 608) |
| `run5` | `HD_66_FIX=1` | 945 | 0 |

Belege: `issue66/run4/hd66.log`, `issue66/run5/hd66.log`,
`issue66/run4/messung.txt`, `issue66/run4/messung_all.txt`,
`issue66/run5/messung.txt`, `issue66/run5/messung_all.txt`,
Dump-Paare und NEAREST-Zooms unter `issue66/bilder/`.
Die vollständigen Dump-Verzeichnisse (`run4/dumps`, `run5/dumps`) liegen
nur lokal im Lane-Verzeichnis.
