# Doku-Bericht: docs/LAUNCHER.md

Stand 2026-12-16, Branch `launcher-doku` von lokalem `main` (`8900ebca`, Merge
Phase 5.5). Auftrag: `docs/LAUNCHER.md` als Betriebs- und Architektur-Doku
anlegen. Reine Doku-Lane: keine Builds, keine Tests ausgeführt, kein Code
geändert, kein Push, kein Merge, kein Tag.

## Ergebnis

- `docs/LAUNCHER.md` neu angelegt (303 Zeilen, deutsch).
- Belege stammen aus `launcher/src/`, `launcher/Cargo.toml`, `launcher/RUNE_REV`,
  `launcher/rust-toolchain.toml`, `launcher/cargo.sh`, `docs/LAUNCHER_PLAN.md`
  und `reports/launcher/*.md`.
- Keine Code-Datei geändert. Fremde Arbeitsbaum-Änderungen
  (`scripts/setup_build_env.sh` modified, `opencode.json` und `run/` untracked)
  wurden nicht angefasst.

## Abschnittsliste in `docs/LAUNCHER.md`

| Abschnitt | Zeilen | Belegstellen (Auswahl) |
| --- | --- | --- |
| Zweck | 9-23 | `launcher/Cargo.toml:1-6`, `launcher/src/lib.rs:1-4`, `launcher/src/services/components.rs:1-2`, `docs/LAUNCHER_PLAN.md:7-26` |
| Architektur und Datenfluss | 25-49 | `launcher/src/main.rs:12-16`, `launcher/src/main.rs:40-46`, `launcher/src/main.rs:72-153`, `launcher/src/app.rs:441-503`, `launcher/src/services/mod.rs:1-16`, `launcher/src/services/install.rs:425-435` |
| Screens | 51-80 | `launcher/src/app.rs:9-35`, `launcher/src/app.rs:37-99`, `launcher/src/app.rs:103-133`, `launcher/src/screens.rs:33-275`, `launcher/src/screens.rs:301-390`, `launcher/src/screens.rs:673-751`, `launcher/src/screens.rs:753-856`, `launcher/src/screens.rs:858-1005`, `launcher/src/screens.rs:1007-1289` |
| Module | 82-103 | `launcher/src/services/mod.rs:1-16` plus je Modul Quelldatei und Phasenbericht (u. a. `reports/launcher/phase2-services.md:8-21`, `phase2-archive.md:8-21`, `phase2-download.md:8-20`, `phase2-patch.md:12-56`, `phase2-components.md:12-20`) |
| State und Pfade | 105-145 | `launcher/src/services/state.rs:8-25`, `:125-185`, `launcher/src/app.rs:376-406`, `launcher/src/services/catalog.rs:57`, `launcher/src/services/engine_versions.rs:67`, `launcher/src/services/engine.rs:107-232`, `launcher/src/services/updater.rs:1073-1074`, `:1577`, `launcher/src/bin/update_helper.rs:3-18` |
| On-Demand-Komponenten | 147-174 | `launcher/src/services/components.rs:10-144`, `:146`, `:176`, `:201`, `:272`, `reports/launcher/phase2-components.md:12-36`, `docs/LAUNCHER_PLAN.md:488` |
| Bauen und Testen über `launcher/cargo.sh` | 176-209 | `launcher/cargo.sh:2-27`, `launcher/src/main.rs:155-227`, `reports/launcher/build-lock.md:3-37`, `reports/launcher/phase55-report.md:81-100`, `reports/launcher/phase54-report.md:55-68` |
| Rune-Pin und Plattform-Spike | 211-256 | `launcher/RUNE_REV:1`, `launcher/Cargo.toml:12-20`, `launcher/rust-toolchain.toml:1-3`, `reports/launcher/phase0-rune-spike.md:3-40`, `launcher/src/platform/mod.rs:1-66`, `launcher/src/bin/update_helper.rs:75-95` |
| Grenzen und Nicht-Ziele | 258-303 | `docs/LAUNCHER_PLAN.md:149-156`, `:481`, `reports/launcher/phase4-pruef.md:36-49`, `phase4-hd-settings.md:5-18`, `phase4-hd-tab.md:5-24`, `phase51-report.md:82-93`, `phase52-report.md:100-105`, `phase53-report.md:88-95`, `phase54-report.md:114-124`, `phase55-report.md:25-48`, `:95-112` |

## Erfolgskriterium

- `docs/LAUNCHER.md` existiert und enthält alle geforderten Abschnitte: Zweck,
  Architektur und Datenfluss, Screens (alle 10 `Page`-Varianten), Module (alle 17
  aus `services/mod.rs`), State und Pfade, On-Demand-Komponenten, Bauen und
  Testen über `launcher/cargo.sh`, Rune-Pin und Unterabschnitt Plattform-Spike,
  Grenzen/Nicht-Ziele.
- Jede Aussage in `docs/LAUNCHER.md` trägt mindestens eine Belegstelle
  (`datei:zeile` oder Berichtspfad); Funktionen und Pfade wurden nicht
  erfunden, sondern aus Quelltext und Phasenberichten übernommen.
- Geänderte/neue Dateien dieser Lane: nur `docs/LAUNCHER.md` und
  `reports/launcher/doku-report.md`; 0 Code-Dateien.

## Vom Builder zu prüfen

Da die Rolle Coder keine Builds oder Testläufe ausführt, bleibt offen:

1. `git show --stat HEAD` zeigt nur `docs/LAUNCHER.md` und
   `reports/launcher/doku-report.md`.
2. Optional Stichproben gegen den Quellstand: `./launcher/cargo.sh check`,
   `./launcher/cargo.sh test --bin comi-hd-launcher`,
   `./launcher/cargo.sh run -- --selftest` (erwartet Exit 0 laut
   `reports/launcher/phase55-report.md:81-93`,
   `reports/launcher/build-lock.md:37`).
3. Headless-Beleg bei Bedarf:
   `./launcher/cargo.sh run -- --headless --page engine --state success --size 640x400 --out /tmp/launcher-doku-engine.png`
   (Vulkan-ICD nötig; siehe `launcher/cargo.sh:18`).
