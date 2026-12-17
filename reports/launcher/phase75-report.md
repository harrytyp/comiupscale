# COMI Launcher Phase 7.5: Android-vorbereitete Trennung (Faehigkeitenmatrix)

Stand 2026-12-17, Branch `launcher-75` auf lokalem `main` (`b0a6cc2f`).
Auftrag Task 7.5 aus `docs/LAUNCHER_PLAN.md:421-424`. Kein Android-Build, keine
Score-Aenderung, keine Builds oder Tests durch den Coder.

## Umsetzung

- `launcher/src/services/platform_caps.rs` (neu):
  - `Platform` (`:9`) mit `Desktop` (Default, `:11`) und `Android` (`:12`),
    `host()` (`:16`) waehlt per `cfg!(target_os = "android")`, sonst Desktop;
    `id()` liefert `desktop`/`android`.
  - `Capabilities` (`:40`) mit den vier Feldern `full_upscaler`, `self_build`,
    `local_videos`, `music_conversion`. `Platform::capabilities()` (`:31`)
    liefert auf Desktop alle vier `true` (`Capabilities::desktop`), auf
    Android alle vier `false` (`Capabilities::android`). Die Kernservices
    (Installation, Packs, Katalog, Engine, Update, State) bleiben unveraendert
    UI-nah ohne Desktop-API und werden von der Matrix nicht eingeschraenkt.
  - Unit-Tests im Modul (`#[cfg(test)]`): Default ist Desktop (`:72`),
    Desktop alle Faehigkeiten `true` (`:79`), Android genau die vier
    verbotenen Faehigkeiten `false` (`:89`).
- `launcher/src/services/mod.rs:17`: `pub mod platform_caps;` alphabetisch
  nach `pipeline`; sonst nichts umformatiert.
- `launcher/src/app.rs`: `Page::available_on` (`:39`) sperrt `Upscaler` ueber
  `full_upscaler` und `Extras` ueber `local_videos || music_conversion`;
  `Page::all_for` (`:48`) filtert die Seitenliste. `nav_row_for` (`:1319`)
  nutzt `Page::all_for(platform)` (`:1326`), `nav_row` delegiert mit
  `Platform::host()`. Auf Desktop bleibt die Navigation unveraendert.
  Selbstbau hat in diesem Stand noch keinen eigenen Screen; die Faehigkeit ist
  in der Matrix vorbereitet und auf Android `false`.
- `launcher/src/screens.rs`: `screen_for(platform, ...)` (`:273`) blendet auf
  Android nicht verfuegbare Seiten ueber `Page::available_on` aus und zeigt
  `unavailable_screen` (`:295`) mit Hinweis; fuer Extras wird der vorhandene
  Android-Hinweistext `EXTRAS.disabled` (`:299`) verwendet. `screen` delegiert
  mit `Platform::host()`. Auf Desktop bleibt die Screen-Auswahl unveraendert.

## Tests (Erfolgskriterium)

`./launcher/cargo.sh test` muss Exit 0 liefern, 0 fehlgeschlagen. Die drei
neuen Testfunktionen liegen im Modul `platform_caps` und laufen in Lib- und
Bin-Target (260 bestanden gesamt). Der Android-Test prueft genau vier verbotene
Faehigkeiten `false`, der Desktop-Test alle vier `true`.

## Builder-Pruefung (2026-12-17)

- `./launcher/cargo.sh test`: rc=0; 85 Lib-Unit-Tests, 96 Bin-Unit-Tests,
  0 Tests in `update_helper`, 79 Integrationstests (alle gruen, u. a.
  `tests/smoke.rs` 4/4 und `tests/snapshots.rs` 1/1), 0 Doc-Tests; zusammen
  260 bestanden, 0 fehlgeschlagen (nicht 255: 249 ist ueberholt, tatsaechlich
  wurden 260 Tests ausgefuehrt, die drei neuen `platform_caps`-Tests zaehlen
  in Lib und Bin).
- `./launcher/cargo.sh check`: rc=0.
- C++-Build `flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1`:
  rc=0. Der Slot-Worktree hat kein konfiguriertes `build-x11`; der Build lief
  daher im Haupt-Repo `/opt/data/local/comi-hd-repo/scummvm/fork/build-x11`
  auf `main` (Branch aendert kein C++).
- Umgebungs-Hinweise: Der Sparse-Worktree hatte `LICENSES/` nicht
  ausgecheckt (`theme::tests::fonts_load_and_have_licenses` scheiterte);
  `git sparse-checkout add LICENSES` behob das ohne Einfluss auf den
  Branch-Diff. Headless-Smoke/Snapshot-Tests brauchten die vorhandene
  SwiftShader-ICD per `VK_ICD_FILENAMES` und `LD_LIBRARY_PATH`.
- Gegenpruefung: `Platform::host()` liefert auf Linux Desktop ueber
  `cfg!(target_os = "android")`; `Page::available_on` sperrt `Upscaler` und
  `Extras`; `screen_for` zeigt `unavailable_screen` mit `EXTRAS.disabled` fuer
  Extras; Desktop-Navigation/-Screens bleiben laut Bestandstests gruen.
  Zeilenangaben geprueft; `Desktop`/`Android` auf `:11`/`:12` korrigiert.
- Coder-Commit `031a147c` gegen `b0a6cc2f`: 5 Dateien, +232/-1. Der Branch-Diff
  bleibt auf `launcher/` und `reports/launcher/` beschraenkt, keine
  `Cargo.toml`/`Cargo.lock`-Aenderung, kein neues getenv. Kein Push/Merge/Tag.
