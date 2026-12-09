# Befund #41w – Raum 14 mit Hennen im Bild (Kamera rechts)

Lane `comi-b`, Branch `fix/lane-b41w`. Stand 2026-12-09.
Nur Messung/Beleg, kein Laufzeitfix, Produktionspack `hd/` unveraendert.

## 1. Aufnahme

Ziel war eine sichtbare Aufnahme von Raum 14 mit Baum und Hennen im Bild,
mindestens 300 Frames, HD-Dumps.

- Start: `--boot-param=14`, `HD_CAPTURE_ROOM=14`, `HD_DUMP_SEQ=1`,
  `HD_EXIT_AFTER=400`, `HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 HD_SPY=1`.
- Erster Versuch mit Klicks an den rechten Bildrand (Skript
  `reports/konform/issue41w/run_41w.sh`, Logs unter `.../run/`): 108
  `LEFT_CLICK`-Kommandos kamen an (`run/run.log`), aber Guybrush blieb auf
  `x=246,y=367`, und `hdgeom` meldete in **allen** Frames `xstart=0`.
  Die Kamera bewegte sich also nicht; die Hennen (Raum-x 656/736/1065) lagen
  ausserhalb des Fensters 0..640.
- Zweiter Versuch mit dem vorhandenen Kameraantrieb des Lanes
  (`HD_SCROLL_TEST=1 HD_SCROLL_HOLD=40 HD_SCROLL_STEP=200`, Skript
  `.../run_41w_force.sh`): Der Lauf wurde mit **400 Frames** (F=0..399) und
  **134 HD-Aufnahmen** `h00000..h00133` beendet (rc=0). Kameras je
  `frames.txt`/`cam.txt`: `xstart=0` (F 1..118, 40 Aufnahmen),
  `200` (F 121..238, 40), `400` (F 241..358, 40), `600` (F 361..400, 14).
  Bei `xstart=600` liegt das Fenster 600..1240; die Hennen bei Raum-x 736 und
  1065 sind darin sichtbar.

Werkzeuge: `reports/konform/issue41w/analysiere_41w.py`; Rohdaten
`hd_state.log`, `run.log`, `frames_41w.csv`, `farben_shots_41w.csv`.
Die HD-Bildserie liegt global unter
`/opt/data/projects/comi-hd/work/dumps/hd_seq/` (134 `h*.ppm` + `r*.ppm`,
`cam.txt`, `frames.txt`); die vorherige Serie wurde nach
`hd_seq_archiv_b41w_110359` verschoben, nicht geloescht.

## 2. Welche Huhn-Akteure werden gezeichnet

Huhn-Kostueme nach `issue47u`: 0067, 0068, 0069, 0070. In diesem Raumlauf
tragen drei Akteure diese Kostueme:

| Akteur | Kostuem | gezeichnet in |
|---|---|---|
| 18 | 0070 | 53 HD-Aufnahmen (Kameras 400/600) |
| 19 | 0068 | 93 HD-Aufnahmen (Kameras 200/400/600) |
| 20 | 0068 | 41 HD-Aufnahmen (Kameras 0/200) |

Zusammen **187 gezeichnete Huhn-Flaechen in 134 HD-Aufnahmen**. In **allen
400 Frames** wird mindestens eine Henne gezeichnet (`frames_41w.csv`).
Kostuem 0073/0074 gehoeren zu den Akteuren 17/43 (Standbild bzw. grosses
Raumobjekt), 0072 ist ein kleiner bewegter Kritter (4x4..44x40 Pixel) und
keine Henne; alle drei sind hier nicht als Huhn gezaehlt.

## 3. Kriterium (a): fehlt ein zuvor gezeichneter Akteur?

Verglichen wurden nur direkt aufeinanderfolgende Frames **gleicher Kamera**
(4 Kameraspruenge ausgeschlossen): **395 Frame-Paare**. Ein Akteur gilt als
fehlend, wenn er im Frame N gezeichnet wurde und in N+1 weder gezeichnet noch
mit einer `DRAWHC`-Meldung (`offscreen`/`invisible`/`no_costume`) gefuehrt wird.

Ergebnis: **0 fehlende Huhn-Akteure in 395 gleiche-Kamera-Paaren.**

Die einzige Auffaelligkeit ist kein Ausfall: Akteur 20 laeuft ab F~235 aus dem
Fenster nach links; an seinem letzten Zeichenframe (Aufnahme 77, Frame 232,
Zelle 18) ist sein Blit nur noch `4x185` Pixel breit (sichtbar 184 Pixel,
`bg_diff_frac=0.000`). Das ist der linke Bildrand, nicht ein verschwundener
Akteur. Danach meldet `DRAWHC` ihn als `offscreen`.

## 4. Kriterium (b): bricht die Farbe der gezeichneten Flaeche zusammen?

Je gezeichneter Huhn-Flaeche wurde die tatsaechliche Blitlage (Anker, bei
gespiegelten Figuren links vom Anker) im HD-Komposit geprueft:

- **Einfarbig / falsche Palette: 0 von 147 messbaren Flaechen.** Keine Flaeche
  mit `px >= 100` hat <= 2 Farben oder eine dominante Farbe >= 99 %. Von den
  187 gezeichneten Flaechen liegen 40 (Akteur 18, Kamera 400, Blitlage
  `hdx` 2768..2852) ausserhalb des Komposits (`px=0`) und sind fuer dieses Kriterium
  nicht messbar (Nachzaehlung des Orchestrators an `farben_shots_41w.csv`).
  Die kleinsten Flaechen haben 810
  (Akteur 19, 1.287 Pixel) bzw. 11.029 (Akteur 18, 19.126 Pixel) verschiedene Farben.
- **Flaeche ohne Vordergrund gegen den Hintergrund: 0 von 146 echten
  Huhnflaechen** (von den 147 messbaren die 4x185-Randflaeche aus 3.
  ausgenommen; die 40 Flaechen ausserhalb des Fensters sind nicht gemessen).
  Anteil Pixel mit
  Kanalabstand > 24 zum Hintergrund `bg_0014.png`, gleiches Fenster:
  Akteur 18 min. **18,7 %** (Median 18,7 %), Akteur 19 min. **23,1 %**
  (Median 58,7 %), Akteur 20 min. **41,0 %** (Median 61,4 %, ohne die
  Randflaeche aus 3.). Die Henne ist in jeder geprueften Aufnahme
  tatsaechlich als Vordergrund im HD-Komposit vorhanden.
- Groesster Farbmittel-Sprung zwischen zwei Aufnahmen gleicher Kamera:
  `dmean=70` bei Akteur 19, Aufnahme 117 -> 118 (Frame 352 -> 355). Die Zelle
  wechselt dabei von 22 auf 25 (anderes Animationsbild), Mittel 170/145/117 ->
  102/75/69, Vordergrundanteil bleibt 64,3 -> 24,1 %. Das ist ein Zellwechsel,
  kein Zusammenbruch der Flaeche.

Die HD-Farbwerte stammen aus dem Komposit (`h*.ppm`, RGB). Eine Alpha-0-Messung
ist im PPM nicht direkt enthalten; indirekt deckt der Hintergrundvergleich
Alpha 0 auf (dann waere die Flaeche identisch mit `bg_0014.png`). Das trat
ausser der genannten Randflaeche nicht auf.

## 5. Urteil mit Zahlen

**Das in #41 beschriebene temporaere Verschwinden ist in diesem Lauf nicht
reproduziert.** In 400 Frames / 134 HD-Aufnahmen, mit den Hennen bei
`xstart=600` sichtbar, gibt es:

- 0 fehlende Huhn-Akteure in 395 gleiche-Kamera-Paaren,
- 0 einfarbige Huhnflaechen von 147 messbaren (40 der 187 lagen ausserhalb
  des Fensters),
- 0 Huhnflaechen ohne Vordergrund von 146 (147 messbare ohne die
  4x185-Randflaeche),
- sichtbare Henne in jeder geprueften HD-Aufnahme (Vordergrund min. 18,7 %).

## 6. Grenzen

- Der Kamerafahrt-Klickweg des Auftrags bewegte Guybrush in diesem
  `--boot-param=14`-Zustand nicht (Guybrush blieb `x=246,y=367`, `xstart=0`).
  Die sichtbare Aufnahme entstand deshalb mit dem vorhandenen Kameraantrieb
  `HD_SCROLL_TEST/HOLD/STEP`, also mit gesetzter, nicht erlaufener Kamera.
- Der Lauf startet per `--boot-param=14` (Eingangsskript), nicht aus dem
  Melder-Spielstand. Andere Huhn-Akteure/Zustaende (z. B. die volle
  Fuenfer-/Achtergruppe aus `issue47u`) werden hier nicht durchlaufen.
- HD-Aufnahmen sind auf 200 je Lauf begrenzt (`gfx.cpp`); bei jedem dritten
  Komposit entstanden hier 134 Bilder. Die Farbpruefung gilt fuer diese 134
  Aufnahmen, die Zeichen-/Fehlpruefung fuer alle 400 Frames.
- Bei `xstart=600` ist Akteur 20 bereits links aus dem Fenster gelaufen; dort
  sind nur zwei Hennen sichtbar. Ein Ausfall genau dieses Akteurs im
  sichtbaren Fenster ist in diesem Lauf daher nicht messbar.
- Produktionspack `hd/` blieb unveraendert (`git diff` auf `hd/` leer); es
  wurde kein Fix angewandt.
