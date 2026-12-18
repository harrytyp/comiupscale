# Testbericht `tests-shift-probe`

Datum: 2026-12-18
Branch: `tests-shift-probe`
Neue Datei: `tests/test_shift_probe.py` (13 Testmethoden)
`harness/shift_probe.py` bleibt unveraendert.

## Testnamen

1. `test_lum_drei_kanaele_int16_mittel`
2. `test_lum_alpha_wird_ignoriert`
3. `test_lum_rueckgabe_ist_zweidimensional`
4. `test_main_gleiches_bild`
5. `test_main_schwarz_gegen_weiss`
6. `test_main_verschiebung_um_zwei_pixel`
7. `test_main_nur_gerade_versaetze`
8. `test_main_maxv_null_prueft_nur_null`
9. `test_main_maxv_zwei_prueft_nur_gerade_paare`
10. `test_main_ausschnittsgrenze_bei_maxv_acht`
11. `test_main_scale_to_verkleinert_hd`
12. `test_main_fehlendes_argument_wirft_indexerror`
13. `test_main_gibt_none_zurueck`

Alle PPM-Bilder werden in `tempfile.TemporaryDirectory()` selbst gebaut (8x8, 16x16),
`sys.argv` per `mock.patch.object` gesetzt, `stdout` per `contextlib.redirect_stdout`
abgefangen.

## Befunde beim Schreiben

- `lum()` liefert nach `astype(np.int16).mean(axis=2)` tatsaechlich `float64`, nicht
  `int16` (numpy 2.4.6 geprueft: `[[20.]] float64 (1, 1)`). Der Test prueft deshalb
  2D-Form und exakte Werte (20, 85) statt des im Auftrag genannten `int16`-dtypes,
  der mit unveraendertem `shift_probe.py` rot waere.
- Bei einfarbigen 8x8-Bildern sind alle gueltigen Versaetze gleich gut; die Schleife
  beginnt bei `dy=-maxv`, der erste gueltige Versatz ist `(-4, -4)`, und die strikte
  `<`-Bedingung haelt ihn. Die geforderten Ausgaben `dx=0 dy=0` fuer das einfarbige
  Gleichtest-/Schwarz-Weiss-Paar werden daher mit `maxv=0` geprueft.
- Fuer die verschobene Probe ist das Muster vertikal variierend gewaehlt, damit
  `dy=0` eindeutig minimal ist. Wegen der Ausschnittsformel
  `a[y0:y1, x0:x1] - b[y0-dy:y1-dy, x0-dx:x1-dx]` liefert ein `hd` mit Inhalt bei
  `x=2..5` gegenueber `ref` mit Inhalt bei `x=4..7` den erwarteten `dx=2 dy=0`.

## Builder-Kommando und Ausgabe

Kommando:

```
./venv/bin/python3 tests/test_shift_probe.py
```

Lauf mit dem Repo-venv (im Worktree ist `venv/` nicht ausgecheckt, verwendet wurde
`/opt/data/local/comi-hd-repo/venv/bin/python3`):

```
.............
----------------------------------------------------------------------
Ran 13 tests in 0.021s

OK
```

## `git diff --stat`

```
 reports/launcher/tests-shift-probe-report.md |  68 ++++++++
 tests/test_shift_probe.py                    | 230 +++++++++++++++++++++++++++
 2 files changed, 298 insertions(+)
```
