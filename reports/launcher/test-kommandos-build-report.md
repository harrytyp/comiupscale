# Build-Pruefung: Launcher-Testkommandos (Branch test-kommandos, 81812ce3)

## Umgebung
- Worktree: `/opt/data/worktrees/comi-build`, HEAD `81812ce3`.
- Vor Start: `df -m /opt/data` = 319889 MB frei (> 1500 MB), `pgrep -a scummvm` ohne Treffer.
- Bestehende fremde Aenderungen (`scripts/setup_build_env.sh`, `opencode.json`, `run/`) nicht angefasst.

## Diff-Umfang
`git show 81812ce3 --numstat`:
- `launcher/Cargo.toml` +1/-0 (`default-run = "comi-hd-launcher"`)
- `launcher/cargo.sh` +34/-1 (SwiftShader-ICD-Suche, env-Schutz)
- `reports/launcher/test-kommandos-report.md` +52/-0
- Summe: genau 3 Dateien, +87/-1. Keine Aenderung an `launcher/src/`, `launcher/tests/`, `Cargo.lock`, `scummvm/`, `scripts/`, `third_party/`, `psp/`, Assets. Kein neues `getenv`, kein neues `-D`, keine neue Abhaengigkeit.

## Laeufe ohne Env (`env -u VK_ICD_FILENAMES -u LD_LIBRARY_PATH`)
- `./launcher/cargo.sh check`: rc=0 (dev-Profil in 6.41s; nur bestehende Warnungen).
- `./launcher/cargo.sh test --test smoke`: rc=0, 4 passed; 0 failed; 0 ignored (4.04s).
  - `smoke_selftest_tree_and_headless_png`
  - `logs_page_headless_png_and_tree_nodes`
  - `versions_page_headless_png_and_tree_nodes`
  - `engine_page_headless_png_and_tree_nodes`
- `./launcher/cargo.sh run -- --selftest`: rc=0, Ausgabe `selftest ok: page=home elements=34`.

Gefundener ICD ohne Env (per `bash -x`): `/opt/hermes/tools/chromium-1254/chrome-linux64/vk_swiftshader_icd.json`; `LD_LIBRARY_PATH` wird auf `/opt/hermes/tools/chromium-1254/chrome-linux64` gesetzt.

## Env-Schutz
Mit explizit gesetztem `VK_ICD_FILENAMES=/opt/data/.playwright/chromium-1228/chrome-linux64/vk_swiftshader_icd.json`:
- `bash -x ./launcher/cargo.sh check`: Bedingung `[ -z "$VK_ICD_FILENAMES" ]` ist falsch; der gesamte Such-/Exportblock wird uebersprungen. Keine Zuweisung an `VK_ICD_FILENAMES` oder `LD_LIBRARY_PATH` im Trace, rc=0.
- Der gesetzte Wert bleibt also unveraendert.

## Offene Punkte
- Nur die verlangten Kommandos gelaufen; uebrige Testziele und `theme`-Lizenztest wurden nicht ausgefuehrt.
- Keine Aenderung an COMI-/PSP-Metriken; PSP G1 Speicher / G2 Sync / G3 Geometrie bleiben offen.
- Merge-Freigabe: alle Erfolgskriterien erfuellt, rc=0 durchgehend.
