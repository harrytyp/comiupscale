# Befund Ein-Bild-Laufbahn (frame_runner)

Lane `/opt/data/worktrees/comi-d`, Branch `feat/framerunner`. Ziel war die Geschwindigkeit
der Messung, kein Fix an einem Issue. Geaendert wurden nur Werkzeuge unter `tools/`; weder
`hd/` noch der Renderpfad wurden angefasst.

## 1. Wo die Zeit hingeht

Gemessen mit `DISPLAY=:97` und dem fertigen Binary aus Lane `comi-c`
(`/opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm`), Fall Raum 26, Slot 16,
Aufnahme bei 600 ms Spielzeit ab Raumeintritt (Bild 30). Jede Zahl stammt aus einem
zeitgestempelten Log; die Zeitstempel schreibt der Lauf selbst (Python-Wrapper, Zeile
`+<sekunden>s`). Xvfb: `Xvfb :97 -screen 0 2560x1920x24 -ac`.

Vier Abschnitte, erstes HD-Bild = global vorgeladenes `bg_0000`:

| Lauf | Start bis Fenster | Fenster bis HD-Bild | HD-Bild bis Dump | Dump bis Ende | gesamt |
|---|---:|---:|---:|---:|---:|
| normaler Einzelbild-Lauf, 60 Bilder | 0,160 s | 1,617 s | 6,690 s | 1,410 s | 9,877 s |
| Ein-Bild-Laufbahn | 0,059 s | 1,643 s | 6,399 s | 0,121 s | 8,222 s |
| alter Weg, Dump jedes Bild, 80 Bilder | 0,286 s | 1,691 s | 3,812 s | 12,617 s | 18,406 s |

Zusaetzlich der Zielraum-Hintergrund statt des globalen Vorbilds. Danach steckt die Zeit vor
allem im Laden des Spielstands und des Zielraums:

| Lauf | Start bis Fenster | Fenster bis Raum-26-HD | Raum-26-HD bis Dump | Dump bis Ende |
|---|---:|---:|---:|---:|
| normaler Einzelbild-Lauf | 0,160 s | 5,125 s | 3,182 s | 1,410 s |
| Ein-Bild-Laufbahn | 0,059 s | 4,976 s | 3,066 s | 0,121 s |
| alter Weg, Dump jedes Bild | 0,286 s | 5,002 s | 0,501 s | 12,617 s |

Der alte Weg schreibt ab Raumeintritt jedes Bild. Nach dem ersten Dump kostet das 12,6 s fuer
80 Bilder, also rund 158 ms je Bild. Bei den bisher ueblichen 200 Bildern sind das etwa 32 s
reine Bildzeit plus Laden und Harness-Wartezeiten (`sleep 6` + `sleep 6` und Polling im
Sekundentakt in den Issue-Skripten). Daraus werden die berichteten Minuten. Die Laufbahn
verbringt dieselbe Zeit bis zum Zielbild, beendet sich aber 0,14 s nach dem Dump.

Rohlogs: `reports/konform/framerunner/baseline2/baseline.log` (normaler Einzelbild-Lauf),
`reports/konform/framerunner/baseline/baseline.log` (alter Weg, jedes Bild),
`reports/konform/framerunner/lauf26_f30_c.ppm.log` (Laufbahn).

## 2. Ein-Bild-Laufbahn

Aufruf:

```
tools/frame_runner.sh <raum> <slot> <frame> <ausgabe>
```

Beispiel:

```
DISPLAY=:97 \
SCUMMVM_BIN=/opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm \
FRAME_RUNNER_SAVES=/opt/data/worktrees/comi-d/reports/konform/issue47i/saves \
tools/frame_runner.sh 26 16 30 reports/konform/framerunner/lauf26_f30_c.ppm
```

Ergebnis: `<ausgabe>` (HD-Komposit), `<ausgabe>_8bit.ppm` (8-Bit-Vorlage) und
`<ausgabe>.log` mit Zeitstempeln und Abschnitten.

Wirkung der Schalter in `tools/frame_runner.py`:

- `HD_FIXED_DELTA=20`: fester Zeitschritt, damit Bildnummer und Spielzustand reproduzierbar sind.
- `HD_LOAD_SLOT=<slot>` und `HD_CAPTURE_ROOM=<raum>`: Spielstand laden, Aufnahme erst im Zielraum scharf.
- `HD_CAPTURE_TIME=1`, `HD_CAPTURE_MS=frame*20`, `HD_CAPTURE_SKIP_MS=frame*20-1`: genau ein
  Kompositionsbild beim ersten Bild ab dem Zielzeitpunkt. Der Anker ist der Raumeintritt
  (`_hdCaptureArmTime`, `room.cpp:382`), nicht der Prozessstart.
- `HD_EXIT_AFTER_SHOTS=1`: Ende direkt nach dem ersten Paar (`scumm.cpp:3358`).
- `SDL_AUDIODRIVER=dummy`: kein Ton. `HD_DUMP_CURSOR` wird entfernt, also kein Cursor im Bild.

Gemessen: 8,222 s fuer den validierten Lauf, jeweils mit genau einer Datei `h*.ppm` und
einer Datei `r*.ppm`. Ein Wiederholungslauf unter anderer Last brauchte 10,922 s. Der
Zielwert unter 30 s ist damit in beiden Faellen deutlich erreicht.

## 3. Gleiches Bild wie beim bisherigen Weg

Vergleich derselben Stelle, Raum 26, Slot 16, 600 ms Spielzeit ab Raumeintritt (Bild 45
absolut, Bild 30 relativ; `baseline2/dumps/frames.txt`: `frame=45 arm=14 t=600`).

Normaler Weg: derselbe Lauf wie die Laufbahn, aber ohne fruehen Abbruch, das Spiel laeuft bis
Bild 60 und schreibt genau ein Paar bei `t=600`. Die Laufbahn bricht nach diesem Paar ab.
Damit ist der einzige Unterschied der Abbruchzeitpunkt, nicht die Aufnahme. Der normale Lauf
protokolliert in `baseline2/dumps/frames.txt` `frame=45 arm=14 t=600`; die Laufbahn setzt
denselben Zeitpunkt ueber `HD_CAPTURE_MS=600`.

Pixelvergleich mit plain Python (jedes Pixel, alle drei Kanaele):

| Bild | verschiedene Pixel | Gesamtpixel | Abweichung |
|---|---:|---:|---:|
| HD-Komposit | 0 | 1.228.800 | 0,0000 % |
| 8-Bit-Vorlage | 0 | 307.200 | 0,0000 % |

Wiederholungen koennen in einem Rechteck x=634..789, y=274..455 um 1,3020 % abweichen
(15.995 von 1.228.800 Pixeln). Dieses Rechteck ist eine Figur, deren Animation an der
Wanduhr haengt: ein Lauf unter anderer Last traf eine andere Animationsphase. Dieselbe
Abweichung zeigt der alte Weg mit Dump jedes Bildes. Sie ist also eine Eigenschaft des
Laufs unter Last, nicht der Laufbahn. Der validierte Einzelbild-Lauf ist punktgleich.

## 4. Ist `renderHDComposite` ohne Spielstart lauffaehig?

Nein, nicht ohne Umbau.

- Funktion: `scummvm/fork/engines/scumm/gfx.cpp:2050`, Ende bei `gfx.cpp:5945`, also 3896 Zeilen.
- Aufruf im Zeichenweg: `gfx.cpp:614` in `drawScene`.
- Sie liest direkt Engine-Zustand: `_game`/`hdPackState` (`gfx.cpp:2043`), `g_system`
  (`gfx.cpp:2062`), `isSmushActive()` (`gfx.cpp:2100`), `VAR(VAR_TIMER_TOTAL)`
  (`gfx.cpp:2111`), `_hdCleanBackground` und `_virtscr` (`gfx.cpp:2149`, `gfx.cpp:2151`),
  `_verbs` (`gfx.cpp:2160`), dazu `_hdAssetManager`, `_hdObjectManager`,
  `_hdCostumeManager`, `_hdBackgroundSurface`, `_hdComposite`, `_currentRoom`, `camera`,
  `_objs`, `_actors` und die Palette.
- Sie benutzt statische Helfer und Ausgabepfade (`hdPrintf`, `hdDumpReference`,
  `hdWriteCompositeShotScaled`), die wiederum Dateien unter `work/dumps` schreiben.
- Ein Testbinary muesste also entweder einen vollstaendigen `ScummEngine` mit geladenem
  Spiel, Raum, Assets, Akteuren und Objekten aufbauen (praktisch ein Spielstart) oder die
  Funktion in eine reine Funktion ueber explizite Flaechen und Zustandslisten zerlegen.
- Ein passendes Testgeruest existiert nicht; unter `scummvm/fork/test` gibt es nur
  `test/common/rendermode.h`.

Aufwandsschaetzung: Das Zerlegen der 3896-Zeilen-Funktion in eine reine Kompositfunktion plus
duennen Engine-Adapter samt Fixtures (Hintergrund, saubere Vorlage, Objekt- und Kostuemlisten,
Kamera, Palette) kostet etwa 2 bis 4 Arbeitstage und beruehrt den Renderpfad. Das ist in
diesem Auftrag ausdruecklich nicht gemacht. Fuer schnelle Messungen ist die Laufbahn der
guenstigere Weg: Sie startet das Spiel, ist aber nach 8,3 s fertig.
