# BEFUND DET3: Restliche Nicht-Determinismus-Quelle (Raum-14-Huhn, Seed 12345)

Branch `fix/determinismus3` von `origin/main` (`82b595e4`). Eine Änderung in
`scummvm/fork/engines/scumm/scumm.cpp`, kein neuer `getenv`-Schalter.

## Vorher (Archiv `_measure_archive/huhn41_det/messung/`, Serie det2)

| Lauf | md5 der CSV |
|---|---|
| `huhn41_det2_aus1_eigen.csv` | `ef8688333824a7807c60da1356d700c6` |
| `huhn41_det2_aus2_eigen.csv` | `ef8688333824a7807c60da1356d700c6` |
| `huhn41_det2_aus3_eigen.csv` | `650cc4ac65bcb43c9360ac63f4d1d16a` |

2 von 3 gleich, aus3 weicht ab (46 Shots, 36 messbar, 0 schwarze Bilder in allen Läufen).

## Ursache (belegt, nicht geraten)

Temporäre `_rnd`-Spur an allen Scumm-`_rnd`-Stellen (Diagnose-Build, danach
vollständig zurückgenommen) an zwei Läufen derselben Szene: Die Rohfolgen sind
bis Frame 91 identisch; der erste Unterschied ist der Durchlauf, in dem das
`room 14`-Kommando konsumiert wird (F91 statt F92). Script 111 zieht genau
einmal je Frame `getRandomNumberRange(1,10)`; wird das Kommando erst im
nächsten Durchlauf gelesen, geht ein zusätzlicher Script-111-Zug vor dem
Eintrittsskript (Script 2003/2011/112, `SETCOSTUME` der Hühner 18–30) in den
RNG-Strom ein und alle folgenden Kostümwerte (0067–0070) sind permutiert
(aus1: i19=0067, i24=0069, i30=0069; aus3: i19=0068, i24=0070, i30=0068).

Mechanismus: Das Messskript pollt `F=` in `hd_state.log` (Flush am Frameende,
`gfx.cpp:6391` ff.) und schreibt `room 14` in die JEV-FIFO. Die Engine las die
FIFO bisher nur im frühen `processInput`-Block von `scummLoop`
(`scumm.cpp` JEV-Block) und führte `startScene` sofort aus. Ob das Kommando
diesen Lesepunkt im Grenz-Durchlauf noch trifft oder erst im nächsten, hängt
an der Poll-Phase (Wandzeit) — trotz festem Seed und `HD_FIXED_DELTA`.
Kein Thread-/Present-Problem und kein uninitialisierter Speicher an dieser
Stelle: der semantische Log-Prefix bis `SETCOSTUME i=18` ist in aus1/aus3
identisch, nur die unsichtbare RNG-Position nicht.

## Änderung (genau eine, `scumm.cpp`)

- `scumm.cpp:3135` — Felder `jevPendingRoom` / `jevPendingRoomFrame`.
- `scumm.cpp:3561` — JEV-`room`-Handler vermerkt nur noch den Sprung und die
  Zielstufe (nächste gerade `_hdFrameCount`-Stufe: im Durchlauf N+1 oder N+2
  gelesen landet er auf derselben Stufe).
- `scumm.cpp:4167` — Ausführung vor `scummLoop_handleDrawing()` (nach
  `runAllScripts()`, vor Zeichenwarteschlange/Akteuren/Render) sobald die
  Stufe erreicht ist, mit zweitem FIFO-Lesen an dieser Stelle (Ankünfte seit
  dem frühen Lesen werden im selben Durchlauf sichtbar; Nicht-`room`-Zeilen
  bleiben für das frühe Lesen im Puffer). Vor `handleDrawing` bleibt die
  Clean-Vorlage des neuen Raums im selben Durchlauf baubar; eine Ausführung
  danach wurde verworfen (Crash im Render, `zeile8Ok=0`, siehe Hinweis unten).

## Nachher (5 frische Läufe, `run_melder41_det.sh`, gleiche Szene/Seed/EXTRA)

EXTRA wie Archivserie: `HD_CAPTURE_TIME=1 HD_CAPTURE_MS=15 HD_FIXED_DELTA=5`,
Seed 12345 im Skript. Alle Läufe: `ROOM CHANGE` F62 (Raum 9) / F92 (Raum 14).

| Lauf | md5 der CSV |
|---|---|
| `huhn41_det3ank_aus1_fest.csv` | `6b899290fec36e53ea2a20176507c5c1` |
| `huhn41_det3ank_aus2_fest.csv` | `6b899290fec36e53ea2a20176507c5c1` |
| `huhn41_det3ank_aus3_fest.csv` | `6b899290fec36e53ea2a20176507c5c1` |
| `huhn41_det3ank_aus4_fest.csv` | `6b899290fec36e53ea2a20176507c5c1` |
| `huhn41_det3ank_aus5_fest.csv` | `6b899290fec36e53ea2a20176507c5c1` |

Die drei geforderten Läufe (aus1–3) sind bytegleich, zwei zusätzliche Läufe
(aus4/5) ebenfalls. Der neue md5 weicht vom Archivwert `ef868833…` ab, weil
der Eintritt jetzt verankert in F92 statt F91 erfolgt (Huhn-Phase um einen
Durchlauf versetzt) — Szene und Seed sind unverändert.

## Zahlen / Regress

- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = **21** vor und nach;
  kein neuer `getenv`-Schalter (Änderung nur in `scumm.cpp`).
- `python3 /opt/data/projects/comi-hd/harness/regress.py /opt/data/projects/comi-hd/harness/baseline.json`
  aus der Lane: **Exit 0** („Faelle: 33 Baseline, 38 jetzt, 5 neu — keine Regression").
- 22 offene Issues / 982 `hd/objects` / 790 fehlende State-Dateien unverändert
  (`hd/`, `config/object_map.json` unberührt; Commit enthält nur `scumm.cpp`
  und diesen Befund).

## #47

#47 ist auf dieser Basis beurteilbar: Dieselbe Raum-14-Huhn-Szene liefert mit
festem Seed jetzt in 5/5 Läufen bytegleiche Auswertungen, sodass A/B-Vergleiche
(z. B. `HD_LAYER_MODEL` an/aus) nicht mehr an der RNG-Position des
Raum-Eintritts scheitern.

## Hinweis (nicht angefasst, Ein-Änderung-Regel)

Bei der Diagnose fiel ein latenter Null-Deref auf: `gfx.cpp:5065` liest
`actorRow8[sx8]` auch dann, wenn `zeile8Ok=0` (`actorRow8=null`, z. B. im
ersten Frame nach einem Raumsprung vor dem Bau der Clean-Vorlage). Er wurde
hier nicht behoben; die Ausführungsstelle oben (vor `handleDrawing`) vermeidet
das Auslösen in dieser Szene. Temporäre Diagnose-Spuren (RNG- und
Render-Marker) sind vollständig zurückgenommen — `git diff` zeigt nur die
oben benannte Änderung.
