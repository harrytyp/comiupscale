# tests-diagnose — Bericht

Stand: 2026-12-18, Branch `tests-diagnose`, Basis `df52b4d7`.

## Umfang

- Neue Datei: `tests/test_diagnose.py` (stdlib `unittest`, `tempfile`, synthetische Logs, `contextlib.redirect_stdout`, gepatchtes `sys.argv`, `runpy` fuer den `__main__`-Block).
- `scripts/diagnose.py` unveraendert.
- Kein Build, keine Emulation, kein Lauf mit echten `logs/`-Dateien.

## Testzahl und Testnamen (17 Tests)

1. `test_bg_one_has_no_background_problem`
2. `test_bg_zero_reports_missing_background`
3. `test_costume_hits_deduplicated_by_actor_and_costume`
4. `test_costume_load_fail_is_reported`
5. `test_costume_misses_deduplicated_by_actor_and_costume`
6. `test_fg_pixels_percentage_is_printed`
7. `test_font_chars_and_drawn_are_printed`
8. `test_full_hddbg_line_reports_one_frame_and_room`
9. `test_last_frame_wins_and_rooms_are_unique`
10. `test_log_without_hddbg_reports_zero_frames`
11. `test_no_hd_costume_count_is_reported`
12. `test_object_counts_are_printed_in_section`
13. `test_offscreen_list_truncated_to_five`
14. `test_two_hddbg_lines_yield_two_frames`
15. `test_two_offscreen_warnings_reported`
16. `test_usage_exit_without_argument`
17. `test_zero_cost_mgr_and_zero_font_chars_reports_font_manager_inactive`

## git diff --stat

```text
 reports/launcher/tests-diagnose-report.md |  74 ++++++++++
 tests/test_diagnose.py                    | 229 +++++++++++++++++++++++++++++++++++++++++++++++++
 2 files changed, 303 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando: `./venv/bin/python3 tests/test_diagnose.py`

Hinweis: `./venv/bin/python3` ist in diesem Worktree nicht vorhanden; die Ausgabe unten
stammt aus einem leichten Lauf mit System-`python3` (3.14.9) im Worktree
(`python3 tests/test_diagnose.py`). Der Builder bitte mit dem venv-Kommando
gegenpruefen; erwartet werden `Ran 17 tests` und `OK`.

```text
$ python3 tests/test_diagnose.py
----------------------------------------------------------------------
Ran 17 tests in 0.012s

OK
```

## Abweichungen / Hinweise fuer den Builder

- Aufgabenstellung nennt `step2: fgPixels=500/1000 (50.0)%`; der Regex in
  `scripts/diagnose.py:45` erwartet das Prozentzeichen innerhalb der Klammer:
  `\(([0-9.]+)%\)`. `tests/test_diagnose.py` nutzt daher die vom Parser
  akzeptierte Form `step2: fgPixels=500/1000 (50.0%)` (wie auch in
  `tests/test_hd_diagnose.py`). Mit `(50.0)%` wuerde `fg_pct` nicht gesetzt und
  die Ausgabe enthielte keine `fgPixel %`-Zeile. Produktionscode wurde nicht
  geaendert.
- Beobachteter Randfall in `scripts/diagnose.py`: Eine Nicht-Summary-Zeile
  (z.B. `step2: fgPixels=...`) vor der ersten `HDDBG room=...`-Zeile macht
  `current` nicht-leer; beim ersten `HDDBG` wird dieser Dict nach `frames`
  gehaengt und `rooms = set(f['room'] for f in frames)` (`:112`) wirft dann
  `KeyError: 'room'`. Der Auftrag beschreibt diesen Fall als "kein Crash, weil
  `.get` benutzt wird" — das gilt nur fuer die Ausgabe, nicht fuer die
  Raum-Sammlung. Nicht in den Tests festgehalten, da Produktionscode nicht
  geaendert werden durfte.
- `off-screen`-Liste: zwei Zeilen ergeben `- 2 Off-Screen-Warnungen`; bei sieben
  Zeilen werden fuenf ausgegeben (Deckelung `offscreen[:5]`).
