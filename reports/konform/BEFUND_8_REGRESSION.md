# BEFUND 8 – Schatten-Regression zwischen 9efcbb4f und e988e02d

**Ergebnis vorab:** In Raum 44 ist der Guybrush-Schatten auf `e988e02d` mit einem
frisch gebauten `build-x11` **transparent**, nicht deckend. Die Messung trifft die
8-Bit-Vorlage auf 0,004 genau. Der Schattencode selbst ist zwischen `9efcbb4f` und
`e988e02d` **byte-identisch**; `git log -S` findet in diesem Bereich keine Aenderung
an `shadowMinY`, `a0schatten`, `_shadowPalette` oder `istSchatten`. Eine im Bereich
liegende Code-Regression des #29-Pfads ist damit ausgeschlossen. Ein deckender
braun-roter Schatten liess sich auf `e988e02d` nicht reproduzieren.

## 1. Reproduktion und Messkriterium

Raum 44, eigener Lauf auf `:95`, Binary aus diesem Lane-Baum (`build-x11/scummvm`,
gebaut auf `e988e02d`). Aus **einem** Lauf liegen HD-Komposit `h*.ppm` und 8-Bit-
Vorlage `r*.ppm` desselben Frames vor.

```
cd /opt/data/worktrees/comi-b/run
DISPLAY=:95 HD_CAPTURE_ROOM=44 HD_DUMP_SEQ=1 \
  HD_DUMP_DIR=/opt/data/worktrees/comi-b/reports/konform/issue8/run_head_b8b/dumps \
  HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=20 HD_FIXED_DELTA=20 HD_EXIT_AFTER=70 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=44 comi
```

Fenster wie BEFUND_29/8: 8-Bit `x 295..331, y 284..311`, HD-Komposit `x 590..662,
y 568..622` (Faktor 2). Boden ohne Schatten: `y 624..679`. Nachrechnen:

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue8/mess_b8b.py \
  reports/konform/issue8/run_head_b8b/dumps
```

## 2. Messung auf `e988e02d`

Drei Frames (0, 1, 2 des Aufnahmelaufs, statische Szene), identische Werte:

```
HD-Schatten   Mittel RGB (168,8 / 137,2 / 71,8)   Luma 139,2
HD-Boden      Luma 177,7
Verhaeltnis Schatten/Boden  0,783      Deckung 21,7 %
dunkler als Boden -20       2554 / 4088 Pixel
8-Bit-Schatten Mittel RGB (167,1 / 139,9 / 74,2) Luma 140,5  Verhaeltnis 0,787
```

Zusaetzlich mit `HD_CAPTURE_FRAME=100, STEP=100, EXIT_AFTER=320` (Frames 100/200/300)
gemessen: gleiche Werte, Verhaeltnis 0,783. Der Schatten ist also auch nach langer
Laufzeit weich. Ein deckender Schatten muesste ein Verhaeltnis nahe 0 haben.

Vergleich mit dem bereits dokumentierten Stand `d68ecd9f` (BEFUND_8, `run_head`,
Frame 10): HD-Schatten ebenfalls `(168,8 / 137,2 / 71,8)`, Verhaeltnis 0,783. Kein
Unterschied zu `e988e02d`.

Der BEFUND_8 nannte fuer denselben Frame 0,789. Dort ist der Nenner der
HD-Hintergrund unter dem Schattenfenster (Luma 176,3), hier der Bodenstreifen
y 624..679 aus dem Dump (Luma 177,7): 139,2 / 176,3 = 0,789 gegen
139,2 / 177,7 = 0,783. Beide Zahlen beschreiben denselben Schatten mit
verschiedenem Bezug.

## 3. Warum keine Code-Regression im Schattenpfad

- `git diff 9efcbb4f e988e02d -- scummvm/fork/engines/scumm/gfx.cpp` enthaelt
  **0** Zeilen mit `shadow`/`Schatten`; der #29-Block (Alpha-0-Zweig, `shadowMinY`,
  `_shadowPalette`, `a0schatten`) ist unveraendert.
- `git log 9efcbb4f..e988e02d -S shadowMinY` (ebenso `-S a0schatten`,
  `-S _shadowPalette`, `-S istSchatten`) liefert **keinen** Commit.
- `base-costume.cpp` ist in `9efcbb4f..e988e02d` unveraendert.
- `scumm.cpp` aendert in diesem Bereich nur `HD_SCROLL_HOLD` (beide Kameraachsen,
  #26), nichts an Palette/Schatten.

## 4. Geprueft und ausgeschlossen

| Commit | Aenderung | Ausgeschlossen weil |
|---|---|---|
| `5e13970c` #13 | Schritt 2.6b ueberspringt unveraenderte Zeilen | nur UI-Overlay nach Schritt 2.6; Schattenpfad davor unberuehrt. Raum 44 vor/nach identisch |
| `d63129b7`, `363bfe3f`, `5da53fb3` #14 | Raum-Prewarm/Messlogging | nur `loadCostume`-Aufrufe und Ladezeiten; keine Aenderung an Alpha/Palette. Raum 44 identisch |
| `a56ded60` #15 | Inventarsymbole nur bei sichtbarem Brett | nur Inventarobjekte 117..274 |
| `c170f53c` #30 | FRAMESTATE inv | nur Logfeld |
| `4be1272d` #28 | Clean-Background nur nach Streifenzeichnung | betrifft Vorlagen-Aktualitaet, aber Raum 44 und Schiffskarte lieferten mit/ohne `HD_REFRESH_ALWAYS=1` keinen deckenden Schatten |
| `c092dff1` #27 | visX-Deckel | netto Ruecknahme auf den Stand vor #27; Schattenblock unveraendert |
| `1dd3ddde` #26 | Blast-Positionen aller Objekte | Mode-3-Schatten werden im HD-Objektpfad weiter uebersprungen (`gfx.cpp:3408`) |

## 5. Offener Punkt: Raum 40 (Schiffskarten)

In Raum 40 zeigt der HD-Komposit braune Flaechen ueber blauem Wasser (Mittel
`(100 / 39 / 23)` gegen 8-Bit `(37 / 46 / 117)`), ca. 35000 bis 60000 Pixel je Frame.
Das ist jedoch **kein belegter Schattenfehler**: Kamera/Xstart unterscheiden sich
zwischen den Vergleichslaeufen, und die 8-Bit-Referenz wird nur links bis
`vs->w - xstart` abgelegt. Eine belastbare Zuordnung dieser braunen Pixel zu Schatten
gegenueber Schiffskoerpern steht noch aus. Auffaellig: HD Kostuem 0244 hat als
deckende Farbe Mittel `(110,8 / 60,7 / 27,2)` und ist damit farbgleich mit den braunen
Flaechen; ob 0244 in Raum 40 ein Schiff oder ein Schatten ist, ist nicht belegt.

## 6. Entscheidung

Kein Codefix in diesem Lane-Stand: Die behauptete Regression des #29-Pfads ist auf
`e988e02d` nicht messbar, und der Schattencode ist im genannten Commitbereich
unveraendert. Ein Fix waere geraten. Fuer Raum 40 fehlt ein deterministischer
Vorher/Nachher-Lauf mit gleicher Kamera, um die braunen Pixel als Schatten zu belegen.

Offen fuer die naechste Runde: Raum 40 mit fixierter Kamera (`HD_SCROLL_HOLD`) und
identischem Frame aufnehmen und Kostuem 0244/0245 gegen die 8-Bit-Schattenpalette
pruefen.
