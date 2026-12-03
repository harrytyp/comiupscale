# BEFUND 31 – Kleine Figur oben rechts in Raum 25 (Banjo) und doppelte Schiffe

**Ergebnis (Nachtrag 2026-12-03):** In Raum 25 zeichnet keine Engine-Ebene die kleine Figur.
Die Engine lud den **falschen HD-Hintergrund**: `0025_banjo.png` ist der Hotel-Hof von Raum 60,
nicht die Banjo-Buehne. Die richtige Datei `bg_0025.png` lag im selben Paket. Der Fix waehlt bei
zwei Hintergrunddateien je Raum deterministisch `bg_<raum>.png`; damit wird `bg_0025.png` geladen.

Die bisherige Zahl **713 → 0 rote Pixel** ist nicht reproduzierbar. Sie entstand, weil im
Commit Bildschirm- und h-Dump-Koordinaten vermischt wurden: Der h-Dump ist 1280x960, also
**2x Bildschirm (640x480)**. Das im Commit genannte Fenster `x=560..640, y=40..160` ist ein
Bildschirmfenster und liegt im h-Dump bei `x=1120..1280, y=80..320`. Das *literale* h-Fenster
`x=560..640, y=40..160` ist eine andere Stelle und aendert sich praktisch nicht (siehe
Abschnitt 1). Die korrigierten, nachrechenbaren Zahlen stehen in Abschnitt 2.

Der **Schiffs-Teil von #31 ist in diesem Commit nicht behoben und bleibt offen** (Abschnitt 6).
Die dort frueher zitierten Logzahlen waren teilweise falsch; die tatsaechlichen Zaehlungen
stehen unten.

## 1. Reproduktion, Koordinaten und die nicht reproduzierbare Zahl

Aufruf (Worktree `/opt/data/worktrees/comi-b`, Binary `scummvm/fork/build-x11/scummvm`):

```
cd /opt/data/worktrees/comi-b/run
DISPLAY=:99 JEV_CMD_FIFO=/opt/data/tmp/jev_cmd_b.fifo \
  HD_CAPTURE_ROOM=25 HD_DUMP_SEQ=1 HD_EXIT_AFTER=400 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=25 comi
```

Dumps in `work/dumps/hd_seq/`, Kamera fuer alle Aufnahmen `xstart=344, y=0`
(`cam.txt`), Komposit `2560x1920`, `h*.ppm` ist **1280x960 = 2x Bildschirm**,
8-Bit-Referenz `r*.ppm` 296x480. Ausgangsstand gesichert unter
`reports/konform/issue31/before_room25/` (u. a. `h00000.ppm`, `r00000.ppm`,
`hd_state_room25.log`), Nachherstand unter `reports/konform/issue31/after_room25/`.

Messung im **literalen** h-Fenster `x=560..640, y=40..160` (9.600 h-Pixel), also genau dem
Fenster, das der Nachpruefer verwendet hat:

```
Regel R - max(G,B) > 40        vorher 183, nachher 181
Regel R>120, G<70, B<70        vorher  23, nachher  23
```

In diesem Fenster aendert der Fix also nichts. Die Zahl 713 ist mit beiden Regeln nicht
nachzurechnen und wird hiermit zurueckgezogen.

## 2. Symptom belegt: das Bildschirmfenster oben rechts

Das im Issue und im Commit gemeinte Fenster ist **Bildschirm** `x=560..640, y=40..160`;
im h-Dump ist das `x=1120..1280, y=80..320` (38.400 h-Pixel). Dort liegt die obere rechte
Ecke von Raum 25.

```
Regel R - max(G,B) > 40        vorher 4277, nachher    0
Regel R>120, G<70, B<70        vorher 1405, nachher    0
```

Der groesste rote Zusammenhanag in diesem Fenster (Regel `R - max(G,B) > 40`) ist der
Kopftuch-Bereich:

```
Bounding-Box     h x=1214..1279, y=125..210
                 (Bildschirm x=607,0..639,5, y=62,5..105,0; 66 x 86 h-Pixel)
Flaeche          3355 h-Pixel, davon 1026 mit R>120, G<70, B<70
```

Dass genau diese Flaeche vorher aus Raum 60 und nachher aus Raum 25 stammt, zeigt der
Vergleich mit den beiden HD-Dateien. Der h-Dump ist ein 2x2-Mittel der Komposit-Pixel; das
Komposit liest den Hintergrund ab `camX = xstart*4 = 1376`, `camY = 0`. Daraus folgt fuer
h-Pixel `(x,y)` der HD-Block bei `(1376 + 2x, 2y)`. Mittlere absolute Abweichung (MAD, alle
drei Kanaele) in der Kopftuch-Box:

| Bild | gegen `0025_banjo.png` (Raum 60) | gegen `bg_0025.png` (Raum 25) |
|---|---|---|
| vorher | **0,35** | 163,78 |
| nachher | 163,08 | **0,35** |

Im selben Bildschirmfenster (nicht nur in der Box):

| Bild | gegen `0025_banjo.png` | gegen `bg_0025.png` |
|---|---|---|
| vorher | **0,32** | 174,14 |
| nachher | 173,50 | **0,33** |

Der Vorher-Dump ist in diesem Fenster also im Rahmen der 2x2-Mittelung deckungsgleich mit dem
Raum-60-Hintergrund (MAD 0,32, kein Pixel ueber 10), der Nachher-Dump deckungsgleich mit dem
Raum-25-Hintergrund (MAD 0,33, kein Pixel ueber 10). Die Figur ist damit kein gezeichnetes
Sprite, sondern Bestandteil der falsch geladenen Hintergrunddatei. Ergaenzend enthalten die
Logs zu Raum 25 weder eine `DRAW objekt`/`DRAW raumobj`- noch eine `BLAST_DUMP`-Zeile.

## 3. Ursache: zwei Hintergrunddateien je Raum, Auswahl hing an der Verzeichnisreihenfolge

`HDAssetManager::scanBackgrounds()` las beide Namensformen `<raum>_<name>.png` und
`bg_<raum>.png` in dieselbe Map; die zuletzt gelistete Datei gewann. Beide Dateien
existieren fuer Raum 25:

```
0025_banjo.png   5.120 x 1.920  (4x)
bg_0025.png      5.120 x 1.920  (4x)
```

Inhalt gegen die Spieldaten-Extraktion
(`/opt/data/projects/comi-hd/work/extract-full/backgrounds`, erzeugt mit
`harness/extract_rooms.py`; HD jeweils per BOX auf 1280x480 heruntergerechnet):

```
0025_banjo.png gegen Raum 25 (0025_bg.png)   MAD 149,92   -> falscher Raum
bg_0025.png    gegen Raum 25 (0025_bg.png)   MAD  20,95   -> richtiger Raum
0025_banjo.png gegen Raum 60 (0060_bg.png)   MAD   4,55   -> das ist der Hotel-Hof
bg_0025.png    gegen Raum 60 (0060_bg.png)   MAD 156,73   -> nicht Raum 60
```

`scripts/fix_room25_background.sh` hatte am 26.09. versehentlich `backgrounds/0060_bg.png`
aus dem Roharchiv als "Raum 25" eingesetzt; die Extraktion zeigt, dass 0060 der Hotel-Hof
ist. `bg_0025.png` (die urspruengliche, richtige Fassung) wurde dabei nicht angefasst. Da die
Engine vor dem Fix die zuletzt gelistete Datei nahm, kam wieder `0025_banjo.png` (Raum 60)
ins Bild; oben rechts erschien deshalb das Gesicht aus dem Hotel-Hof.

## 4. Fix

1. `scummvm/fork/engines/scumm/hd_asset_manager.cpp`, `scanBackgrounds()`:
   Die beiden Namensformen werden getrennt gesammelt. `bg_<raum>.png` ist die kanonische
   Raumbild-Fassung und gewinnt deterministisch. Weichen die Dateigroessen ab, wird eine
   Warnung geschrieben (`room 25 has two different backgrounds ... using bg_0025.png`).
2. `scripts/fix_room25_background.sh`: Die Quelle ist jetzt die Spieldaten-Extraktion
   (`harness/extract_rooms.py`, `backgrounds/0025_bg.png`) statt `0060_bg.png` aus dem
   Roharchiv; der falsche Hotel-Hof kann damit nicht erneut eingesetzt werden.

Keine Asset-Datei wurde geaendert, geloescht oder verschoben.

## 5. Regressionsrisiko: alle Raeume mit beiden Dateimustern

Es gibt **40 Raeume**, in denen sowohl `bg_<raum>.png` als auch `<raum>_<name>.png` liegen.
Entscheidend ist nicht die Reihenfolge, sondern der Inhalt: In **39 Paaren sind beide Dateien
bytegleich (SHA-256)**. Nur Raum 25 unterscheidet sich. Selbst wenn sich die readdir-Reihenfolge
aendert, kann die neue Auswahl also nur in Raum 25 den Bildinhalt aendern.

Nach der hier geltenden readdir-Reihenfolge (`os.listdir`/`ls -U`) wechselt die *Dateiauswahl*
in 15 Raeumen. In 14 davon sind alt und neu bytegleich, das Bild bleibt identisch:

| Raum | vorher geladen (readdir) | nachher geladen | bytegleich | MAD nachher gegen 8-Bit-Vorlage |
|---|---|---|---|---|
| 0001 | `0001_logo.png` | `bg_0001.png` | ja | 1,51 |
| 0004 | `0004_chapter1.png` | `bg_0004.png` | ja | 4,70 |
| 0010 | `0010_cannon-v.png` | `bg_0010.png` | ja | 3,08 |
| 0011 | `0011_waterln.png` | `bg_0011.png` | ja | 2,79 |
| 0015 | `0015_town.png` | `bg_0015.png` | ja | 6,94 |
| 0017 | `0017_cu-elpol.png` | `bg_0017.png` | ja | 2,56 |
| 0019 | `0019_stage.png` | `bg_0019.png` | ja | 4,16 |
| 0020 | `0020_spotlght.png` | `bg_0020.png` | ja | 3,81 |
| 0022 | `0022_clring-a.png` | `bg_0022.png` | ja | 5,50 |
| 0024 | `0024_pistols.png` | `bg_0024.png` | ja | 3,72 |
| **0025** | **`0025_banjo.png` (Raum 60)** | **`bg_0025.png` (Raum 25)** | **nein** | **20,95** (alt: 149,92) |
| 0032 | `0032_quiksand.png` | `bg_0032.png` | ja | 6,06 |
| 0033 | `0033_danjrbch.png` | `bg_0033.png` | ja | 2,74 |
| 0034 | `0034_danjrbay.png` | `bg_0034.png` | ja | 2,42 |
| 0090 | `0090_crownest.png` | `bg_0090.png` | ja | 2,32 |

In den uebrigen 25 Raeumen bleibt die Auswahl nach dieser Reihenfolge bei `bg_<raum>.png`:
0002, 0005, 0006, 0009, 0012, 0013, 0014, 0016, 0018, 0021, 0023, 0026, 0027, 0028, 0029,
0030, 0031, 0035, 0036, 0037, 0038, 0072, 0087, 0089, 0091. Auch dort ist die jeweils andere
Datei bytegleich.

Damit ist das Nachher-Bild fuer alle 40 Raeume gegen die 8-Bit-Vorlage aus dem Spiel geprueft:
Die neuen Dateien weichen nur um die erwartete Upscale-Differenz ab (MAD 1,5 bis 7,1); Raum 25
verbessert sich von 149,92 auf 20,95 und ist inhaltlich Raum 25, nicht Raum 60.

## 6. Schiffsansicht (zweite Beobachtung) – ausdruecklich offen

Der Schiffs-Teil ist in Commit `888261f5` nicht angefasst und hier **nicht behoben**. Die
fruehere Behauptung, Raum 41 sei auf dem aktuellen Stand nicht mehr doppelt, wird
zurueckgezogen; dafuer fehlt ein visueller Nachweis.

Korrektur der Logzahlen: `reports/konform/issue31/before_room41/hd_state_room41.log` hat
**400 Frames** (`F=0..399`), nicht 100. Darin stehen **400 `DRAW objekt`-Zeilen, genau eine je
Frame**, und **14 `BLAST_DUMP`-Zeilen** (F=0,30,60,...,390), in jeder dieser 14 Stichproben
genau ein Eintrag. Die fruehere Formulierung "400/400 Bilder ein Blast-Eintrag" war falsch:
Die Blast-Queue wird nur alle 30 Frames protokolliert. Ausserdem liegen unter
`before_room41_frames/` nur zwei aufgenommene Frames (`h00000`, `h00010`), nicht 400.

Was der Log damit zeigt: In den 14 protokollierten Frames gibt es keinen doppelten
Blast-Eintrag, und in allen 400 Frames genau eine `DRAW objekt`-Zeile fuer das Schiffsobjekt.
Das ist ein Indiz, aber kein Beweis, dass die Schiffe im Bild nicht doppelt erscheinen; die
visuelle Dopplung aus dem Issue ist mit diesem Material nicht widerlegt. Der Punkt bleibt
offen und braucht einen eigenen Vorher/Nachher-Beleg mit Bildvergleich.

## 7. Reproduktion der Zahlen und Dateien

Die Zahlen oben erzeugt `reports/konform/issue31/measure_issue31.py` aus den vorhandenen
Dumps und Assets (venv mit Pillow/numpy):

```
cd /opt/data/worktrees/comi-b
/opt/data/local/comi-hd-repo/venv/bin/python \
  reports/konform/issue31/measure_issue31.py \
  --bild reports/konform/issue31/vergleich.png
```

Das Skript gibt die Fenster A/B/C, die Rotzaehlungen, die MAD-Werte und die vollstaendige
40-Raeume-Tabelle aus und schreibt das beschriftete NEAREST-Vergleichsbild neu.

```
Vergleichsbild    reports/konform/issue31/vergleich.png   (NEAREST 3x, VORHER/NACHHER,
                                                            Kopftuch-Box rot umrandet)
Messskript        reports/konform/issue31/measure_issue31.py
Dumps vorher      reports/konform/issue31/before_room25/  (h/r00000, h/r00060, Log)
Dumps nachher     reports/konform/issue31/after_room25/   (h/r00000, h/r00030, Log)
Schiff-Log        reports/konform/issue31/before_room41/  (400 Frames, 14 Blast-Stichproben)
Aenderung         scummvm/fork/engines/scumm/hd_asset_manager.cpp
                  scripts/fix_room25_background.sh
```
