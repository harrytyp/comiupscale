# BEFUND 31d – Schiffsansicht: zwei Schiffe im HD-Bild, eines in 8 Bit?

**Ergebnis:** In Raum 41 zeigen HD-Bild und 8-Bit-Referenz desselben Frames dieselbe Zahl
zusammenhaengender Vordergrundflaechen; in 120 geprueften Frame-Paaren gibt es **kein Frame,
in dem das HD-Bild eine zusaetzliche Schiffsflaeche hat**. Die Behauptung aus #31 ist damit
fuer das vorhandene Raum-41-Material widerlegt; der Code bleibt unangetastet.

## 1. Aufnahmeversuche im Lane-Build (Zahlen und Ursache)

Binary `scummvm/fork/build-x11/scummvm` (Lane `fix/lane-c31`, Stand `a5abb206`), Display `:99`,
Raum-ID jeweils aus `/opt/data/projects/comi-hd/work/dumps/hd_room.txt` = **41**.

| Aufrufvariante | geschriebene `h*.ppm` | Raum-ID | Ergebnis |
|---|---:|---:|---|
| `--boot-param=41`, `HD_CAPTURE_ROOM=41`, `HD_EXIT_AFTER=400` | **0** | 41 | Abbruch |
| `--boot-param=40`, `HD_CAPTURE_ROOM=40`, `HD_EXIT_AFTER=90` | **0** | 40 | Abbruch |
| `--boot-param=9` + FIFO `room 41` | **0** | 41 | Abbruch |
| `--boot-param=9` + FIFO `room 41` + `HD_CAPTURE_INV=1` | **30** | 41 | Frames da, aber Inventar offen |
| `--boot-param=9`, `HD_JUMP_ROOM=41`, `HD_EXIT_AFTER=200` | **0** | 41 | Abbruch |

Die Null-Laeufe sind kein Startraum-Problem: Der Raum 41 wird geladen, die Aufnahme ist
scharf, aber das Inventar ist offen. Das steht in der Trace `hd_skip.log`
(`HD_TRACE_SKIP=1`):

```
draw n=30 room=41 hdroom=41 scale=4 bg=1 inv=1 armed=1 shots=0
capture-skip inv=1 frame=31 room=41 comp=2560x1920
```

`inv=1` schliesst die Aufnahme ohne `HD_CAPTURE_INV` aus. Genau deshalb endet der Lauf mit
der bereits bekannten Zeile (hier aus `reports/konform/issue31b/run_room41.log`, Zeile 1046):

```
WARNING: HD_DUMP_SEQ ist gesetzt, aber keine einzige Aufnahme geschrieben
(Raum 41, Aufnahme scharf=1). Messung abgebrochen statt stiller Leermessung.!
```

Mit `HD_CAPTURE_INV=1` entstehen 30 Frames (`reports/konform/issue31d/cap41b/`), der
Inventarzustand bleibt aber die ganze Zeit `inv=1`; FIFO-Kommandos nach `room 41` werden in
diesem Zustand nicht mehr abgearbeitet (`JEV HARNESS: ROOM 41` ist die letzte
FIFO-Zeile). Diese Aufnahme ist fuer die Schiffspixel daher nicht brauchbar.

## 2. Ausgewertetes sauberes Frame-Paar

Fuer die Pixelzaehlung wird deshalb der vorhandene saubere Raum-41-Lauf mit geschlossenem
Inventar benutzt (Material aus `BEFUND_31`, Abschnitt 6):

```
/opt/data/projects/comi-hd/work/dumps/issue28_runs/room41_fix_natural_20261203-105102/
```

120 Frames `h00000..h00119` (1280x960) und `r00000..r00119` (640x480), `inv=0`,
`cam.txt` mit Kamera je Frame. Das Paar `h00010`/`r00010` liegt zur Nachrechnung unter
`reports/konform/issue31d/`.

Messung (`reports/konform/issue31d/measure_schiffe.py`, Regel `max|RGB-Differenz| > 40`
gegen den geladenen HD-Hintergrund `0041_shipcom2.png` bzw. die 8-Bit-Extraktion
`0041_bg.png`; Mauszeiger 80x56 im HD-Bild ausgeschlossen, Mindestflaeche 800 h-Pixel bzw.
100 r-Pixel):

| Groesse | Wert |
|---|---:|
| gepruefte Frame-Paare | **120** |
| HD und 8 Bit gleich viele Flaechen | **120 / 120** |
| davon beide 2 Flaechen | **119** |
| beide 1 Flaeche (Frame 0, untere Flaeche noch nicht im Bild) | **1** |
| HD mehr Flaechen als 8 Bit | **0** |

Frame 10 als Beispiel (HD-Boxen sind exakt 2x die 8-Bit-Boxen, HD-Flaechen ca. 4x):

| | HD `h00010` | 8-Bit `r00010` |
|---|---|---|
| Flaeche 1 (Schiff) | 32.129 h-Pixel, Box `(44,273)-(201,593)` | 7.901 Pixel, Box `(22,137)-(100,296)` |
| Flaeche 2 | 4.352 h-Pixel, Box `(34,796)-(127,907)` | 1.073 Pixel, Box `(17,398)-(63,453)` |

Die einzige HD-only-Flaeche ist der **Mauszeiger**: 17.920 h-Pixel = 80x56 Bildschirm-Pixel,
Bildschirmbox `(70,31)-(149,86)`. In der 8-Bit-Referenz ist diese Region punktgleich mit dem
Hintergrund (maximale Differenz 0). Das ist kein Schiff.

## 3. Zeichnungs-Log: zwei Schiffs-Akteure, in beiden Ebenen

Der Raum-41-Log aus `reports/konform/issue31/before_room41/hd_state_room41.log`
(`--boot-param=41`, 400 Frames, `HD_TRACE_DRAW=1`) zeichnet je Frame **zwei Kostueme und ein
Objekt**:

```
DRAW objekt  obj=831 hd=(224,680) 8bit=(56,170) sz=(320x256)      (Windsock)
DRAW kostuem actor=2  costume=0244 cel=0 hd=(1120,540) 8bit=(280,135) blit=312x648
DRAW kostuem actor=18 costume=0245 cel=0 hd=(1124,548) 8bit=(281,137) blit=320x464
```

Das sind die beiden Schiffe (Akteur 2 und Akteur 18); sie liegen fast deckungsgleich
uebereinander und bilden deshalb im Bild **eine** grosse sichtbare Flaeche. Beide werden als
Buehnen-Akteure gezeichnet, also auch in der 8-Bit-Referenz `r*.ppm`, die den gesamten
Buehneninhalt enthaelt. Die 14 `BLAST_DUMP`-Stichproben haben je einen Eintrag; eine zweite
HD-Zeichnung des Schiffes gibt es im Log nicht.

## 4. Bewertung

Die Beobachtung "HD zeigt zwei Schiffe, die 8-Bit-Referenz nur eines" laesst sich mit dem
vorhandenen sauberen Raum-41-Material nicht reproduzieren: Beide Bilder tragen dieselben
zwei Schiffs-Akteure, und die Flaechenzaehlung ist in allen 120 Frames identisch. Es gibt
keinen HD-only-Zusatz ausser dem Mauszeiger. **Kein Fix**, keine Codeaenderung.

Offener Rest: Ein sauberer Raum-41-Lauf mit `inv=0` direkt aus dem Lane-Build gelingt derzeit
nicht, weil `--boot-param`/`HD_JUMP_ROOM`/FIFO den Raum mit offenem Inventar betreten und
FIFO-Kommandos dort nicht mehr verarbeitet werden. Fuer eine lane-eigene Wiederholung muesste
zuerst ein Weg gefunden werden, das Inventar vor der Aufnahme zu schliessen
(z. B. Savegame-Start statt `--boot-param`).

## 5. Dateien

```
Befund             reports/konform/BEFUND_31d.md
Vergleichsbild     reports/konform/issue31d/vergleich_schiffe.png  (NEAREST, beschriftet)
Frame-Paar         reports/konform/issue31d/h00010.ppm, r00010.ppm
Messskript         reports/konform/issue31d/measure_schiffe.py
Messdatensatz      reports/konform/issue31d/messung_schiffe.csv
Lane-Aufnahmen     reports/konform/issue31d/cap41b/  (30 Frames, inv=1, nicht ausgewertet)
Diagnose-Logs      reports/konform/issue31d/diag40.log, diag41.log, diag9.log, fifo41.log,
                   cap41.log, cap41b.log, jump41.log
```
