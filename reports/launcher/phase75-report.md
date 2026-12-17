# COMI Launcher Phase 7.5: Android-vorbereitete Trennung (Faehigkeitenmatrix)

Stand 2026-12-17, Branch `launcher-75` auf lokalem `main` (`b0a6cc2f`).
Auftrag Task 7.5 aus `docs/LAUNCHER_PLAN.md:421-424`. Kein Android-Build, keine
Score-Aenderung, keine Builds oder Tests durch den Coder.

## Umsetzung

- `launcher/src/services/platform_caps.rs` (neu):
  - `Platform` (`:9`) mit `Desktop` (Default, `:12`) und `Android` (`:13`),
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

`./launcher/cargo.sh test` muss Exit 0 liefern, 249 bestehende plus neue Tests
bestanden, 0 fehlgeschlagen. Die drei neuen Testfunktionen liegen im Modul
`platform_caps` und laufen in Lib- und Bin-Target (erwartet 255 gesamt). Der
Android-Test prueft genau vier verbotene Faehigkeiten `false`, der Desktop-Test
alle vier `true`.

## Was der Builder pruefen muss

1. `./launcher/cargo.sh test` (erwartet Exit 0, 255 bestanden, 0 fehlgeschlagen).
2. Gegenpruefung Desktop: bestehende Navigation/Screen-Tests (inkl.
   `main.rs`-Layouttest ueber `Page::ALL` und Smoke/Snapshots) bleiben gruen.
3. Gegenpruefung Diff: `services/mod.rs` nur neue Modulzeile; `app.rs` nur
   Import/Seitenliste/Navigation; `screens.rs` nur Ausblendung; keine Aenderung
   an `build.rs`, `music.rs`, `pipeline.rs`, `updater.rs`, `state.rs`,
   `main.rs`, `scummvm/`, `build/`, `tools/`, `Cargo.toml`/`Cargo.lock` oder
   fremden Dateien. Kein Push/Merge/Tag.
