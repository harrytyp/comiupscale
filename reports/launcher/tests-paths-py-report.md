# Bericht `tests-paths-py`: Tests fuer `scripts/paths.py`

Stand: 18.12.2026
Branch: `tests-paths-py` (Kopf `origin/main` = `19e8d6c0`)
Test-Commit: `7189c4c0` (`tests: Pfadaufloeser paths.py mit unittest absichern`)

## Ergebnis

`scripts/paths.py` bleibt unveraendert. Neu ist `tests/test_paths.py` mit
stdlib-`unittest`; alle Tests laufen ohne Repo-Dateien anzulegen.

- Testzahl: **7** `def test_...`-Methoden
- Kein Build, keine Emulation, keine Messung noetig (nur Standardbibliothek)

### Testnamen

1. `test_project_root_is_parent_of_scripts` — `PROJECT_ROOT` ist das
   Verzeichnis ueber `scripts/` und enthaelt `scripts/` und `launcher/`.
2. `test_path_joins_parts_under_project_root` — `_path("a", "b")` entspricht
   `normpath(join(PROJECT_ROOT, "a", "b"))`.
3. `test_path_normalizes_parent_segments` — `_path("a", "..", "b")` wird zu
   `<PROJECT_ROOT>/b` normalisiert.
4. `test_path_without_parts_returns_project_root` — `_path()` ohne Teile
   ergibt `PROJECT_ROOT`.
5. `test_trace_marks_existing_and_missing_paths` — mit
   `patch.object(paths_mod, "trace", True)` und
   `contextlib.redirect_stdout` erscheinen zwei `[paths]`-Zeilen: `✓` fuer
   vorhandenes `scripts/` und `✗` fuer eine fehlende Sonde; danach ist
   `paths_mod.trace` wiederhergestellt.
6. `test_trace_attribute_is_restored_by_patch` — `patch.object` stellt
   `paths.trace` nach dem Kontext wieder her.
7. `test_game_dir_is_game_under_project_root` — `GAME_DIR` endet auf `/game`
   und liegt unter `PROJECT_ROOT`.

`paths.trace` wird ausschliesslich per `unittest.mock.patch.object` geaendert
und jeweils wiederhergestellt; es entstehen keine Dateien im Repo.

## Docstring-Befund (nur gemeldet, nicht implementiert)

`scripts/paths.py:13` verspricht:

    paths.validate()      # checks all paths exist, returns report

Eine Funktion `validate` gibt es nicht; `grep -n "def validate" scripts/paths.py`
ist leer, `grep -n "def " scripts/paths.py` zeigt nur `_path` (`:22`).
`scripts/paths.py` wurde nicht angefasst; `validate()` wurde nicht implementiert.

## `git diff --stat` (Test-Commit)

```
 tests/test_paths.py | 85 +++++++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 85 insertions(+)
```

## Builder-Kommando und Ausgabe

Im Worktree liegt kein `venv/`; verwendet wurde das venv des Haupt-Repos.
Builder im Haupt-Repo/Worktree mit venv:

```
PYTHONDONTWRITEBYTECODE=1 venv/bin/python3 tests/test_paths.py
```

und mit System-Python:

```
PYTHONDONTWRITEBYTECODE=1 python3 tests/test_paths.py
```

Ausgabe (beide Interpreter, Exit 0):

```
test_game_dir_is_game_under_project_root (__main__.PathsTest.test_game_dir_is_game_under_project_root) ... ok
test_path_joins_parts_under_project_root (__main__.PathsTest.test_path_joins_parts_under_project_root) ... ok
test_path_normalizes_parent_segments (__main__.PathsTest.test_path_normalizes_parent_segments) ... ok
test_path_without_parts_returns_project_root (__main__.PathsTest.test_path_without_parts_returns_project_root) ... ok
test_project_root_is_parent_of_scripts (__main__.PathsTest.test_project_root_is_parent_of_scripts) ... ok
test_trace_attribute_is_restored_by_patch (__main__.PathsTest.test_trace_attribute_is_restored_by_patch) ... ok
test_trace_marks_existing_and_missing_paths (__main__.PathsTest.test_trace_marks_existing_and_missing_paths) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.003s

OK
```

(Getestet mit `/opt/data/local/comi-hd-repo/venv/bin/python3`, 0.003s, und
System-`python3`, 0.001s.)
