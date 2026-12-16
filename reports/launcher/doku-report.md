# Doku-Bericht: docs/LAUNCHER.md

Stand 2026-12-16, Branch `launcher-doku`. Auftrag: `docs/LAUNCHER.md` gegen
`main` (`e67f6c38`, Merge launcher-71) nachziehen. Reine Doku-Lane: kein Code
geändert, kein Push, kein Merge nach `main`, kein Tag, keine Assets.
`git merge main` auf `launcher-doku` lief konfliktfrei (Merge-Commit `35ff26ea`);
Branch-Basis ist damit `e67f6c38`.

## Ergebnis

- `docs/LAUNCHER.md` auf 368 Zeilen erweitert und auf den Stand `e67f6c38`
  gebracht.
- `launcher/src/services/mod.rs:1-18` exportiert jetzt 18 Module: `pipeline`
  und `videos` sind mit Aufgabe, Beleg und Phasenbericht
  (`reports/launcher/phase63-report.md`, `reports/launcher/phase71-report.md`)
  ergänzt.
- Screens: alle zehn `Page`-Varianten aus `launcher/src/app.rs:9-36` sind
  gelistet; neue Builder/Abschnitte für Upscaler (launcher-63) und Extras/4K-
  Videos (launcher-71) beschrieben. `Stage` hat sechs Zustände inkl.
  `aborted` (`launcher/src/app.rs:103-159`).
- Alle `datei:zeile`-Fundstellen in `docs/LAUNCHER.md` und diesem Bericht
  gegen `main` geprüft (Datei vorhanden, Zeilenbereich gültig; Fundstellen in
  geänderten Dateien `app.rs`, `main.rs`, `screens.rs`, `components.rs`,
  `install.rs`, `state.rs`, `mod.rs`, `pipeline.rs`, `videos.rs` zusätzlich
  inhaltlich abgeglichen und korrigiert).
- Keine Code-Datei geändert. Fremde Arbeitsbaum-Änderungen
  (`scripts/setup_build_env.sh` modified, `opencode.json` und `run/` untracked)
  wurden nicht angefasst und nicht committet. Das fehlende `LICENSES/` im
  Sparse-Worktree wurde lokal per `git sparse-checkout add LICENSES`
  materialisiert; am Branch-Diff ändert das nichts.

## Abschnittsliste in `docs/LAUNCHER.md`

| Abschnitt | Zeilen | Belegstellen (Auswahl) |
| --- | --- | --- |
| Zweck | 9-24 | `launcher/Cargo.toml:1-6`, `launcher/src/lib.rs:1-4`, `launcher/src/services/components.rs:1-2`, `docs/LAUNCHER_PLAN.md:7-26` |
| Architektur und Datenfluss | 25-57 | `launcher/src/main.rs:12-16`, `launcher/src/main.rs:40-46`, `launcher/src/main.rs:72-153`, `launcher/src/app.rs:1123-1185`, `launcher/src/services/mod.rs:1-18`, `launcher/src/services/install.rs:435-444`, `launcher/src/services/pipeline.rs:871-884` |
| Screens | 58-101 | `launcher/src/app.rs:9-36`, `launcher/src/app.rs:56-100`, `launcher/src/app.rs:103-159`, `launcher/src/screens.rs:268-279`, `launcher/src/screens.rs:690-767`, `launcher/src/screens.rs:1342-1729`, `launcher/src/screens.rs:1760-2066`, `launcher/src/screens.rs:2068-2147` |
| Module | 102-126 | `launcher/src/services/mod.rs:1-18`, je Modul Quelldatei und Phasenbericht; neu `launcher/src/services/pipeline.rs:1-3`, `launcher/src/services/videos.rs:1-6`, `reports/launcher/phase63-report.md:7-14`, `reports/launcher/phase71-report.md:10-35` |
| State und Pfade | 127-175 | `launcher/src/services/state.rs:8-21`, `:52-87`, `:126-191`, `:231-260`, `:264-381`, `launcher/src/app.rs:1045-1076`, `launcher/src/app.rs:1038-1043`, `launcher/src/app.rs:1173-1184`, `launcher/src/services/engine.rs:107-232`, `launcher/src/bin/update_helper.rs:3-18` |
| On-Demand-Komponenten | 176-215 | `launcher/src/services/components.rs:12-92`, `:126-284`, `:305-320`, `:322-328`, `:330-358`, `:385-458`, `:595-714`, `setup_wizard/pipeline_components.json:1-10`, `reports/launcher/phase61-report.md:10-48`, `docs/LAUNCHER_PLAN.md:484` |
| Bauen und Testen über `launcher/cargo.sh` | 216-260 | `launcher/cargo.sh:2-27`, `launcher/src/main.rs:155-227`, `reports/launcher/build-lock.md:3-27`, `reports/launcher/phase55-report.md:81-100`, `reports/launcher/phase71-report.md:137-153` |
| Rune-Pin und Plattform-Spike | 261-307 | `launcher/RUNE_REV:1`, `launcher/Cargo.toml:12-20`, `launcher/rust-toolchain.toml:1-3`, `reports/launcher/phase0-rune-spike.md:3-40`, `launcher/src/platform/mod.rs:1-66`, `launcher/src/bin/update_helper.rs:75-95` |
| Grenzen und Nicht-Ziele | 308-368 | `docs/LAUNCHER_PLAN.md:149-156`, `:481`, `reports/launcher/phase4-pruef.md:36-49`, `reports/launcher/phase4-hd-settings.md:5-18`, `reports/launcher/phase4-hd-tab.md:5-24`, `reports/launcher/phase51-report.md:82-93`, `reports/launcher/phase52-report.md:100-105`, `reports/launcher/phase53-report.md:88-95`, `reports/launcher/phase54-report.md:114-124`, `reports/launcher/phase55-report.md:25-48`, `:95-112`, `reports/launcher/phase63-report.md:18`, `reports/launcher/phase71-report.md:127-133` |

Hinweis: Kurzformen wie `reports/launcher/phase4-hd-settings.md:5-18` in der Tabelle oben
beziehen sich auf `reports/launcher/`; die vollständigen Pfade stehen in
`docs/LAUNCHER.md`.

## Bau- und Testnachweis (Builder)

- `launcher/cargo.sh check`: Exit 0.
- `launcher/cargo.sh test`: Exit 0, 243 bestandene Tests, 0 fehlgeschlagen
  (82 Lib-Unit-Tests, 93 Bin-Unit-Tests, 5 `catalog_freshness`,
  4 `engine_rollback`, 3 `engine_versions`, 6 `pipeline_components`,
  4 `smoke`, 1 `snapshots`, 11 `update_apply`, 8 `update_check`,
  6 `update_rollback`, 8 `upscaler`, 4 `version_catalog`, 1 `versions_sicht`,
  7 `videos`; 0 Tests in `update_helper`).
- Erster `launcher/cargo.sh test`-Lauf scheiterte an
  `theme::tests::fonts_load_and_have_licenses`, weil `LICENSES/` im
  Sparse-Worktree fehlte; nach `git sparse-checkout add LICENSES` bestanden die
  Unit-Tests. Headless-Smoke-/Snapshot-Tests brauchen eine Vulkan-ICD; mit der
  vorhandenen SwiftShader-ICD per `VK_ICD_FILENAMES` und `LD_LIBRARY_PATH`
  liefen sie grün (`reports/launcher/phase71-report.md:137-153`).

## Erfolgskriterium

- `docs/LAUNCHER.md` nennt 18 Module (inkl. `pipeline`, `videos`) aus
  `launcher/src/services/mod.rs:1-18` und zehn `Page`-Varianten
  (`launcher/src/app.rs:9-36`).
- Keine veraltete Belegstelle: alle `datei:zeile`-Fundstellen wurden gegen
  `main` geprüft; 0 Fundstellen ohne Beleg, 0 erfundene Funktionen.
- `launcher/cargo.sh check` und `launcher/cargo.sh test`: je Exit 0.
- `git diff --stat main...launcher-doku` nennt nur `docs/LAUNCHER.md` und
  `reports/launcher/doku-report.md`; 0 Code-Dateien.

## Offene Punkte

- Task 8.2 umfasst laut Plan auch `README.md`, `docs/RELEASE-PROCESS.md`,
  `docs/ASSET_PIPELINE.md` und `docs/BUILD_MATRIX.md`
  (`docs/LAUNCHER_PLAN.md:432-434`); diese Lane ändert nur die
  Launcher-Doku.
- Interaktive GUI-Klickpfade (Engine, Upscaler mit echter Bridge, Extras mit
  echtem archive.org) bleiben ungemessen; belegt sind Service-, Fixture-,
  Headless- und Elementbaumtests (`reports/launcher/phase63-report.md:18`,
  `reports/launcher/phase71-report.md:127-133`).
