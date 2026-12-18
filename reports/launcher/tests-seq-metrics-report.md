# tests-seq-metrics: unittest fuer harness/seq_metrics.py

Branch: `tests-seq-metrics` (Basis `da67b1ac`)

## Ergebnis

- Neue Testdatei: `tests/test_seq_metrics.py`
- Testzahl: 14 (alle gruen, Ausgabe `OK`)
- `harness/seq_metrics.py` und `harness/bildfolge.py` unveraendert.
- `bildfolge.werte_aus` wird nie ausgefuehrt, keine Bildordner gelesen.

## Testnamen

- `test_argv0_ist_unerheblich`
- `test_doppelte_slashes_werden_normalisiert`
- `test_falsche_argumentzahl_ruft_werte_aus_nicht_auf`
- `test_import_ruft_main_nicht_auf`
- `test_main_gibt_none_zurueck`
- `test_main_ohne_systemexit_bei_erfolg`
- `test_main_ruft_werte_aus_mit_standardpfaden`
- `test_max_versatz_ist_24`
- `test_mit_zwei_argumenten_systemexit_mit_text`
- `test_ohne_argument_systemexit_mit_text`
- `test_pfad_mit_leerzeichen_bleibt_erhalten`
- `test_relative_pfade_werden_absolut`
- `test_systemexit_wird_durchgereicht`
- `test_werte_aus_genau_einmal_aufgerufen`

## git diff --stat

```
 tests/test_seq_metrics.py | 147 ++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 147 insertions(+)
```

## Builder-Kommando und Ausgabe

```
$ ./venv/bin/python3 tests/test_seq_metrics.py
test_argv0_ist_unerheblich (__main__.SeqMetricsTest.test_argv0_ist_unerheblich) ... ok
test_doppelte_slashes_werden_normalisiert (__main__.SeqMetricsTest.test_doppelte_slashes_werden_normalisiert) ... ok
test_falsche_argumentzahl_ruft_werte_aus_nicht_auf (__main__.SeqMetricsTest.test_falsche_argumentzahl_ruft_werte_aus_nicht_auf) ... ok
test_import_ruft_main_nicht_auf (__main__.SeqMetricsTest.test_import_ruft_main_nicht_auf) ... ok
test_main_gibt_none_zurueck (__main__.SeqMetricsTest.test_main_gibt_none_zurueck) ... ok
test_main_ohne_systemexit_bei_erfolg (__main__.SeqMetricsTest.test_main_ohne_systemexit_bei_erfolg) ... ok
test_main_ruft_werte_aus_mit_standardpfaden (__main__.SeqMetricsTest.test_main_ruft_werte_aus_mit_standardpfaden) ... ok
test_max_versatz_ist_24 (__main__.SeqMetricsTest.test_max_versatz_ist_24) ... ok
test_mit_zwei_argumenten_systemexit_mit_text (__main__.SeqMetricsTest.test_mit_zwei_argumenten_systemexit_mit_text) ... ok
test_ohne_argument_systemexit_mit_text (__main__.SeqMetricsTest.test_ohne_argument_systemexit_mit_text) ... ok
test_pfad_mit_leerzeichen_bleibt_erhalten (__main__.SeqMetricsTest.test_pfad_mit_leerzeichen_bleibt_erhalten) ... ok
test_relative_pfade_werden_absolut (__main__.SeqMetricsTest.test_relative_pfade_werden_absolut) ... ok
test_systemexit_wird_durchgereicht (__main__.SeqMetricsTest.test_systemexit_wird_durchgereicht) ... ok
test_werte_aus_genau_einmal_aufgerufen (__main__.SeqMetricsTest.test_werte_aus_genau_einmal_aufgerufen) ... ok

----------------------------------------------------------------------
Ran 14 tests in 0.004s

OK
```

Hinweis: Der Testlauf wurde mit dem vorhandenen venv-Python des Haupt-Repos
(`/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_seq_metrics.py`)
im Lane-Worktree ausgefuehrt; es wurde kein Build und keine Emulation gefahren.
