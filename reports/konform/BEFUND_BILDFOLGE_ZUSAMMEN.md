# BEFUND BILDFOLGE ZUSAMMEN – ein Bildfolge-Werkzeug statt zweier

Stand 18.12.2026, Lane `bildfolge-ein-tool` von `origin/main` (`08867b8d`), Rolle coder.
Die Flimmer- und Versatzrechnung steht nur noch in `harness/bildfolge.py` (Luma-Definition,
dokumentiert). `harness/seq_metrics.py` ist ein duenner Wrapper und schreibt die gewohnten
Pfade `<run-ordner>/seq_metrics.csv` und `<run-ordner>/seq_metrics.json`; die Rechnung
kommt aus `bildfolge.werte_aus`. Score-Zahlen unveraendert: 12 offene Issues / 982
HD-Objekte / 0 fehlende State-Dateien. Kein Build, kein `cargo`, keine Emulation, kein
Renderlauf; nur Python auf kleinen synthetischen PPM-Fixturen.

## Aenderungen

- `harness/bildfolge.py`:
  - neue Option `--json <pfad>`; Ausgabe enthaelt `frames` mit `index`, `frame`,
    `flimmer_px`, `flimmer_share`, `versatz_dx`, `versatz_dy`,
    `versatz_uneinheitlich`, `strip_dx`, `strip_dx_std`, `h`, `r`, `md5_h`, `md5_r`
    sowie `summary` (`source`, `frames`, `strips`, `flimmer_px_sum`,
    `flimmer_px_max`, `strip_dx_vector_median`, `strip_dx_vector_std`,
    `strip_dx_vector_spread`).
  - `strip_dx` und `strip_dx_std` werden ausschliesslich aus der vorhandenen
    Streifenergebnismenge abgeleitet (keine zweite Rechnung, keine neue Abhaengigkeit);
    die CSV bekam die Spalten `strip_dx` und `strip_dx_std` dazu.
- `harness/seq_metrics.py`: auf Wrapper verkuerzt (nur `main`, importiert
  `MAX_VERSATZ`/`werte_aus` aus `bildfolge`); Aufrufschema `<run-ordner>` bleibt,
  Unterordner `seq` wird weiter akzeptiert. Alte eigene Definitionen `lum`,
  `hd_to_ref`, `best_strip_dx`, `find_dir` sind entfallen. `grep -c 'def '` = 1
  (`main`), 0 eigene Flimmer-/Streifensuche.

## Fixturen (Scratch `/opt/data/cache/scratch/bildfolge/`)

Beide Fixturen: 2 Frames, `r*.ppm` 16x12, `h*.ppm` 32x24 (2x-Nachbar, entspricht
`hd_zu_ref`), PPM-Binaerformat passend zu `harness/dumps.py` (`load_ppm`).

- `flimmer`: r in beiden Frames identisch; h Frame 1 aendert genau einen r-Pixel
  (2x2-HD-Block bei r-Pixel x=5,y=4) um Kanal-Delta `(R,G,B) = (+30,+30,0)`.
  Luma-Delta = 20.0 (<= `SCHWELLE=25`), Maximalkanal-Delta = 30.0 (> 25).
- `verschoben`: r in beiden Frames identisch; h wie r 2x hochskaliert, aber der
  mittlere Streifen (r-Zeilen 4..8, h-Zeilen 8..16) ist in h um 4 HD-Spalten
  horizontal gerollt (= 2 r-Spalten). Die uebrigen Streifen passen exakt.

## Ergebnisse (Python, Coder-Lauf)

`python3 -m py_compile harness/bildfolge.py harness/seq_metrics.py` -> rc=0.
Aufrufe je Fixture:
`bildfolge.py <dir> --csv a.csv --json a.json` und `seq_metrics.py <dir>`.

| Fixture | Werkzeug | Frame | `flimmer_px` | `versatz_dx` | `versatz_dy` | `versatz_uneinheitlich` | `strip_dx` | `strip_dx_std` |
|---|---|---|---|---|---|---|---|---|
| `flimmer` | bildfolge | 0/1 | 0 / 0 | 0 / 0 | 0 / 0 | false / false | `0 0 0` | 0.0000 |
| `flimmer` | seq_metrics | 0/1 | 0 / 0 | 0 / 0 | 0 / 0 | false / false | `0 0 0` | 0.0000 |
| `verschoben` | bildfolge | 0/1 | 0 / 0 | 0 / 0 | 0 / 0 | true / true | `0 -2 0` | 0.9428 |
| `verschoben` | seq_metrics | 0/1 | 0 / 0 | 0 / 0 | 0 / 0 | true / true | `0 -2 0` | 0.9428 |

`a.csv` und `seq_metrics.csv` sind auf beiden Fixturen byte-identisch; JSON-Frames
tragen dieselben Werte (zusaetzlich `h`/`r`/`md5_*`; `seq_metrics.json` erhaelt das
identische Schema ueber `werte_aus`). Zusatzprobe: `seq_metrics.py <run>` mit
`<run>/seq/` akzeptiert und schreibt `seq_metrics.csv`/`.json` nach `<run>/`.

## Maximalkanal gegen Luma (verworfen)

Auf `flimmer` (Frame 1) zaehlt die alte Maximalkanal-Definition
`abs(h[i]-h[i-1]).max(axis=2) > 25` **1** Pixel (`flimmer_px_alt = 1`, weil
max-Kanal-Delta 30 > 25), die Luma-Definition
`abs(lum(h[i])-lum(h[i-1])) > 25` **0** Pixel (`flimmer_px_neu = 0`, weil
Luma-Delta 20 <= 25). Dieselbe Zahl an einem Pixel: **1 gegen 0**. Die
Maximalkanal-Definition ist damit als abweichend belegt und entfaellt; verbindlich ist
die Luma-Definition aus `bildfolge.py` (`SCHWELLE=25`, `shift_probe.lum`).

## Verbleibende Unterschiede / Schema

- Streifenraster: frueher feste 16-Zeilen-Streifen und nur `dx`; jetzt bis zu 16
  gleich grosse Streifen (mindestens 4 Zeilen) und `(dx, dy)`. Die frueheren
  `best_strip_dx`-Zahlen sind daher nicht 1:1 mit den neuen `strip_dx` vergleichbar.
  Auf 12 Zeilen ergeben sich 3 Streifen zu 4 Zeilen (alte Definition: ein Streifen
  ueber alle 12 Zeilen).
- `seq_metrics.csv`: gewohntes Schema `index,h,r,flicker_px,strip_dx_std,strip_dx`
  ersetzt durch das vereinheitlichte bildfolge-Schema `idx,frame,flimmer_px,
  flimmer_share,versatz_dx,versatz_dy,versatz_uneinheitlich,strip_dx,strip_dx_std,
  md5_h,md5_r` (gleiche Pfade, ein Werkzeug). `strip_dx_std` bleibt erhalten, weil
  aus `strip_dx` ableitbar; `h`/`r` stehen weiter im JSON, nicht mehr in der CSV.
- `seq_metrics.json`: `flicker_px` heisst jetzt `flimmer_px`, zusaetzlich
  `versatz_dx/dy/uneinheitlich`; Summary `strip_height` (feste 16) entfaellt, weil
  die Streifenhoehe jetzt aus der Bildhoehe folgt (`strips` bleibt). Summary-Zaehler
  heissen `flimmer_px_sum`/`flimmer_px_max`.
- Fehlende Paare werden jetzt einzeln genannt (wie in `bildfolge.py`) statt eines
  Abbruchs bei ungleicher Dateianzahl; `werte_aus` bleibt die einzige Rechnung.

## Builder-Pruefung (ausstehend)

Im Builder-Lauf: `python3 -m py_compile harness/bildfolge.py harness/seq_metrics.py`
sowie die vorhandenen Bildfolgen, z.B.
`python3 harness/bildfolge.py reports/sicht/probe-60/seq --csv reports/konform/bildfolge_probe60.csv --json reports/konform/bildfolge_probe60.json`
und `python3 harness/seq_metrics.py <run-ordner>` (inkl. Unterordner `seq`), danach
Vergleich der Zahlen und ggf. Lauf auf die 30-Frame-Aufnahme sowie Sichtpaar #28/#41.
