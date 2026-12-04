# BEFUND_42b – Issue #42: schwarzer Block im Save/Load-Menue Raum 92

Stand: 2026-12-04, Lane `comi-b`, Branch `fix/lane-b42c`.

## Ergebnis in einem Satz

Der schwarze Block ist **keine Objekt- oder Maskenflaeche**, sondern das
**Software-Cursor-Overlay** (`hdDrawCursorInto`, Quelle `CursorMan::getCursorData`,
80x56 RGBA): es wird im 1280x960-Dump auf **x=140..299, y=62..173** gezeichnet
(intern 4x: `ox=280 oy=124`, `k=4`) und ist dunkel, weil die Cursorpixel selbst
**Mittelwert 61 / 75 % unter Luma 40** haben; ohne dieses Overlay misst dieselbe
Region **133.2 / 3.4 % dunkel** statt **62.7 / 74.5 %**.

## Messkette

### 1. Zwischenstufen des Komposits

Aufnahme mit `HD_DUMP_STEPS=1 HD_DUMP_AT=10` (Raum 92, statisch). Die Stufen
werden bei `hdDumpStep` mit Faktor 2 aus dem internen 2560x1920-Komposit
geschrieben, sind also 1280x960 wie die Sequenzdumps.

| Bild | Region x=140..300, y=62..176 |
|---|---:|
| `hd_step_1_hintergrund.ppm` | Mittel 134.2, dunkel 2.8 % |
| `hd_step_2_vordergrund.ppm` | Mittel 133.2, dunkel 3.4 % |
| `hd_step_3_objekte.ppm` | Mittel 133.2, dunkel 3.4 % |
| `hd_step_4_kostueme.ppm` | Mittel 133.2, dunkel 3.4 % |
| Sequenz `before/h00000.ppm` (fertig) | **Mittel 62.7, dunkel 74.5 %** |
| 8-Bit-Referenz `before/r00000.ppm` (x=70..150, y=31..88) | Mittel 132.8, dunkel 3.1 % |

Damit ist die Region nach Schritt 2.5 (Raumobjekte), 2.5b (Blast/Inventar) und
2.6 (Kostueme) noch hell; der Block entsteht erst danach.

### 2. Keine Objektflaeche im Zielrechteck

Mit `HD_TRACE_OBJ=1` wurden alle Blits aus Schritt 2.5 und 2.5b protokolliert,
deren Zielrechteck das Komposit-Rechteck `x=280..600, y=124..352` (intern 4x)
ueberlappt. Ergebnis: **0 `OBJTRACE`-Zeilen** in `run_before.log`, ebenso keine
`step2.8`-/Verb-Overlay-Zeile. Kein Raumobjekt, kein Inventar-/Blast-Objekt und
kein Verb-Overlay schreibt dort.

### 3. Cursor-Overlay als Quelle

Die Differenz `hd_step_4_kostueme.ppm` gegen `before/h00000.ppm` hat exactly
`x=140..299, y=62..173` als zusammenhaengende Aenderungsflaeche (17848 Pixel).
Das ist exakt das Cursor-Rechteck. Die Trace-Zeile aus `run_before.log`:

```
WARNING: CURSORTRACE mx=104 my=56 hs=(34,25) ox=280 oy=124 cw=80 ch=56 k=4 n=4480 mean=61 dunkel=75 bpp=4!
```

Rechnung: Bildposition `(104-34, 56-25) = (70,31)` in 8-Bit-Koordinaten, mal
Skalierung 4 = `(280,124)` intern, mal Dump-Faktor 1/2 = `(140,62)` im
1280x960-Dump; Groesse `80x56` mal 2 = `160x112` = `x=140..299, y=62..173`.
Die Quellpixel des Cursors selbst sind mit `mean=61, dunkel=75 %` bereits dunkel;
der Block ist also kein Alpha-/Blendfehler und keine fehlende HD-Heilung.

### 4. Gegenprobe: Cursor-Overlay unterdrueckt

Nur der Debug-Schalter `HD_SUPPRESS_CURSOR=1` (kein Asset-Tausch, keine
Aenderung am Normallauf) unterdrueckt das Zeichnen in das Komposit. Sonst
identischer Lauf (`run_after.log`):

| Region x=140..300, y=62..176 | Mittel | dunkel (<40) |
|---|---:|---:|
| vorher `before/h00000.ppm` | 62.7 | 74.5 % |
| nachher `after/h00000.ppm` | 133.2 | 3.4 % |
| 8-Bit `before/r00000.ppm` (Referenz) | 132.8 | 3.1 % |

Erwartung 74 % -> nahe 3 % ist damit erfuellt.

## Warum kein Produktionsfix

Die dunkle Flaeche ist der tatsaechliche Mauszeiger an der Position
`(104,56)` des Aufnahmelaufs, nicht ein falsch gezeichnetes Raumobjekt oder eine
Maske. Ein Entfernen des Cursor-Overlays aus dem Komposit wuerde das
Cursorverhalten aendern (vgl. Issue #35) und ist durch keinen Objekt-/Masken-
Befund gedeckt. Der Code bleibt im Normallauf unveraendert; hinzugefuegt sind nur
env-gesteuerte Messtrace-/Ausschlusspfade in `scummvm/fork/engines/scumm/gfx.cpp`
(`HD_TRACE_OBJ`, `HD_SUPPRESS_OBJ`, `HD_TRACE_CURSOR`, `HD_SUPPRESS_CURSOR`).

## Aufnahme

```
FIFO=/opt/data/tmp/jev_cmd_comi-b.fifo   (mkfifo)
cd /opt/data/worktrees/comi-b/run
DISPLAY=:99 JEV_CMD_FIFO=$FIFO HD_CAPTURE_ROOM=92 HD_DUMP_SEQ=1 \
  HD_DUMP_DIR=/opt/data/worktrees/comi-b/reports/konform/issue42b/before \
  HD_EXIT_AFTER=60 HD_TRACE_CURSOR=1 \
  scummvm/fork/build-x11/scummvm --config=.../scummvm_video.ini --path=game \
  --boot-param=92 comi > reports/konform/issue42b/run_before.log 2>&1
```

Nachher-Lauf identisch mit `HD_SUPPRESS_CURSOR=1` und
`HD_DUMP_DIR=.../issue42b/after`. Die Aufnahme ist statisch (`before/cam.txt`
durchgehend `fg=3.0 clean=1 heal=4 mask=0`).

## Bilder und Logs

- `reports/konform/issue42b/vergleich_cursor_region.png` – beschriftetes
  4x-NEAREST-Bild: 8-Bit, HD vorher, HD nachher.
- `reports/konform/issue42b/before_hd_region_4x.png`
- `reports/konform/issue42b/after_hd_region_4x.png`
- `reports/konform/issue42b/8bit_region_4x.png`
- `reports/konform/issue42b/hd_before_h00000.png` (voller 1280x960-Dump)
- `reports/konform/issue42b/hd_after_h00000.png` (voller 1280x960-Dump)
- `reports/konform/issue42b/8bit_r00000.png` (640x480-Referenz)
- `reports/konform/issue42b/run_before.log`, `run_after.log`,
  `run_room92_steps.log`

Commit: `dc7663d2` auf `fix/lane-b42c` (Sachstand; dieser BEFUND-Nachtrag ist der direkte Folgcommit); Messdatensatz:
`before/h00000.ppm`, `after/h00000.ppm`, `before/r00000.ppm`; offener Rest:
keiner fuer die Ursache dieses Blocks (Cursor-Overlay), Objekt-/Maskenfehler in
der Region ausgeschlossen.
