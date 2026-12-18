# tests-asset-manifest

Rolle: coder. Branch `tests-asset-manifest`. Nur die neue Testdatei
`tests/test_asset_manifest.py` und dieser Bericht; `scripts/asset_manifest.py` und
`docs/asset-manifest.txt` bleiben unveraendert. Kein Build, kein cargo, keine Emulation,
keine Messung.

## Ergebnis

7 Testmethoden in `tests/test_asset_manifest.py` (stdlib `unittest`, nur stdlib-Importe,
kein Netz, keine echten Assets, kein Schreiben in `docs/asset-manifest.txt` oder
`release/linux/hd`; `HD`, `MANIFEST` und `sys.argv` werden per `unittest.mock` gepatcht).

Testnamen:

- `test_sha256_known_vector` — `b"abc"` ->
  `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`
- `test_walk_only_files_nested_and_sorted` — nur Dateien, Unterordner mit `/` im Relpfad,
  Dateinamen sortiert, leere Ordner ignoriert
- `test_main_writes_sorted_manifest_with_header` — Kopfzeile `# Pfad\tGroesse\tSHA-256  (release/linux/hd)`,
  je Datei `rel\tsize\tsha`, sortiert, Rueckgabe 0
- `test_check_matching_manifest_returns_0` — Liste und Baum gleich -> 0
- `test_check_additional_file_returns_1_and_reports_new` — zusaetzliche Datei -> 1, `neu: 1`
- `test_check_missing_file_returns_1_and_reports_missing` — fehlende Datei -> 1, `fehlt: 1`
- `test_check_changed_content_same_size_returns_1_and_reports_changed` — geaenderter Inhalt
  gleicher Groesse -> 1, `abweichend: 1`

## `git diff --stat`

```
 tests/test_asset_manifest.py | 167 +++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 167 insertions(+)
```

## Builder-Pruefung

Kommando:

```
venv/bin/python3 tests/test_asset_manifest.py
```

Erwartete Ausgabe (stdlib only, daher auch mit System-`python3` lokal geprueft):

```
.......
----------------------------------------------------------------------
Ran 7 tests in 0.010s

OK
```

Zusaetzlich: `git status` bleibt nach dem Lauf sauber (nur die bekannten fremden
untracked Dateien `opencode.json` und `run/`).
