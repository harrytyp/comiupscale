# COMI Launcher Build-Pruefung: Suite auf `origin/main` `bd90e393`

Stand 2026-12-18, Lane `build/launcher-main`, Worktree
`/opt/data/worktrees/comi-build`. Kein Push, kein Merge, kein Tag, keine
Produktionsdateien geaendert, kein Fix in diesem Lauf.

## Basis

- Worktree-HEAD: `bd90e393` (Merge `versions-hd`, davor `d15a273a` Merge
  `katalog-assets-default`). Entspricht `origin/main`.
- Enthaelt gegenueber der letzten vollen Suite (`81ac5648`,
  `reports/launcher/build-suite-report.md`):
  - `katalog-assets-default` (`f93e881e`, Merge `d15a273a`):
    `scripts/generate_release_catalog.py`, `.github/workflows/release.yml`,
    `tests/test_release_catalog.py`.
  - `versions-hd` (`82395b26`, Merge `bd90e393`):
    `launcher/src/app.rs`, `launcher/src/screens.rs`,
    `launcher/tests/versions_hd.rs` (5 Faelle).
- Sparse-Worktree: `LICENSES/` war bereits ausgecheckt; kein
  `git sparse-checkout add` noetig.
- `df -m /opt/data`: 311130 MB frei. `pgrep -a scummvm`: kein Lauf.
- Fremde Arbeitsbaum-Aenderungen unangetastet: `scripts/setup_build_env.sh`
  (modified), untracked `opencode.json` und `run/`.

## Ergebnis (alle Befehle ohne exportierte Vulkan-Variablen)

Jeweils `env -u VK_ICD_FILENAMES -u LD_LIBRARY_PATH`:

| Befehl | rc | Ergebnis |
|---|---|---|
| `./launcher/cargo.sh check` | 0 | gruen, nur Warnungen (`dead_code`, `dropping_copy_types`, u. a.) |
| `./launcher/cargo.sh test` | 0 | 456 bestanden, 0 fehlgeschlagen, 0 ignoriert, 0 Doc-Tests |
| `./launcher/cargo.sh run -- --selftest` | 0 | `selftest ok: page=home elements=34` |
| `./launcher/cargo.sh run -- --headless --page home --size 640x400 --out /opt/data/cache/scratch/build-suite/home.png` | 0 | `headless ok: page=home state=empty size=640x400 out=...`; PNG 1024556 Bytes, Signatur `89504e47` |
| `python3 -m unittest tests.test_release_catalog` | 0 | `Ran 13 tests in 8.800s`, `OK` |

### Testzahlen je Gruppe (`cargo.sh test`)

- Lib-Unit (`src/lib.rs`): 98/98
- Bin-Unit (`src/main.rs`): 110/110
- `update_helper` (`src/bin/update_helper.rs`): 0
- Integration (`tests/*.rs`): 248/248
  - davon `tests/smoke.rs`: 4/4
  - davon `tests/snapshots.rs`: 1/1 (sechs Seiten mit 1 % Pixeltoleranz)
  - davon `tests/versions_hd.rs`: 10/10 (5 Faelle aus `versions_hd.rs`,
    5 zusaetzlich gespiegelte `theme::tests::*` ueber
    `#[path = "../src/theme.rs"] mod theme`)
- Doc-Tests: 0
- **Summe: 456 bestanden, 0 fehlgeschlagen, 0 ignoriert**

Einzelne Integrationstests: `build_adopt` 8, `build_screen` 9,
`catalog_freshness` 5, `component_repair` 3, `download_space` 2,
`engine_rollback` 4, `engine_versions` 3, `express_setup` 7, `hilfe_info` 8,
`home_status` 8, `i18n` 21, `install_preflight` 3, `log_preview` 4,
`logs_vorschau_ui` 8, `music` 5, `packs_state` 8, `pipeline_components` 6,
`play_button` 8, `repair_button` 8, `report_buttons` 8, `self_build` 11,
`settings_state` 8, `setup_spielordner` 9, `smoke` 4, `snapshots` 1,
`state_fields` 4, `update_apply` 14, `update_button` 13, `update_check` 8,
`update_rollback` 6, `upscaler` 10, `version_catalog` 6, `versions_hd` 10,
`versions_sicht` 1, `videos` 7.

## Abweichung gegen 446 / 11

- `cargo.sh test`: 456 statt erwartet 451 (`446 + 5`), also **+5**.
  - Grund: `launcher/tests/versions_hd.rs` bindet `src/theme.rs` per
    `#[path = "../src/theme.rs"] mod theme;` ein. Die 5 `#[test]`-Faelle
    in `theme.rs` laufen dadurch zusaetzlich im `versions_hd`-Testbinar
    (`theme::tests::fonts_load_and_have_licenses`,
    `palette_has_required_color_families`,
    `style_tokens_are_complete_and_consistent`,
    `svg_ornaments_are_own_drawings_with_svg_root`, `theme_contrast`).
  - Die 5 erwarteten neuen `versions_hd`-Faelle sind alle vorhanden und
    gruen; 446 + 5 neue + 5 gespiegelte Theme-Tests = 456. Nichts wurde
    entfernt.
- `tests.test_release_catalog`: 13 statt 11, also **+2**.
  - Grund: `katalog-assets-default` (`f93e881e`) hat zwei Tests ergaenzt
    (`test_default_assets_manifest_is_used_without_flag`,
    `test_missing_default_assets_manifest_does_not_abort`); 11 + 2 = 13.

## Rote Tests

Keine. Alle Gruppen rc=0, 0 fehlgeschlagen.

## Offene Punkte

- `versions_hd`-Testbinar fuehrt die 5 Theme-Tests doppelt aus (Quelle:
  `#[path = "../src/theme.rs"] mod theme;` in `launcher/tests/versions_hd.rs`).
  Nicht in diesem Lauf gefixt; fuer kuenftige Zaehlung ggf. im Testmodul
  bereinigen.
- `launcher/tests/versions_hd.rs` wird damit mit 10 statt 5 Testzeilen
  gezaehlt; die erwartete Summe 451 setzt 5 statt 10 an.
- Fremde Aenderung `scripts/setup_build_env.sh` und untracked
  `opencode.json`/`run/` unangetastet.
