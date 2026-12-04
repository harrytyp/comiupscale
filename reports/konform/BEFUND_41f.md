# Befund #41f – Huhn-Zeichenaufrufe Raum 14 (nur Messung)

Lauf: `run/` auf Branch `fix/lane-c41f` (Basis 90364ecb), Xvfb `:99`,
`HD_TRACE_DRAW=1 HD_SPY=1 HD_CAPTURE_ROOM=14 HD_EXIT_AFTER=120`.
Rohdaten: `run/hd_state.log`, `run/hd_stdout_41f.log`, `run/hd_spy_41f.log`.
Auswertung: `reports/konform/issue41/count_huhn_draws.py` → `huhn_aufrufe.csv`.

## Zahlen

- **Bilder:** 120. `grep -o '^F=[0-9]*' run/hd_state.log | sort -u | wc -l`
- **Huhn-Kostueme im Lauf:** nur AKOS 70 (zwei Akteure). AKOS 68 kommt nicht vor:
  `grep -c 'costume 0068' run/hd_stdout_41f.log` = 0,
  `grep -c 'AKOS nr=68 ' run/hd_spy_41f.log` = 0.
- **HD AKOS 70:** 240 Aufrufe, 0 gezeichnet, 240 off-screen.
  `grep -c 'costume 0070' run/hd_stdout_41f.log` = 240;
  `grep -c 'DRAW kostuem.*costume=0070' run/hd_state.log` = 0.
- **8-Bit AKOS 70:** 240 Aufrufe, 240 gezeichnet.
  `grep -c 'AKOS nr=70 ' run/hd_spy_41f.log` = 240.
- **Hennen je Bild:** 2 (min = max = 2), d. h. 240 / 120.
- **Positionen je Huhn (8-Bit):** 2 feste Anker, je 120 Aufrufe:
  `grep 'AKOS nr=70 ' run/hd_spy_41f.log | sed -E 's/.*x=([-0-9]+) y=([-0-9]+)/\1,\2/' | sort | uniq -c`
  → `120 1065,365`, `120 1248,158`.
- **Positionen HD (off-screen):** 9 verschiedene Warnkoordinaten, aber nur 2 Cluster,
  je 120 Aufrufe: links ~`4368..4372,1200..1236`, rechts ~`5064..5120,456..500`.
- **Bilder mit Doppelzeichnung:** formal 120 Bilder mit 2 Aufrufen, aber das sind die
  zwei verschiedenen Hennen (Akteure id=18 und id=19, beide costume 0070 laut
  `grep 'ACTOR: id=1[89] costume=0070' run/hd_state.log`). Keine Henne wird doppelt
  gezeichnet, je Henne 1 Aufruf/Bild.
- **HD gegen 8-Bit:** gleiche Aufrufzahl (2/Bild), aber HD verwirft **beide** Hennen
  in **allen 120** Bildern, waehrend 8-Bit beide zeichnet.

Zusammenfassung reproduzieren:
```
python3 reports/konform/issue41/count_huhn_draws.py \
  --hd-state run/hd_state.log --hd-stdout run/hd_stdout_41f.log \
  --spy run/hd_spy_41f.log --csv reports/konform/issue41/huhn_aufrufe.csv
```

## Ursache (ein Satz, kein Fix)

Die HD-Clipping-Grenze in `scummvm/fork/engines/scumm/gfx.cpp:3931-3935` prueft den
Kostuemanker gegen die Kompositionsbreite `hdW=2560`, obwohl der HD-Hintergrund in
diesem Raum `bg=5984` breit ist (`hdgeom`-Zeile in `hd_state.log`); die Henne bei
`hdCX=5064` liegt damit im Raum, aber ausserhalb von `hdW`, `blitW` wird negativ und
der Aufruf landet im off-screen-Zweig.

## Nachtrag Orchestrator: Grenze dieser Aussage

Der Vergleich "8-Bit zeichnet 240/240, HD 0/240" zaehlt Zeichenaufrufe, nicht sichtbare
Pixel. Im selben Lauf stand die Kamera auf Fenster x=0..640 (`hdgeom camX=0`), die Hennen
aber auf Raum-x 1065 und 1248. Beide Ebenen zeichnen sie also ausserhalb des sichtbaren
Fensters; das 8-Bit-Bild zeigt an diesen Stellen ebenfalls keine Henne. Damit belegt dieser
Lauf **keine sichtbare Abweichung** und keine Doppelzeichnung, sondern:

- HD ruft wie 8-Bit genau 2 Hennen je Bild auf, an zwei festen Ankern, ohne Vervielfachung.
- Der `blitW`-Schnitt gegen `hdW` (2 560 = Fensterbreite) ist der Grund, warum HD den Aufruf
  als off-screen verwirft, sobald der Anker ausserhalb des Fensters liegt. Ob das falsch ist,
  haengt davon ab, ob HD das ganze 5 984 Pixel breite Raumbild komponieren soll oder nur das
  Fenster; das ist in diesem Lauf nicht entschieden.
- Fuer die gemeldete falsche Platzierung oder Anzahl braucht es eine Aufnahme mit den Hennen
  im Bild (Spielstand oder Kamerafahrt nach rechts), sonst ist das Motiv nicht messbar.
