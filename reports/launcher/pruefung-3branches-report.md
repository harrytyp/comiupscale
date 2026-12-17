# Pruefbericht: drei offene Coder-Branches auf main

Rolle: build. Basis: `origin/main` `c51cf754`. Build-Branch: `build/pruefung-i18n-registry-token`.

## Merges auf den Build-Branch

Alle drei Branches aendern disjunkte Dateien; keine Konflikte.

- `i18n-modul` `2396e668` -> Merge `33273a95` (`launcher/src/i18n.rs`, `launcher/src/lib.rs`, `launcher/tests/i18n.rs`, `reports/launcher/i18n-modul-report.md`)
- `registry-suche` `6ef27d69` -> Merge `6e6ca6a9` (`launcher/src/services/game.rs`, `reports/launcher/registry-suche-report.md`)
- `report-token-redaktion` `3c2a1d0d` -> Merge `a018f016` (`launcher/src/services/report.rs`, `reports/launcher/token-redaktion-report.md`)

`git diff origin/main..HEAD --stat`: 8 Dateien, +827/-5. Davon nur die Branch-Dateien plus dieser Bericht. Keine Aenderung an `scummvm/`, `third_party/`, `psp/`, `src/`, Assets, `docs/`, `tools/oracle/`, `screens.rs`, `app.rs`, `theme.rs`, Snapshots oder Vertragstest. Kein neues `getenv`, kein neues `-D` (nur bestehende Report-Doku erwaehnt `std::env::var_os`).

## Befehle und Ergebnisse

Umgebung fuer alle Cargo-Laeufe: `VK_ICD_FILENAMES=/opt/hermes/tools/chromium-1254/chrome-linux64/vk_swiftshader_icd.json`, `LD_LIBRARY_PATH=/opt/hermes/tools/chromium-1254/chrome-linux64`, `-j1`.

| Befehl | rc | Ergebnis |
| --- | --- | --- |
| `./launcher/cargo.sh check -j1` | 0 | ok |
| `./launcher/cargo.sh test -j1 --lib game` | 0 | 9 passed, 0 failed (7 Tests im Modul `services::game`, plus 2 weitere Tests mit `game` im Namen) |
| `./launcher/cargo.sh test -j1 --lib services::game` | 0 | 7 passed, 0 failed (7/7) |
| `./launcher/cargo.sh test -j1 --lib` | 0 | 93 passed, 0 failed |
| `./launcher/cargo.sh test -j1 --test i18n` | 0 | 7 passed, 0 failed (7/7) |
| `./launcher/cargo.sh test -j1 --test update_apply` | 0 | 11 passed, 0 failed |
| `./launcher/cargo.sh test -j1 --no-fail-fast` | 101 | 382 passed, 2 failed, 0 ignored (34 Suites) |
| `PYTHONPATH=/opt/data/home/.local/lib/python3.14/site-packages python3 tests/test_launcher_contract.py` | 0 | 8 Tests, alle ok |

Der Vertragstest brauchte `pyfiglet` aus dem Benutzer-Python (`/opt/data/home/.local/lib/python3.14/site-packages`); ohne diesen nur Umgebungs-Pfad brach der Import mit `ModuleNotFoundError: pyfiglet` (rc=1). Keine Branch- oder Repo-Aenderung dafuer.

## Rote Faelle im vollen Lauf

Beide roten Faelle liegen ausserhalb des Branch-Diffs (keine der geaenderten Dateien, i18n ist nicht in Screens verdrahtet) und sind vorbestehend auf `main`:

1. `tests::every_screen_state_and_size_fits_without_overlap` (Bin `comi-hd-launcher`, `src/main.rs:511`): `extras empty 1280x800: app/screen-body outside window rect=[24.0, 138.20313, 1232.0, 936.6094]` (Unterkante 936.61 > Fensterhoehe 800; Layout-Abweichung der Extras-/Hilfe-Karte, vorbestehend, zuletzt 1074.8 > 800 berichtet).
2. `snapshots_match_with_pixel_tolerance` (`tests/snapshots.rs:144`): `logs-640x400.png` weicht mit 2.048 % der Pixel aus (Limit 1 %), Baseline/Bild `launcher/tests/snapshots/logs-640x400.png`; vorbestehend. `home`, `settings`, `setup-error` bei 0.0000 %.

Keine Snapshot-Baseline abgeschwaecht oder geaendert; fuer beide roten Faelle ist ein separater Baseline-/Layout-Lauf auf `main` noetig (nicht Teil dieses Auftrags).

## Merge-Entscheidung

- `i18n-modul`: **Ja** (Branch-Diff gruen; check rc=0, test i18n 7/7, volle Suite nur vorbestehende rote Faelle ausserhalb des Diffs)
- `registry-suche`: **Ja** (game-Modultests 7/7, lib 93/93, volle Suite nur vorbestehende rote Faelle)
- `report-token-redaktion`: **Ja** (lib 93/93 inklusive Report-Tests, volle Suite nur vorbestehende rote Faelle)

Alle drei Branches auf `origin/main` `c51cf754` per `--no-ff` gemergt und gepusht.
