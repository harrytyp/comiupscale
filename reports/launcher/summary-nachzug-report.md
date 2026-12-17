# Nachzug `reports/launcher/summary.md` auf `origin/main` `ef780e5e`

Stand: 2026-12-17. Rolle: coder. Branch `summary-nachzug` von `origin/main`
`ef780e5e`. Kein Build, kein `cargo check`/`cargo test`/`cargo run`, keine
Emulation, keine Messung in diesem Lauf.

Kopf-Score auf `21:06Z` nachgezogen; die drei Zahlen bleiben unveraendert:
12 offene Issues, 982 HD-Objekte, 0 Luecken (0 fehlende State-Dateien).

Geaendert wurden nur `reports/launcher/summary.md` und dieser Bericht. Alte
Belege in den geaenderten Zeilen sind erhalten; neue Belege sind angehaengt.
`reports/launcher/acceptance.md`, `docs/LAUNCHER.md`, Quelltext, Tests,
Snapshots und Assets blieben unberuehrt.

## Geaenderte Zeilen mit Commit-Beleg

| Zeile in `summary.md` | Aenderung | Status | Neue Commits (Hash) und Belege |
| --- | --- | --- | --- |
| Kopf `Stand`/`Score-Zahlen` | Basis `ef780e5e`, Score `21:06Z`, 12 / 982 / 0 | unveraendert | `ef780e5e`, `d2ba846a`; `reports/launcher/hd-path-ini-report.md:1` |
| Fluessigkeit / Layout | Extras-Scroll-Fix ergaenzt | `belegt` (bereits) | `ea50ee5a` (`f49b32b6`); `launcher/src/screens.rs:2837,2904`, `launcher/src/main.rs:506`, `reports/launcher/extras-layout-report.md:15` |
| Sprachfaehigkeit | i18n-Modul/Kataloge/Locale belegt | `nicht gemessen` -> `offen` | `2396e668` (Merge `33273a95`, Pruefung `cbf59446`); `launcher/src/i18n.rs:10,21,37,54,223,250,263`, `launcher/src/lib.rs:3`, `launcher/tests/i18n.rs:6,17,35,41,87` (7/7), `reports/launcher/i18n-modul-report.md:13` |
| Screen 2 Setup | Spielordner-Pruefung und Shop-Links ergaenzt | `offen` | `ce9479aa` (Merge `6345e74f`); `launcher/src/screens.rs:795-915`, `launcher/src/app.rs:1799,1808,1816`, `launcher/src/platform/mod.rs:69`, `launcher/tests/setup_spielordner.rs:71,99,124,194`, `reports/launcher/setup-spielordner-report.md:12` |
| Screen 4 Packs | HD-Pack-Werte und Reparaturknopf ergaenzt | `offen` | `9030a8fe` (Merge `3288e367`); `launcher/src/app.rs:1962,1987,2014`, `launcher/src/screens.rs:1303,1320-1325`, `launcher/tests/packs_state.rs:108,138,160`, `reports/launcher/packs-state-report.md:5`; `d207c437` (Merge `f04b12d6`); `launcher/src/screens.rs:1377`, `launcher/src/app.rs:1128,1199,1237`, `launcher/tests/repair_button.rs:195,234,309` (8/8), `reports/launcher/packs-repair-knopf-report.md:23` |
| Screen 6b Logs/Bug-Report | Log-Vorschau-Dienst und Logs-UI ergaenzt | `offen` | `af9ece63` (Merge `dbbd3919`); `launcher/src/services/logpreview.rs:9,16,27`, `launcher/tests/log_preview.rs:25,52,76,99` (4/4), `reports/launcher/log-vorschau-report.md:13`; `9a0ef816` (Merge `87caacd8`, Testanpassung `cc3d2e25`); `launcher/src/screens.rs:667,637,674-734,1485,1551`, `launcher/src/app.rs:997,1009,2447`, `launcher/tests/logs_vorschau_ui.rs:115,187,241` (3/3), `reports/launcher/logs-vorschau-ui-report.md:15,94` |
| Screen 7 Einstellungen | Settings-Werte/Layout und i18n-Modul ergaenzt | `offen` | `4b0ada34` (Merge `1fc163fa`, Layout `521d52cf`); `launcher/src/app.rs:1884,1902,1931,1937`, `launcher/src/screens.rs:1200,1217-1224,1235`, `launcher/tests/settings_state.rs:105,139,177` (3/3), `reports/launcher/settings-state-report.md:5,53`; `2396e668` (Merge `33273a95`); `launcher/src/i18n.rs:10,21,37,250`, `launcher/src/lib.rs:3`, `launcher/tests/i18n.rs:6,41,87`, `reports/launcher/i18n-modul-report.md:13` |
| Screen 9 Update-Dialog | Notes-Handler und Rollback-Knopf ergaenzt | `offen` | `b580c9a8` (Merge `f56398eb`); `launcher/src/screens.rs:2969,3006`, `launcher/src/app.rs:2283,2317,2340,2349`, `launcher/tests/update_button.rs:424,458,545,617`, `reports/launcher/update-knoepfe-report.md:29` |
| Registry-Erkennung | Registry-Parser und Fixture-Tests ergaenzt | `nicht gemessen` -> `offen` | `6ef27d69` (Merge `6e6ca6a9`, Pruefung `cbf59446`: services::game 7/7); `launcher/src/services/game.rs:88,105,139,324,343,360`, `reports/launcher/registry-suche-report.md:11,52` |
| Fehlt das Spiel / Steam-GOG-Link | Setup-Karte und Links ergaenzt | `offen` | `ce9479aa` (Merge `6345e74f`); `launcher/src/screens.rs:771,773,795-915`, `launcher/src/app.rs:1799,1808,1816`, `launcher/src/platform/mod.rs:69,81`, `launcher/tests/setup_spielordner.rs:71,99,124,194`, `reports/launcher/setup-spielordner-report.md:12,34` |
| Schreibtest vor Installationsbeginn | Preflight-Schreibtest belegt | `nicht gemessen` -> `belegt` | `5d4162c3` (Merge `1c09bd4d`, Fix `2bd0cdde`); `launcher/src/services/install.rs:106,157,172,561,564`, `launcher/tests/install_preflight.rs:63,90,109` (3/3, services::install 12/12), `reports/launcher/install-preflight-report.md:5,35` |
| Spielpfad/HD-Pfad aus `scummvm.ini` | `resolve_hd_target` ergaenzt | `offen` | `d2ba846a` (Merge `ef780e5e`); `launcher/src/services/install.rs:136,560,561,1529,1559,1587`, `reports/launcher/hd-path-ini-report.md:16,32` |
| Plattenplatzpruefung beim Download | `check_space` belegt | `nicht gemessen` -> `belegt` | `672f80a3` (Merge `833a2a40`); `launcher/src/services/download.rs:192,229`, `launcher/tests/download_space.rs:19,46` (2/2, services::download 6/6), `reports/launcher/download-space-report.md:17,45` |
| Sicheres Entpacken | Windows-reservierte Namen ergaenzt | `belegt` (bereits) | `8e939728` (Merge `e027e4cf`); `launcher/src/services/archive.rs:28,38,474,501` (5/5), `reports/launcher/archive-reserved-report.md:17,37` |
| Reparatur | `repair_all` und Packs-Reparaturknopf ergaenzt | `offen` | `e7da6daf` (Merge `4c31b8de`); `launcher/src/services/components.rs:461,471`, `launcher/tests/component_repair.rs:168,222,254` (3/3), `reports/launcher/components-repair-report.md:26,66`; `d207c437` (Merge `f04b12d6`); `launcher/src/screens.rs:1377`, `launcher/src/app.rs:1128,1199,1237`, `launcher/tests/repair_button.rs:195,234,309` (8/8), `reports/launcher/packs-repair-knopf-report.md:23,84` |
| Vorflug | Plattform-Check und Express-Hinweis ergaenzt | `offen` | `d96d1145` (Merge `c51cf754`); `launcher/src/services/pipeline.rs:641,677,681,685,695,702,798`, `launcher/tests/upscaler.rs:353,409,444`, `reports/launcher/vorflug-os-arch-report.md:12,24` |
| Logs lesbar | Log-Vorschau-Dienst und Logs-UI ergaenzt | `offen` | `af9ece63` (Merge `dbbd3919`); `launcher/src/services/logpreview.rs:27`, `launcher/tests/log_preview.rs:25,52,76,99` (4/4), `reports/launcher/log-vorschau-report.md:13,64`; `9a0ef816` (Merge `87caacd8`); `launcher/src/screens.rs:667`, `launcher/src/app.rs:997,1009,2447`, `launcher/tests/logs_vorschau_ui.rs:115,187,241` (3/3), `reports/launcher/logs-vorschau-ui-report.md:15,94` |
| Bug-Report | Token-Redaktion ergaenzt | `offen` | `3c2a1d0d` (Merge `a018f016`, Pruefung `cbf59446`: lib 93/93); `launcher/src/services/report.rs:154,276,750,779`, `reports/launcher/token-redaktion-report.md:12,31` |
| Hilfe/Info | Hilfe/Info-Karte belegt | `nicht gemessen` -> `belegt` | `b3d55578` (Merge `217b909c`, Build-Lauf 20261217-201338); `launcher/src/screens.rs:2707,2730,2740,2745,2750,2755,2852,2914`, `launcher/tests/hilfe_info.rs:65,71,88`, `reports/launcher/hilfe-info-report.md:10,26`; `f49b32b6` (Merge `ea50ee5a`); `launcher/src/screens.rs:2837,2904`, `launcher/src/main.rs:506`, `reports/launcher/extras-layout-report.md:15` |
| Update-Pruefung | Notes-/Rollback-Verdrahtung ergaenzt | `belegt` (bereits) | `b580c9a8` (Merge `f56398eb`); `launcher/src/screens.rs:2969,3006`, `launcher/src/app.rs:2317,2340`, `launcher/tests/update_button.rs:424,458,545,617`, `reports/launcher/update-knoepfe-report.md:29` |
| Self-Update-Paketvalidierung | Archivnamen und Staging-Validierung ergaenzt | bleibt `nicht gemessen` | `8e939728` (Merge `e027e4cf`); `launcher/src/services/archive.rs:28,38,474,501`, `reports/launcher/archive-reserved-report.md:17,37`; `0824da0b` (Merge `0a1c7031`, Coder ohne Builder-Lauf); `launcher/src/services/updater.rs:1105,1115,1148,1461`, `launcher/tests/update_apply.rs:727,762,795`, `reports/launcher/updater-paketvalidierung-report.md:19,61` |
| Engine-Build-Katalog | Generator/Workflow fuer `engine_versions.json` ergaenzt | `belegt` (bereits) | `c284f5d7` (Merge `6484aa48`, Fix `27446085`, Build-Lauf 20261217-195354); `scripts/generate_release_catalog.py:47,300,370`, `.github/workflows/release.yml:212-219,227-228,255`, `tests/test_release_catalog.py:226,245,335`, `reports/launcher/enginekatalog-report.md:26,83` |
| Rollback | Rollback-Knopf am Update-Screen ergaenzt | `belegt` (bereits) | `b580c9a8` (Merge `f56398eb`); `launcher/src/screens.rs:3006`, `launcher/src/app.rs:2283,2340,2349`, `launcher/src/services/updater.rs:2008,2427`, `launcher/tests/update_button.rs:424,458,545,617`, `reports/launcher/update-knoepfe-report.md:29,109` |
| Rune Unit/Integration (116) | Build-Pruefung drei Branches ergaenzt | `belegt` (bereits) | `cbf59446`; `reports/launcher/pruefung-3branches-report.md:15-28,36-39` (check rc=0, lib 93/93, 382 passed/2 failed vorbestehend) |
| Rune Headless-UI-Tests (117) | Settings-Snapshot-Baseline ergaenzt | `belegt` (bereits) | `5ef937b1` (`c58b3de2`, Build-Lauf 20261217-194621); `launcher/tests/snapshots.rs:146,155`, `reports/launcher/build-settings-snapshot-report.md:40,66,89` (Settings 0,0000 %, Logs 2,048 % offen) |
| Vertrags-Tests Launcher/Python (118) | Builder-Lauf/Exit-Code ergaenzt | `offen` -> `belegt` | `cbf59446`; `reports/launcher/pruefung-3branches-report.md:19-28,30,43` (8 Tests, rc=0; `pyfiglet`-Hinweis) |
| Sammlung Offene Punkte | Self-Update-/Screens-/Statusmodell-/ScummVM-Bullets aktualisiert | Text | Hashes `0824da0b`, `b580c9a8`, `9030a8fe`, `d207c437`, `4b0ada34`, `9a0ef816`, `b3d55578`, `ce9479aa`, `1c09bd4d`, `833a2a40`, `4c31b8de`/`f04b12d6`; Belege `launcher/src/services/updater.rs:1148`, `launcher/src/screens.rs:1303,3006`, `reports/launcher/hilfe-info-report.md:10`, `launcher/src/services/install.rs:172`, `launcher/src/services/download.rs:192`, `launcher/src/services/components.rs:471` |

## Bewusst nicht auf `belegt` gehoben

- **Spielpfad/HD-Pfad aus `scummvm.ini`** (`d2ba846a`, Merge `ef780e5e`):
  Merge nennt nur "Pruefung 20261217-210831"; der Bericht sagt ausdruecklich,
  dass kein Build/Test in der Coder-Lane lief und der Builder die
  `install`-Tests ausfuehren muss. Bleibt `offen`; zusaetzlich bleibt die
  UI-Auswahl des Installationsziels offen (`reports/launcher/hd-path-ini-report.md:44`).
- **Vorflug OS/Architektur** (`d96d1145`, Merge `c51cf754`): nur "Pruefung"
  belegt, kein Builder-Lauf im Bericht (`reports/launcher/vorflug-os-arch-report.md:24`);
  ausserdem ist die tatsaechliche Express-Umschaltung im UI nicht Teil des
  Auftrags. Bleibt `offen`.
- **Setup-Spielordner** (`ce9479aa`, Merge `6345e74f`): Merge nennt nur
  "Pruefung 20261217-205720"; der Bericht verlangt Builder-Lauf
  `cargo test --test setup_spielordner` und den leeren Baum-Dump
  (`reports/launcher/setup-spielordner-report.md:43-46`). Screen 2 und
  "Fehlt das Spiel" bleiben `offen`.
- **Self-Update-Paketvalidierung / Staging** (`0824da0b`, Merge `0a1c7031`):
  Merge nennt nur "Pruefung 20261217-205850"; der Bericht sagt "Kein Build,
  kein Testlauf" und erwartet `update_apply` mit 14 Faellen
  (`reports/launcher/updater-paketvalidierung-report.md:3,61`). Die Zeile
  bleibt `nicht gemessen`, obwohl die Archivnamen-Pruefung aus `8e939728`
  (`e027e4cf`) mit Build-Lauf belegt ist.
- **Extras-Layout** (`f49b32b6`, Merge `ea50ee5a`): nur "Pruefung", kein
  Builder-Lauf; die Zeile Fluessigkeit war bereits `belegt`, der
  Layouttest fuer `extras` steht laut Bericht noch aus
  (`reports/launcher/extras-layout-report.md:33-41`).
- **i18n-Modul** (`2396e668`): Builder-Pruefung `i18n` 7/7 ist in `cbf59446`
  belegt, aber die Verdrahtung in Screens/Titel/Knopftexte und die Persistenz
  der manuellen Sprachwahl fehlen (`reports/launcher/i18n-modul-report.md:54-56`).
  Die Zeile bleibt `offen`.
- **Registry-Suche** (`6ef27d69`): Build-Pruefung `services::game` 7/7 ist
  belegt, aber die echte Windows-Registry-Messung fehlt
  (`reports/launcher/registry-suche-report.md:65-69`). Die Zeile bleibt `offen`.
- **Reparatur** (`e7da6daf`, `d207c437`): Build-Laeufe und Tests sind belegt,
  aber das Produktionsmanifest ist unvollstaendig (Knopf meldet Fehler und
  laedt nichts) und Sichtpruefung/E2E stehen aus
  (`reports/launcher/packs-repair-knopf-report.md:93-101`). Die Zeile bleibt
  `offen`.
- **Screen 4, Screen 6b, Screen 7, Screen 9, Logs, Bug-Report**: Teilbelege
  und Builder-Laeufe sind ergaenzt, aber verbleibende Punkte (Produktions-
  manifest, Log-Buttons/Suche, Sprach-/Theme-Verdrahtung, Browser-/Netz-Klick,
  automatische Log-Pfadermittlung, E2E) halten die Zeilen `offen`.

## Weitere nicht angefasste Zeilen

- Kein Commit aus `1d25c448..origin/main` ueberholt die Belege zu 60 Hz,
  Touch-/Tastatur-Mindestgroessen, Ordnerauswahl, Basis-Bausteine,
  Einzelasset-Ansicht, Musik-Download-Link, Quest-/Release-/CI-Fenstern und
  ScummVM-Tab-Details; diese blieben unveraendert.
- `Hilfe/Info` wurde wegen des Merge-Markers "Build-Lauf 20261217-201338"
  (`217b909c`) auf `belegt` gehoben; der Branch-Bericht selbst nennt vor dem
  Lauf noch "Build und Tests stehen aus" (`reports/launcher/hilfe-info-report.md:34-36`).
  Der Layouttest fuer den nachfolgenden Extras-Scroll-Fix `f49b32b6` ist
  ausdruecklich offen vermerkt.

## Korrektur: Nachzug auf `origin/main` `7b9bac2d` (`34356781`)

Branch `summary-nachzug` wurde auf `7b9bac2d` (Merge `i18n-verdrahtung`
`34356781`) nachgezogen. Zwei i18n-Aussagen des Stands `ef780e5e` waren gegen
`main` ueberholt und wurden korrigiert:

| Zeile in `summary.md` | Aenderung | Belege |
| --- | --- | --- |
| Sprachfaehigkeit | Seitentitel/Navigation ueber i18n verdrahtet und `language` im StateDoc; offen bleiben Persistenz der manuellen Sprachwahl und Knopftexte/weitere Texte | `Commit 34356781` (Merge `7b9bac2d`); `launcher/src/screens.rs:1498,1678,1940,2377,2868,3037`, `launcher/src/app.rs:104,2620,2718`, `launcher/src/services/state.rs:22,43,70,113,157,426`, `launcher/tests/i18n.rs`, `reports/launcher/i18n-verdrahtung-report.md:17-66` |
| Screen 7 Einstellungen | Settings-Titel, `settings-language`-Zeile und Navigation ueber i18n sowie `language` im StateDoc; offen bleiben Theme-Helligkeit, Persistenz der manuellen Sprachwahl und Knopftexte | `Commit 34356781` (Merge `7b9bac2d`); `launcher/src/app.rs:104,1906,2620,2718`, `launcher/src/screens.rs:1214,1227,1498,1678,1940,2377,2868,3037`, `launcher/src/services/state.rs:22,43,70,113,157,426`, `reports/launcher/i18n-verdrahtung-report.md:54-66` |
| Sammlung Offene Punkte | `i18n-Screen-Verdrahtung` durch `Persistenz der manuellen Sprachwahl/Knopftexte` ersetzt | `34356781` |

Laut `reports/launcher/i18n-verdrahtung-report.md:76-90` fehlen die
Sprachwahl-Knoepfe/Schreibweg und die uebrigen Texte (Subtitles, Buttons,
Status, Logs); `Language::from_env` bleibt ungenutzt.
