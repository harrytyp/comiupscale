# Testbericht skip_inventory_frames

Branch: `tests-skip-inventory-frames`
Basis: `4a8ce8c8`

## Testdatei

`tests/test_skip_inventory_frames.py` – 15 Tests, stdlib `unittest` plus `PIL`.
Temporaere Bilder liegen ausschliesslich unter `tempfile.TemporaryDirectory(dir="/opt/data/cache/scratch")`.

## Testnamen

BraunObenTest:
- `test_braun_ergibt_100`
- `test_weiss_ergibt_0`
- `test_schwarz_ergibt_0`
- `test_rgb_120_60_60_ergibt_100`
- `test_rgb_120_40_50_ergibt_0`
- `test_rgb_60_30_20_ergibt_0`
- `test_rgb_215_100_100_ergibt_0`
- `test_rueckgabe_ist_int`
- `test_nur_obere_14_prozent_weiss_oben`
- `test_nur_obere_14_prozent_braun_oben`
- `test_ppm_wird_gelesen`

MainTest:
- `test_main_verschiebt_ppms_ueber_grenze_nicht_png`
- `test_main_ohne_argument_gibt_1_und_aendert_nichts`
- `test_main_grenze_gleich_zaehlt_als_treffer`
- `test_main_unter_grenze_bleibt_liegen`

## git diff --stat

```
 .../launcher/tests-skip-inventory-frames-report.md |  67 +++++++++
 tests/test_skip_inventory_frames.py                | 159 +++++++++++++++++++++
 2 files changed, 226 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando:

```
./venv/bin/python3 tests/test_skip_inventory_frames.py
```

Erwartete Ausgabe:

```
...............
----------------------------------------------------------------------
Ran 15 tests in ...

OK
```

Lokale Gegenprobe mit `python3 tests/test_skip_inventory_frames.py` (PIL 13.0.0, kein Build/Emulator):
`Ran 15 tests` und `OK`.

## Abweichung Docstring/Code

Der Docstring spricht allgemein von "Aufnahmebildern", die in `verworfen` verschoben werden.
`main()` fasst aber ausschliesslich `*.ppm`-Dateien an; PNGs bleiben unberuehrt am alten Platz.
Das ist im Test `test_main_verschiebt_ppms_ueber_grenze_nicht_png` festgehalten.
Die Prozentberechnung in `braun_oben` entspricht der Beschreibung (Integer-Prozent, obere 14 Prozent),
und `main()` sortiert mit `>= grenze` aus.
