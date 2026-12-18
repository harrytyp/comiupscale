# COMI Launcher Build-Pruefung: Suite auf `origin/main`

Stand 2026-12-18, Lane `build/launcher-suite`, Worktree
`/opt/data/worktrees/comi-build`. Kein Push, kein Merge, kein Tag, keine
Produktionsdateien geaendert.

## Basis

- Auftrag verlangt Basis `d0909b5c` (Merge `build-adopt` + `test-kommandos`).
- Tatsaechlicher Worktree-HEAD und `origin/main`: `81ac5648`
  (Merge `express-setup`, davor `build-all-fehler`).
- `d0909b5c` ist Vorfahr von `81ac5648` (`git merge-base --is-ancestor`
  rc=0); der Lauf deckt damit die geforderte Basis plus zwei spaetere Merges
  auf `origin/main` ab.
- Sparse-Worktree: `LICENSES/` war bereits ausgecheckt; kein
  `git sparse-checkout add` noetig.
- Fremde Arbeitsbaum-Aenderungen unangetastet: `scripts/setup_build_env.sh`
  (nur CRLF-Zeilenenden im Diff), untracked `opencode.json` und `run/`.

## Ergebnis (alle Befehle ohne exportierte Vulkan-Variablen)

Jeweils `env -u VK_ICD_FILENAMES -u LD_LIBRARY_PATH`:

| Befehl | rc | Ergebnis |
|---|---|---|
| `./launcher/cargo.sh check` | 0 | gruen, nur Warnungen (deprecated rustls, dead_code, unreachable pattern) |
| `./launcher/cargo.sh test` | 0 | 446 bestanden, 0 fehlgeschlagen, 0 ignoriert, 0 Doc-Tests |
| `./launcher/cargo.sh run -- --selftest` | 0 | `selftest ok: page=home elements=34` |
| `./launcher/cargo.sh run -- --headless --page home --size 640x400 --out <tmp>/home.png` | 0 | `headless ok: page=home state=empty size=640x400 out=<tmp>/home.png`; PNG 1024556 Bytes, Signatur `89 50 4e 47 0d 0a 1a 0a` (enthaelt `89504e47`) |
| `python3 -m unittest tests.test_release_catalog` | 0 | `Ran 11 tests in 5.060s`, `OK` |

### Testzahlen je Gruppe (`cargo.sh test`)

- Lib-Unit (`src/lib.rs`): 98
- Bin-Unit (`src/main.rs`): 110
- `update_helper` (`src/bin/update_helper.rs`): 0
- Integration (`tests/*.rs`, 34 Dateien): 238
  - davon `tests/smoke.rs`: 4/4
  - davon `tests/snapshots.rs`: 1/1 (sechs Seiten mit 1 % Pixeltoleranz)
  - neu aus `build-adopt`: `tests/build_adopt.rs` 8/8
- Doc-Tests: 0
- **Summe: 446 bestanden, 0 fehlgeschlagen, 0 ignoriert**

Einzelne Integrationstests: `build_screen` 9, `catalog_freshness` 5,
`component_repair` 3, `download_space` 2, `engine_rollback` 4,
`engine_versions` 3, `express_setup` 7, `hilfe_info` 8, `home_status` 8,
`i18n` 21, `install_preflight` 3, `log_preview` 4, `logs_vorschau_ui` 8,
`music` 5, `packs_state` 8, `pipeline_components` 6, `play_button` 8,
`repair_button` 8, `report_buttons` 8, `self_build` 11, `settings_state` 8,
`setup_spielordner` 9, `state_fields` 4, `update_apply` 14,
`update_button` 13, `update_check` 8, `update_rollback` 6, `upscaler` 10,
`version_catalog` 6, `versions_sicht` 1, `videos` 7.

## Abweichung gegen 260

- Letzter belegter Stand (`reports/launcher/phase75-report.md:44-51`): 260
  bestanden (85 Lib, 96 Bin, 0 `update_helper`, 79 Integration, 0 Doc).
- Aktuell: 446 bestanden, also **+186**: Lib +13, Bin +14, Integration +159.
  Die Integrationstests sind von 79 auf 238 in 34 Dateien gewachsen
  (u. a. `build_adopt`, `express_setup`, `build_screen`, weitere
  Integrationsdateien aus den gemergten Branches).
- Keine roten Zeilen.

## Offene Punkte

- Basis-Abweichung: Lauf erfolgte auf `81ac5648` (aktuelles `origin/main`,
  Obermenge von `d0909b5c`), nicht isoliert auf `d0909b5c`.
- Logs-Snapshot-Baseline bleibt laut `docs/LAUNCHER.md:485-488` offen
  benannt; der Snapshot-Test lief gruen (1/1, sechs Seiten innerhalb 1 %).
- `scripts/setup_build_env.sh` zeigt fremde Aenderung (CRLF), nicht
  angefasst.
