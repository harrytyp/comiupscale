# Befund Issue #54e – Oel in Raum 26 beim Inventar-Oeffnen

Lane B, Branch `fix/lane-b54e`, Basis `origin/main` = `2178cfca`.
Ein ScummVM-Prozess, Slot 99, Laden in Raum 14, per FIFO `room 26`, ~15 Frames
setzen lassen, Dump vorher, eine Taste `i`, warten bis `inv=1`, Dump nachher.
Nur Messung, kein Fix, keine Code-Aenderung.

## Urteil

**(a) Das Inventarbrett verdeckt das Oel in Raum 26 in beiden Ebenen wie bei
Plaque (#54) und Fass (#54c/#54d) – kein HD-only-Verlust, kein echter
Objektzustandsverlust.**

## Objekt

Raum 26 fuehrt in `hd_state.log` als einziges Oel-Objekt
`obj=669 name=tanning-oil-object` (dazu die deckungsgleiche, nicht antippbare
Kopie `obj=678 name=untouchable-tanning-oil-object`, gleiche Position/Groesse).
Gemessen wird `obj=669`:

```
F=137 ROOM OBJ: oi=12 obj=669 fl=0 state=1 pos=(272,184) sz=(24x40) name=tanning-oil-object
F=137 ROOM OBJ: oi=13 obj=678 fl=0 state=1 pos=(272,184) sz=(24x40) name=untouchable-tanning-oil-object
F=181 JEV OBJSTATE: obj=669 name=tanning-oil-object pos=(272,184) sz=(24x40) where=1 untouch=1
F=224 JEV OBJSTATE: obj=669 name=tanning-oil-object pos=(272,184) sz=(24x40) where=1 untouch=1
```

Zustand also vor und nach dem Oeffnen `where=1 untouch=1`; das Oel bleibt im
Raumzustand, es wird nur ueberdeckt.

HD-Zeichenspur fuer `obj=669`: bis F=196 `DRAW`, ab F=197 verdeckt:

```
F=196 DRAW raumobj obj=669 room=26 state=0 hd=(1088,736) 8bit=(272,184) sz=96x160 surf=96x160 fl=0
F=197 SKIP obj=669 verdeckt (Treffer 15 von 54)
```

Hinweis: die deckungsgleiche Kopie `obj=678` wird auch nach F=197 weiter als
`DRAW raumobj obj=678 ...` gezeichnet; das Rechteck ist nach dem Oeffnen
dennoch zu 94.6 % (HD) bzw. 94.7 % (8 Bit) Brettfarbe (siehe unten), d. h. sie
tritt als sichtbares Oel nicht ueber das Brett.

## Tabelle Messpunkt / Wert / Quelle

| Messpunkt | Wert | Quelle |
|---|---|---|
| Build | rc=0, Build-Log leer (kein Neubau) | `run_54e/build.log` |
| Laden | `room=14`, dann `room=26`, `inv=0` | `run_54e/summary.txt` |
| Raum 26 vor Oeffnen | `inv=0`, Dump `h00064`/`r00064`, Frame 193 | `summary.txt`, `dumps/frames.txt` |
| Raum 26 nach Oeffnen | `inv=1`, Dump `h00077`/`r00077`, Frame 232 | `summary.txt`, `dumps/frames.txt` |
| Inventarumschaltung | `inv=0` bei `t=32434`, erster `inv=1` bei `t=32607` | `run_54e/hd_state.log` (`FRAMESTATE`) |
| Objekt vor Oeffnen | `obj=669 ... where=1 untouch=1` bei F=181 | `run_54e/hd_state.log` |
| Objekt nach Oeffnen | `obj=669 ... where=1 untouch=1` bei F=224 | `run_54e/hd_state.log` |
| HD-Spur | `DRAW` bis F=196, ab F=197 `SKIP obj=669 verdeckt (Treffer 15 von 54)` | `run_54e/hd_state.log` |
| Kamera | `sdX=0`, `sdTop=0` vor und nach (xstart=0) | `run_54e/dumps/cam.txt`, `run.log` (`HD CLEAN ... raum=26 xstart=0`) |
| Rechteck | HD 3840 px (48x80), 8 Bit 960 px (24x40) | Objekt `pos=(272,184) sz=(24x40)` |
| HD vor-vs-nach | mean_abs 55.52, pct>40 88.36 % | `analysis_54e.txt` |
| HD nach-vs-Hintergrund | mean_abs 51.43, pct>40 87.50 % | `analysis_54e.txt` |
| 8 Bit vor-vs-nach | mean_abs 53.11, pct>40 88.02 % | `analysis_54e.txt` |
| 8 Bit nach-vs-Hintergrund | mean_abs 53.11, pct>40 88.02 % | `analysis_54e.txt` |
| Brettfarbe HD | vor 40.9 %, nach 94.6 % | `analysis_54e.txt` |
| Brettfarbe 8 Bit | vor 44.6 %, nach 94.7 % | `analysis_54e.txt` |

Hintergrund: HD aus `bg_0026.png` (4x-Ausschnitt, auf 2x verkleinert); 8 Bit aus
`hd_clean_room26.ppm` (`xstart=0`). Die 8-Bit-Vorlage enthaelt laut Kommentar in
`gfx.cpp` Hintergrund **plus Raumobjekte**, deshalb ist `8bit vor-vs-Hintergrund
= 0.00`: das Oel steckt in der 8-Bit-Vorlage und ist damit vor dem Oeffnen
vorhanden. Nach dem Oeffnen aendert sich das Rechteck in beiden Ebenen zu rund
88 % (>40) und ist zu rund 95 % Brettfarbe.

## Mittlere Kanalwerte im Objekt-Rechteck (RGB)

| Ebene | vor | nach | Hintergrund |
|---|---|---|---|
| HD | (131.1, 98.2, 72.9) | (132.1, 64.5, 40.5) | (112.7, 81.5, 66.7) |
| 8 Bit | (127.0, 96.1, 75.2) | (133.7, 65.6, 40.4) | (127.0, 96.1, 75.2) |

Vor dem Oeffnen traegt das Rechteck das Oel/Raumbild, nach dem Oeffnen die
Brettfarbe (Braunton). Das Objekt bleibt mit `where=1` im Raumzustand; Brett
verdeckt es in HD und 8 Bit gleichermassen.

## Logpfade

- `reports/konform/issue54/run_54e/build.log`
- `reports/konform/issue54/run_54e/run.log`
- `reports/konform/issue54/run_54e/hd_state.log`
- `reports/konform/issue54/run_54e/summary.txt`
- `reports/konform/issue54/run_54e/dumps/` (`cam.txt`, `frames.txt`, `h*.ppm`, `r*.ppm`)
- `reports/konform/issue54/run_54e/hd_clean_room26.ppm`
- `reports/konform/issue54/analysis_54e.txt`
- Auswerteskript: `reports/konform/issue54/run_54e_analyse.py`
- Laufskript: `reports/konform/issue54/run_54e.sh`

Nicht gemessen: ob das Oel nach dem *Schliessen* des Inventars wieder erscheint
(nicht Teil dieses Auftrags).
