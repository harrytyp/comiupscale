# Befund Issue #61 – 8-Bit-Bereich hinter dem offenen Inventar (Raum 9)

Lane `comi-b`, Branch `fix/lane-b61`, Stand `20f2fd23` (bestehender Fix),
Basis fuer die VORHER-Messung `b71c6522`. Messbinary:
`scummvm/fork/build-x11/scummvm` (aus demselben Build-Verzeichnis, gfx.cpp
jeweils aus dem genannten Commit). Keine Aenderung an `hd/`, kein Issue-Kommentar.

## Ergebnis kurz

Mit offenem Inventar liegen **675.868 Magenta-Pixel** im Bild
(= **13,75 %** des 2560x1920-Bildes). Diese Pixel liegen **ausschliesslich** im
**durchsichtigen Rand des HD-Inventarbretts** (697.280 Pixel = 14,43 % der
Brettflaeche); dort decken sie **96,93 %** des Randes ab. Auf der deckenden
Brettflaeche und unter dem Brett: **0** Magenta-Pixel.

Das 8-Bit-Bild kommt also **nicht** daher, dass die Inventar-Hintergrundgrafik
keine HD-Textur hat. Das HD-Brett existiert
(`hd/objects/0003_inventory-bg-object_0000.png`, 2560x1888, 85,57 % deckend).
Die Ursache ist die **zu grosse 8-Bit-Vordergrund-/Inventarmaske**: Step 2
wertet bei offenem Inventar **98,3 %** der sichtbaren Flaeche als Vordergrund
und schreibt dort die 8-Bit-Ebene. Step 2.6c zeichnet das HD-Brett nur fuer
`Alpha >= 128`; der 14,43 % grosse durchsichtige Rand bleibt deshalb auf dem
Step-2-Wert stehen.

## Messung (HD_DUMP_DIV=1, HD_TINT_8BIT=1)

Raum 9, Save `comi.s16` (Slot 16, laedt Raum 26; per FIFO `room 9` nach Raum 9),
Inventar per FIFO `key i` geoeffnet. Frame `h00002` offen, `h00000` geschlossen.

| Frame | Magenta gesamt | % des Bildes | davon Brettrand | % des Randes | deckende Brettflaeche | unter dem Brett |
|---|---:|---:|---:|---:|---:|---:|
| `h00000` geschlossen | 12.087 | 0,25 % | 3 | 0,00 % | 12.084 | 0 |
| `h00002` offen | **675.868** | **13,75 %** | **675.868** | **96,93 %** | **0** | **0** |

Flaeche (HD-Brett-Asset, Position 0,0):
`2560x1888 = 4.833.280 px`; deckend `Alpha >= 128`: **4.136.000 px (85,57 %)**;
durchsichtig `Alpha < 128`: **697.280 px (14,43 %)**. Der Magenta-Bereich ist
genau dieser durchsichtige Rand (Rahmen an den Kanten, linke/rechte Spalte,
untere Zeilen).

Stufenbeleg (gleicher Tint-Lauf, volle Aufloesung, Brettbereich 2560x1888):

| Stufe | Magenta im Brett | davon im Rand |
|---|---:|---:|
| 1_hintergrund | 0 | 0 |
| 2_vordergrund | 4.833.280 | 697.280 (100,0 %) |
| 3_objekte | 695.370 | 695.370 (99,7 %) |
| 4_kostueme (Endbild) | 675.868 | 675.868 (96,9 %) |

Der 8-Bit-Anteil entsteht in **Step 2**. Die spaeteren Stufen decken nur die
deckende Brettflaeche ab; der Rand bleibt 8-Bit.

## Ursache im Renderer

- **Step 2** (`gfx.cpp:2689-2706`): `isForeground` wird als Differenz zum
  sauberen Raumbild bestimmt. Bei offenem Inventar aendert das Inventarskript
  fast das ganze Bild, deshalb steht in `cam.txt` `fg=98.3` (98,3 % Vordergrund).
- **Step 2** (`gfx.cpp:2773-2774`, `2808-2822`): fuer jedes Vordergrundpixel wird
  die 8-Bit-Farbe (bzw. mit `HD_TINT_8BIT` Magenta `0xFFFF00FF`) in
  `_hdComposite` geschrieben, auch im gesamten Brettbereich.
- **Inventar-Erkennung** (`gfx.cpp:3398-3399`, `3428-3433`): Objekt 114
  (Inventarbrett) gilt als offen, sobald mehr als ein Viertel seiner
  640x472-Flaeche sichtbar ist. Die Maske deckt damit das **ganze Rechteck**,
  nicht nur die deckende HD-Brettflaeche.
- **Step 2.6c** (`gfx.cpp:5043`, `5057-5061`): das HD-Brett wird nur fuer
  `((pix >> 24) & 0xFF) >= 128` gezeichnet. Die 14,43 % durchsichtigen
  Randpixel werden nicht ueberschrieben; dort bleibt der Step-2-Wert (8-Bit).
- **HD-Textur vorhanden**: `hd/objects/0003_inventory-bg-object_0000.png`
  (2560x1888, 85,57 % deckend). Die These "keine HD-Textur" ist damit widerlegt.

**Antwort auf die Frage:** Der Bereich kommt aus der 8-Bit-Ebene, weil die
Inventar-/Vordergrundmaske zu gross ist (ganzes 640x472-Rechteck, fg=98,3 %),
nicht weil eine HD-Textur fehlt. Der durchsichtige Rand des HD-Bretts ist
genau die Stelle, an der die 8-Bit-Ebene stehen bleibt.

## Kontrolle ohne Tint (gleiche Szene)

Damit ist auch der reale Anzeigezustand geprueft (ohne die Tint-Signalfarbe).
Mittlere maximale Farbdifferenz im Brettrand:

| Stand | Rand vs HD-Hintergrund | Rand vs 8-Bit (x4) | Deutung |
|---|---:|---:|---|
| VORHER `b71c6522` | 8,57 | **0,53** | Rand ist hochskaliertes 8-Bit |
| NACHHER `20f2fd23` | **0,65** | 8,45 | Rand ist HD-Raumhintergrund |

Mit `HD_TINT_8BIT=1` sind VORHER und NACHHER pixelgleich (675.868 Magenta-px):
die Tintfarbe ist nicht der 8-Bit-Palettenwert, deshalb greift der
Palettenvergleich des Fixes (`gfx.cpp:5077`, `dstRow[mx] == acht`) nicht. Der
Tint-Dump zeigt also die **Quelle** der Pixel (Step 2), waehrend der normale
Build den Rand bereits durch HD-Hintergrund ersetzt.

## Bilder

- `BILD_61_raum9_markierung.png`: geschlossen vs. offen (Tint), Brettrand rot
  umrandet, Brett-Rechteck cyan, Zahlen im Bild.
- `BILD_61_raum9_vorher_nachher.png`: Ausschnitt linke obere Ecke, VORHER
  (8-Bit-Rand, unscharf) vs. NACHHER (HD-Hintergrund), ohne Tint.
- `raum9_run/dumps/h00000.png`, `h00002.png`, `r00002.png`: die ausgewerteten
  Frames (verlustfrei aus den PPM-Dumps).

## Nachrechnen / Neuaufnehmen

```bash
cd /opt/data/worktrees/comi-b
# Messung mit Tint (aktueller Build; Tint-Zahlen sind vor/nach Fix gleich):
bash reports/konform/issue61/run_issue61_raum9.sh
# Zahlen + markiertes Bild aus den Dumps:
/opt/data/local/comi-hd-repo/venv/bin/python \
  reports/konform/issue61/analyse_issue61_raum9.py \
  reports/konform/issue61/raum9_run
```

`raum9_run/` enthaelt Dumps, `summary.txt`, `frames.txt`, `cam.txt`,
`hd_state.log`, `run.log`, `measurement.txt`, `steps.txt`, `control.txt` und
den verwendeten Save `saves/comi.s16`.

## Abweichungen / Grenzen

- `/opt/data/cache/scratch/saves44` war nicht vorhanden. Der verwendete Save
  `comi.s16` ist eine Kopie aus `reports/konform/issue47i/saves/` (derselbe
  Save wie im frueheren #61-Lauf) und liegt fuer die Reproduktion unter
  `raum9_run/saves/`. Er laedt Raum 26; Raum 9 wird per FIFO betreten, das
  Inventar per `key i` geoeffnet (kein Save mit bereits offenem Inventar).
- Nur Raum 9, ein Zustand, ein Frame-Paar. Andere Raeume/Inventarseiten und
  die Oeffnungsanimation wurden nicht gemessen.
- Diese Lane aendert keinen Code. Der Fix `20f2fd23` ist bereits auf dem
  Branch und wurde hier nur nachgemessen; `hd/` und Spielstaende bleiben
  unveraendert.
