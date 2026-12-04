# Befund Issue #22f: roter Farbstich und restliches Magenta in Raum 9

Stand: Lane `/opt/data/worktrees/comi-c`, Branch `fix/lane-c22` auf `origin/main` =
`1b11a7e7`. Build mit `build-lane.sh` rc=0, Binary `scummvm/fork/build-x11/scummvm`
unveraendert vom 2026-12-04 16:52:26 (keine C++-Aenderung in diesem Lauf).
Kein Fix, kein Eingriff in `hd/`.

## 1. Sichtpaare

Regulaerer Lauf `SICHT_BIN=<lane>/scummvm/fork/build-x11/scummvm sicht.sh 22 9 25`:
rc=124, h=194, r=194, Paar `h00180/r00180`, Korrelation 0.942, mittlere Differenz
15.42. Dieser Lauf startet Raum 9 ueber `--boot-param`, ohne das Raumskript
auszufuehren. Im Zustandslog stehen keine `costume HIT`-Zeilen, das Paar zeigt also
keine Figuren. Es liegt als `reports/sicht/22f/{hd.png,8bit.png,8bit_nativ.png,
diff.png}` und ist die magenta-freie Gegenprobe.

Fuer ein Paar mit Figuren wurde der ladbare Originalstand Slot 5 (Raum 9) geladen
und der Raum per FIFO mit `room 9` betreten:

```
HD_LOAD_SLOT=5 HD_CAPTURE_ROOM=9 HD_DUMP_SEQ=1 HD_DUMP_AT=0
HD_EXIT_AFTER_SHOTS=120 HD_DUMP_DIR=<seq>
# FIFO: load 5, dann room 9
```

Ergebnis: 120 Paare. `seq/frames.txt`: Paar 10 ist Frame 95, Armierung Frame 64,
Kamera 0/0. Im `hd_state.log` steht bei F=90
`F=90 room=9 hdRoom=9 ... userPut=0` und sechs `costume HIT`-Zeilen (Aktoren 12, 3,
11, 2 und zweimal 1). Verwendetes Paar: `h00010/r00010` (F=95). Es liegt als
`reports/sicht/22f/raum9_figuren_{hd,8bit,8bit_nativ,diff}.png` und als
`reports/konform/issue22f/raum9_h00010_{hd,8bit}.ppm`.

## 2. Flaechen je Kanal

Figurmaske: 8-Bit-Pixel, die sich vom figurenfreien Hintergrundpaar
(`reports/sicht/22f/8bit_nativ.png`) um mehr als 25 in einem Kanal unterscheiden.
Das sind 26.791 Pixel. Innerhalb der Figurmaske gilt als Haut, was in 8 Bit
`R>=170, G>=90, B>=40, R>G>B, R-B>=55` erfuellt (4.800 Pixel); Kleidung/Restfigur
ist der Rest (21.991 Pixel). Hintergrund ist alles ausserhalb der Figurmaske. Die
Masken wurden fuer HD mit NEAREST auf 1280x960 gebracht, die 8-Bit-Werte stammen aus
dem 640x480-Original.

| Bereich | HD R/G/B | 8-Bit R/G/B | Verhaeltnis HD/8-Bit R/G/B | Pixel HD / 8-Bit |
|---|---:|---:|---:|---:|
| Figur Haut | 241.09 / 189.75 / 151.30 | 228.22 / 144.81 / 88.65 | **1.056 / 1.310 / 1.707** | 19200 / 4800 |
| Figur Kleidung | 93.82 / 71.86 / 32.73 | 90.13 / 69.39 / 29.03 | **1.041 / 1.036 / 1.127** | 87964 / 21991 |
| Hintergrund ohne Figuren | 61.85 / 39.56 / 5.98 | 61.92 / 40.23 / 6.30 | **0.999 / 0.983 / 0.949** | 1121636 / 280409 |

Der Hintergrund liegt je Kanal praktisch bei 1. Die Figur weicht nur bei Haut
deutlich ab, und dort steigen G und B viel staerker als R (R 1.06, G 1.31, B 1.71).
Das ist heller und weniger gesaettigt, nicht roeter. Die Kleidung liegt nahe 1.
Nach Akteuren getrennt ist der Befund nicht einheitlich: Aktor 2 hat auf der Haut
R 1.149, G 1.022, B 0.936, Aktor 1 dagegen R 1.016, G 1.430, B 1.946. Ein
gleichfoermiger Rotstich ueber alle Figuren ist damit nicht belegt.

## 3. Magenta

Kriterium wie im Auftrag: `R>200, B>200, G<100`. Zusaetzlich die weite Fassung
`R>150, B>150, G<100`.

| Bild | streng | weit |
|---|---:|---:|
| Raum 9 ohne Figuren, HD (`h00180`) | 0 | 0 |
| Raum 9 ohne Figuren, 8-Bit (`r00180`) | 0 | 0 |
| Raum 9 mit Figuren, HD (`h00010`) | 0 | 0 |
| Raum 9 mit Figuren, 8-Bit (`r00010`) | 0 | 0 |

Alle 18 Raum-9-Paare des Figurenlaufs (Seq 0 bis 17, Frames 65 bis 116) haben in HD
und 8 Bit je 0 strenge und 0 weite Magenta-Pixel. Magenta tritt erst nach dem
Verlassen von Raum 9 auf: in Raum 83 tragen 26 der 38 Frames 238-239 strenge und
12.700-12.900 weite Pixel, 12 Frames (Seq 65 bis 80) fallen auf 99-165 strenge und
9.500-11.300 weite. In Raum 85 traegt nur der erste Frame (Seq 94) 238 strenge und
12.706 weite, die 24 folgenden je 0.
Ueber den ganzen Lauf sind es 7183 strenge und 441.597 weite Pixel, davon 6945
strenge in Raum 83 und 238 in Raum 85; die 8-Bit-Bilder dieser beiden Raeume haben
je 0 strenge Pixel. Das ist nicht Raum 9. In den vier Raum-9-Objekten des
ausgelieferten Packs und von `hd_candidate44` ist ebenfalls je 0 deckendes Magenta
(`0009_cannon-door-keyhole`, `0009_cannon-treasure-door`, `0009_hook-object`,
`0009_ramrod-object`). Im gemessenen Raum-9-Bild ist das vom Nutzer genannte
Magenta damit nicht reproduziert.

## 4. Asset gegen 8-Bit-Vorlage

Vier Raum-9-Objekte aus `hd_candidate44` wurden ohne Spiel gegen die 1x-Vorlage aus
`.variants/extract/COMI/IMAGES/objects` verglichen. Kernflaeche: sichtbare Pixel
(Alpha > 128), um einen Rand verkleinert, Kandidat auf 1x heruntergerechnet.
Verhaeltnis Kandidat/Ist-Vorlage je Kanal:

| Objekt | R | G | B |
|---|---:|---:|---:|
| `0009_ramrod-object_0000` | 0.967 | 0.949 | 0.908 |
| `0009_cannon-treasure-door_0000` | 0.985 | 0.975 | 1.229 |
| `0009_hook-object_0000` | 1.007 | 0.973 | 0.768 |
| `0009_cannon-door-keyhole_0000` | 0.932 | 0.902 | 0.322 |

Kein Objekt hat ein R-Verhaeltnis ueber 1.01; R und G liegen meist unter 1, B
schwankt. Eine rote Kanalverschiebung kommt aus diesen Objektassets nicht. Das
ausgelieferte `hd/objects` liefert dieselbe Groessenordnung (R 0.935 bis 1.006).
`hd_candidate44` enthaelt keine Kostueme, die farbige Figur kann mit diesem
Objektvergleich daher nicht abschliessend ihrem Asset zugeordnet werden.

## 5. Ergebnis

Ein globaler Farbfilter oder eine Kanalverschiebung ueber dem Bild ist nicht belegt:
Der Hintergrund liegt bei 0.999 / 0.983 / 0.949, die Figur weicht nur in G und B
nach oben ab (Haut 1.056 / 1.310 / 1.707), also heller statt roeter. Die
Raum-9-Objekte aus `hd_candidate44` tragen keine Rotverschiebung. Restliches
Magenta ist in Raum 9 nicht messbar; die gefundenen Magenta-Pixel gehoeren zu den
Raeumen 83 und 85. Kein Fix in diesem Lauf.

## Belege

- `reports/konform/issue22f/measure_22f.py`, `messung_22f.csv`, `messung_22f.json`
- `reports/konform/issue22f/magenta_frames_22f.csv`
- `reports/konform/issue22f/asset_vergleich_22f.csv`, `.json`
- `reports/konform/issue22f/raum9_h00010_{hd,8bit}.ppm`, `frames_room9.txt`,
  `run_room9_save.log`, `hd_state_room9.log`, `figurmaske_8bit.png`
- `reports/sicht/22f/` (regulaeres Paar ohne Figuren und Figurenpaar)
