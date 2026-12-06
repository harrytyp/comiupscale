# Befund Issue #54f – Oel in Raum 26 nach dem Schliessen des Inventars

Lane B, Branch `fix/lane-b54f`, Basis `origin/main` = `c7d78fb9`.
Ein ScummVM-Prozess, Slot 99, Laden in Raum 14, per FIFO `room 26`. Drei
Zeitpunkte im selben Lauf: (1) `inv=0` vor dem Oeffnen, (2) `inv=1` nach einer
Taste `i`, (3) `inv=0` nach erneutem `i` (Schliessen). Je ein Dump, zwischen
Oeffnen und Schliessen 69 Frames. Nur Messung, kein Fix, keine Code-Aenderung.

## Urteil

**(a) Das Oel ist nach dem Schliessen wieder da: das Rechteck ist deckungsgleich
mit dem Zustand vor dem Oeffnen (HD und 8 Bit `mean_abs=0.00`, `pct>40=0.00`),
es lag also nur Verdeckung durch das Inventarbrett vor, kein Zustandsverlust.**

## Objekt und Spur

Raum 26 fuehrt `obj=669 name=tanning-oil-object pos=(272,184) sz=(24x40)`
(dazu die deckungsgleiche Kopie `obj=678 untouchable-...`, hier nicht gemessen).
Der Objektzustand bleibt in allen drei `dump`s `where=1 untouch=1`:

```
F=187 JEV OBJSTATE: obj=669 name=tanning-oil-object pos=(272,184) sz=(24x40) where=1 untouch=1
F=235 JEV OBJSTATE: obj=669 name=tanning-oil-object pos=(272,184) sz=(24x40) where=1 untouch=1
F=295 JEV OBJSTATE: obj=669 name=tanning-oil-object pos=(272,184) sz=(24x40) where=1 untouch=1
```

HD-Zeichenspur fuer `obj=669` an den drei Dump-Frames 202 / 241 / 310:

```
F=202 DRAW raumobj obj=669 room=26 state=0 hd=(1088,736) 8bit=(272,184) sz=96x160 surf=96x160 fl=0
F=205 SKIP obj=669 verdeckt (Treffer 15 von 54)
F=241 SKIP obj=669 verdeckt (Treffer 15 von 54)
F=244 SKIP obj=669 verdeckt (Treffer 15 von 54)
F=245 DRAW raumobj obj=669 room=26 state=0 hd=(1088,736) 8bit=(272,184) sz=96x160 surf=96x160 fl=0
F=310 DRAW raumobj obj=669 room=26 state=0 hd=(1088,736) 8bit=(272,184) sz=96x160 surf=96x160 fl=0
```

`SKIP` also nur von F=205 bis F=244 (waehrend `inv=1`); ab F=245 wieder `DRAW`.
Kamera in allen drei Dumps `sdX=0 sdTop=0`, `HD CLEAN ... raum=26 xstart=0`.

Rechteck: `pos=(272,184) sz=(24x40)` in 640x480. HD-Dump ist 2x, also
`(544,368)` mit `48x80` = 3840 px; 8 Bit `(272,184)` mit `24x40` = 960 px.
Die im Auftrag genannte HD-Breite `x=544..640` (96 px) passt nicht zu `sz=(24x40)`
und zur Zeichenspur `hd=(1088,736) sz=96x160` im 4x-Raum; gemessen wurde das aus
`pos/sz` abgeleitete 2x-Rechteck `(544,368) 48x80`, wie in #54e.

## Tabelle Messpunkt / Wert / Quelle

| Messpunkt | Wert | Quelle |
|---|---|---|
| Build | rc=0, Build-Log leer (kein Neubau) | `run_54f/build.log` |
| Laden | `room=14`, dann `room=26` | `run_54f/summary.txt` |
| Zeitpunkt 1 (vor Oeffnen) | `inv=0`, Dump `h00067`/`r00067`, Frame 202 | `summary.txt`, `dumps/frames.txt` |
| Zeitpunkt 2 (offen) | `inv=1`, Dump `h00080`/`r00080`, Frame 241 | `summary.txt`, `dumps/frames.txt` |
| Zeitpunkt 3 (geschlossen) | `inv=0`, Dump `h00103`/`r00103`, Frame 310, Schliessen per `key i` | `summary.txt`, `dumps/frames.txt` |
| Inventarumschaltung | `inv=0` -> `inv=1` -> `inv=0`; Abstand open->close 69 Frames | `summary.txt`, `run_54f/hd_state.log` (`FRAMESTATE`) |
| Objektzustand | `obj=669 ... where=1 untouch=1` bei F=187, F=235, F=295 | `run_54f/hd_state.log` |
| HD-Spur | F=202 `DRAW`, F=205..244 `SKIP obj=669 verdeckt`, F=310 `DRAW` | `run_54f/hd_state.log` |
| Kamera | `sdX=0`, `sdTop=0` fuer alle drei Dumps | `run_54f/dumps/cam.txt` |
| Rechteck | HD 3840 px (48x80), 8 Bit 960 px (24x40) | Objekt `pos=(272,184) sz=(24x40)` |
| HD pre-vs-open | mean_abs 55.52, pct>40 88.36 % | `analysis_54f.txt` |
| HD pre-vs-close | mean_abs 0.00, pct>40 0.00 % | `analysis_54f.txt` |
| 8 Bit pre-vs-open | mean_abs 53.11, pct>40 88.02 % | `analysis_54f.txt` |
| 8 Bit pre-vs-close | mean_abs 0.00, pct>40 0.00 % | `analysis_54f.txt` |
| HD Pixel pre-vs-close | 3840 von 3840 identisch, 0 Pixel >40 | `analysis_54f.txt` |
| 8 Bit Pixel pre-vs-close | 960 von 960 identisch, 0 Pixel >40 | `analysis_54f.txt` |
| Brettfarbe HD | pre 40.9 %, open 94.6 %, close 40.9 % | `analysis_54f.txt` |
| Brettfarbe 8 Bit | pre 44.6 %, open 94.7 %, close 44.6 % | `analysis_54f.txt` |
| HD pre/close-vs-Hintergrund | je mean_abs 28.47, pct>40 30.63 % (identisch) | `analysis_54f.txt` |
| 8 Bit pre/close-vs-Hintergrund | je mean_abs 0.00, pct>40 0.00 % (identisch) | `analysis_54f.txt` |

Hintergrund: HD aus `bg_0026.png` (4x-Ausschnitt, auf 2x verkleinert); 8 Bit aus
`hd_clean_room26.ppm` (`xstart=0`, enthaelt Hintergrund plus Raumobjekte).

## Mittlere Kanalwerte im Objekt-Rechteck (RGB)

| Ebene | pre | open | close | Hintergrund |
|---|---|---|---|---|
| HD | (131.1, 98.2, 72.9) | (132.1, 64.5, 40.5) | (131.1, 98.2, 72.9) | (112.7, 81.5, 66.7) |
| 8 Bit | (127.0, 96.1, 75.2) | (133.7, 65.6, 40.4) | (127.0, 96.1, 75.2) | (127.0, 96.1, 75.2) |

`pre` und `close` sind in beiden Ebenen kanalgleich; nur `open` traegt die
Brettfarbe. Damit ist das Oel nach dem Schliessen unveraendert wieder sichtbar.

## Logpfade

- `reports/konform/issue54/run_54f/build.log`
- `reports/konform/issue54/run_54f/run.log`
- `reports/konform/issue54/run_54f/run_console.log`
- `reports/konform/issue54/run_54f/hd_state.log`
- `reports/konform/issue54/run_54f/summary.txt`
- `reports/konform/issue54/run_54f/dumps/` (`cam.txt`, `frames.txt`, `h*.ppm`, `r*.ppm`)
- `reports/konform/issue54/run_54f/hd_clean_room26.ppm`
- `reports/konform/issue54/analysis_54f.txt`
- Auswerteskript: `reports/konform/issue54/run_54f_analyse.py`
- Laufskript: `reports/konform/issue54/run_54f.sh`
