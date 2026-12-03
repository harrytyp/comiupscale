# BEFUND 31 – Kleine Figur oben rechts in Raum 25 (Banjo) und doppelte Schiffe

**Ergebnis:** In Raum 25 zeichnet keine der drei vermuteten Engine-Ebenen die kleine Figur.
Die Engine lud den **falschen HD-Hintergrund**: `0025_banjo.png` enthielt den Hotel-Hof von
Raum 60, nicht die Banjo-Buehne. Die richtige Datei `bg_0025.png` lag im selben Paket.
Der Fix waehlt bei zwei Hintergrunddateien je Raum deterministisch `bg_<raum>.png`; damit
wird `bg_0025.png` geladen. Messfenster oben rechts: **713 rote Pixel vorher, 0 nachher**;
Abweichung zur richtigen HD-Vorlage **173,76 → 0,54** (Mittelwert je Kanal und Pixel).
Die Schiffsansicht ist auf dem aktuellen Stand nicht mehr doppelt: in Raum 41 steht je Bild
genau **ein** Blast-Eintrag und genau **eine** `DRAW objekt`-Zeile (400/400 Bilder).

## 1. Reproduktion und Messung

Aufruf (Worktree `/opt/data/worktrees/comi-b`, Binary `scummvm/fork/build-x11/scummvm`):

```
cd /opt/data/worktrees/comi-b/run
DISPLAY=:99 JEV_CMD_FIFO=/opt/data/tmp/jev_cmd_b.fifo \
  HD_CAPTURE_ROOM=25 HD_DUMP_SEQ=1 HD_EXIT_AFTER=400 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=25 comi
```

Dumps in `work/dumps/hd_seq/`, Kamera fuer alle Aufnahmen `xstart=344, y=0`,
Komposit `2560x1920` (`h*.ppm` ist 1280x960, also 2x Bildschirm), 8-Bit-Referenz
`r*.ppm` 296x480. Ausgangsstand gesichert unter
`reports/konform/issue31/before_room25/` (u. a. `h00000.ppm`, `r00000.ppm`,
`hd_state_room25.log`).

Gemessen im Dump `h00000.ppm` (Bildschirmkoordinaten, h-Pixel / 2):

```
rotes Kopftuch (Pixel r>110, r>1,35g, r>1,35b, g<140)
  Bounding-Box   Screen x=616..639, y=67..100   (24 x 34 Pixel, rechts am Bildrand)
  Flaeche        336 Pixel
Messfenster Screen x=560..640, y=40..160 (80 x 120 = 9.600 Pixel)
  rote Pixel     vorher 713 (BBox x=560..639, y=64..159), nachher 0
  Mittelabweichung zur richtigen HD-Vorlage `bg_0025`: vorher 173,76, nachher 0,54
```

Die gleiche Messung an der 8-Bit-Referenz `r00000.ppm` (Fenster x=344..640) ergab in allen
untersuchten Bildern **0 rote Pixel**; die Figur ist also nicht Teil der 8-Bit-Szene.

## 2. Welcher Pfad zeichnet die Figur? – alle drei Kandidaten geprueft

| Kandidat | Messung | Ergebnis |
|---|---|---|
| 8-Bit-Objekt ueber HD komponiert | `h00000` im Messfenster ist pixelgleich mit der geladenen HD-Hintergrunddatei (Mittel 1,79), `step2` hat dort 0 Vordergrundpixel | nein |
| HD-Objekt/Kostuem mit falscher Position/Groesse | `F=0/30/60`: `step2.5 objects: loaded=0 culled=1`; kein `DRAW raumobj`/`DRAW objekt` im Fenster; alle Kostuem-Eintraege liegen links (x<=302) oder ausserhalb (negative x) | nein |
| Ebene doppelt in der Blast-Queue | Raum 25 hat `blastCount=0`, kein `BLAST_DUMP`, `step2.5b blast-inventory` fehlt | nein |
| **HD-Hintergrunddatei** | siehe unten: geladene Datei ist Raum 60 | **ja** |

Damit ist die kleine Figur keine gezeichnete Spielfigur, sondern Bestandteil des falschen
Hintergrundbildes.

## 3. Ursache: zwei Hintergrunddateien je Raum, Auswahl hing an der Verzeichnisreihenfolge

`HDAssetManager::scanBackgrounds()` las beide Namensformen `<raum>_<name>.png` und
`bg_<raum>.png` in dieselbe Map und die zuletzt gelistete Datei gewann. Beide Dateien
existieren fuer Raum 25:

```
0025_banjo.png   5.120 x 1.920  (4x)
bg_0025.png      5.120 x 1.920  (4x)
```

Inhalt gegen die Spieldaten-Extraktion (`harness/extract_rooms.py`):

```
0025_banjo.png gegen Raum 25 (0025_bg.png)   Mittel 147,99   -> falscher Raum
bg_0025.png    gegen Raum 25 (0025_bg.png)   Mittel  20,91   -> richtiger Raum
0025_banjo.png gegen Raum 60 (0060_bg.png)   Mittel   4,60   -> das ist der Hotel-Hof
```

`scripts/fix_room25_background.sh` hatte am 26.09. versehentlich `backgrounds/0060_bg.png`
aus dem Roharchiv als "Raum 25" eingesetzt; die Extraktion zeigt, dass 0060 der Hotel-Hof
ist. `bg_0025.png` (die urspruengliche, richtige Fassung) wurde dabei nicht angefasst. Da die
Engine vor dem Fix die zuletzt gelistete Datei nahm, kam wieder `0025_banjo.png` (Raum 60)
ins Bild; oben rechts erschien deshalb das Gesicht aus dem Hotel-Hof.

Gegenprobe: Alle uebrigen 39 Raeume mit zwei Hintergrunddateien haben **bytegleiche**
Paare (SHA-256), nur Raum 25 unterscheidet sich. Die neue Auswahl aendert dort also nichts.

## 4. Fix

1. `scummvm/fork/engines/scumm/hd_asset_manager.cpp`, `scanBackgrounds()`:
   Die beiden Namensformen werden getrennt gesammelt. `bg_<raum>.png` ist die kanonische
   Raumbild-Fassung und gewinnt deterministisch. Weichen die Dateigroessen ab, wird eine
   Warnung geschrieben (`room 25 has two different backgrounds ... using bg_0025.png`).
2. `scripts/fix_room25_background.sh`: Die Quelle ist jetzt die Spieldaten-Extraktion
   (`harness/extract_rooms.py`, `backgrounds/0025_bg.png`) statt `0060_bg.png` aus dem
   Roharchiv; der falsche Hotel-Hof kann damit nicht erneut eingesetzt werden.

Keine Asset-Datei wurde geaendert, geloescht oder verschoben.

## 5. Zahlen vorher/nachher

Gleicher Aufruf, gleicher erster Dump (`h00000`, Kamera 344/0), nur Binary getauscht:

| Messwert | vorher | nachher |
|---|---|---|
| geladene Hintergrunddatei | `0025_banjo.png` (Raum 60) | `bg_0025.png` (Raum 25) |
| rote Pixel im Messfenster x=560..640, y=40..160 | **713** | **0** |
| davon im Kopftuch-Kasten x=616..639, y=67..100 | 456 von 816 | 0 von 816 |
| Mittelabweichung zur richtigen HD-Vorlage (Messfenster) | 173,76 | 0,54 |
| Zeichenoperationen im Messfenster (`DRAW kostuem/raumobj/objekt`) | 0 | 0 |
| `step2.5 objects` (F=0/30/60) | 0/0/0 loaded, 1/1/1 culled | 0/0/0 loaded, 1/1/1 culled |
| `step2.6 costumes loaded` (F=0/30/60) | 9/9/9 | 9/9/9 |
| `step2 invArea fg` (F=0/30/60) | 71,5 / 71,3 / 71,5 % | 71,5 / 71,2 / 71,5 % |

Die Figuren selbst werden also weder hinzugefuegt noch entfernt: die Zahl der
Zeichenoperationen ist unveraendert, nur die Hintergrundquelle ist richtig.

## 6. Schiffsansicht (zweite Beobachtung)

Auf dem aktuellen Stand (main 5876cb1f) nicht reproduzierbar. In Raum 41
(`--boot-param=41`, `HD_CAPTURE_ROOM=41`, 400 Bilder, `HD_TRACE_DRAW=1`):

```
BLAST_DUMP je Bild          hoechstens 1 Eintrag (max=1), 0 Bilder mit >1 Eintrag
DRAW objekt                 genau 1 Zeile je Bild (400 Zeilen in 400 Bildern)
step2.5b blast-inventory    loaded=1, skipped=0
Objekt-Position             HD (56,384) = 8-Bit (56,384), Groesse 80x64 -> 320x256 HD
```

Es gibt in der Blast-Queue also keinen doppelten Eintrag und keine zweite HD-Zeichnung.
Die Schiffskarten-Hintergruende 40/41/43 sind inhaltlich korrekt (Abweichung zur
Spieldaten-Extraktion 2,16/2,18/2,19). Die frueher gemessenen Restabweichungen der
Schiffskarten (0,012 bis 0,030 Prozent nach dem Blast-Fix vom 22.11.) und der Fix der
8-Bit-Vordergrundreferenz (`2d34d14c`, 27.09.) decken die damalige Beobachtung ab.

## 7. Dateien

```
Vergleichsbild    reports/konform/issue31/vergleich.png   (NEAREST 2x, VORHER/NACHHER)
Dumps vorher      reports/konform/issue31/before_room25/  (h/r00000, h/r00060, Log)
Dumps nachher     reports/konform/issue31/after_room25/   (h/r00000, h/r00030, Log)
Schiff-Log        reports/konform/issue31/before_room41/  (400 Bilder, Blast-Queue)
Aenderung         scummvm/fork/engines/scumm/hd_asset_manager.cpp
                  scripts/fix_room25_background.sh
```
