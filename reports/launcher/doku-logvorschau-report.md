# Doku-Nachzug Log-Vorschau (`docs/LAUNCHER.md`)

Stand: 17.12.2026, Basis `origin/main` = `dbbd3919` (Kopf beim Start
nachgezogen). Rolle coder: nur Dokumentation geaendert, kein Build, kein
`cargo test`, kein `cargo run`, keine Emulation, keine Messung.

## Ziel und Ergebnis

`docs/LAUNCHER.md` beschreibt auf `dbbd3919` den neuen Log-Vorschau-Dienst
(`launcher/src/services/logpreview.rs`) und die offene Screen-Verdrahtung. Alle
zuvor genannten `screens.rs`- und `app.rs`-Zeilenangaben wurden gegen
`git show dbbd3919:<datei>` nachgezaehlt und auf den aktuellen Stand korrigiert.
Keine Aussage zu ungemergten Branches (`packs-state`), keine neuen
Test-/Messbehauptungen.

## Neu beschrieben

- Architektur/Dienste: Log-Vorschau als eigener Dienst ergaenzt
  (`logpreview.rs:1-4`) mit `LogState` (`logpreview.rs:9`), `LogView`
  (`logpreview.rs:16`) und `preview_logs` (`logpreview.rs:27`); Quellen aus
  `report::log_sources` (`report.rs:65-75`), Deckel `MAX_LOG_BYTES`
  (`report.rs:15`, 64 KiB), kein ZIP und keine Systeminfo.
- Offene Verdrahtung: `logs()` (`screens.rs:1082`) nutzt den Dienst noch nicht,
  sondern zeigt den statischen `LOGS`-Block (`screens.rs:227-252`) ueber
  `log_window` (`screens.rs:626-657`), Aufrufe `screens.rs:1128` und
  `screens.rs:1194`.
- Modulliste: `logpreview`-Zeile in der Modultabelle ergaenzt; Exportzahl
  21 -> 22 Module und `services/mod.rs:1-21` -> `1-22` korrigiert.
- Grenzen: veraltete Aussage "Log-Buttons sind bewusst no-op-Handler" ersetzt;
  auf main bauen `report-save-button` und `issue-open-button` ZIP-Report bzw.
  Issue-URL (`screens.rs:1097-1103`, `app.rs:980-1027`), die Log-Vorschau bleibt
  offen.

## Korrigierte Zeilenangaben (alt -> neu)

| Datei:Zeile alt | Datei:Zeile neu | Bezug / Abschnitt |
| --- | --- | --- |
| `launcher/src/app.rs:1230-1292` | `launcher/src/app.rs:1923-1985` | `app::view`, Rahmen/Kompakt |
| `launcher/src/app.rs:1319-1360` | `launcher/src/app.rs:2012-2053` | `nav_row_for` |
| `launcher/src/services/mod.rs:1-21` | `launcher/src/services/mod.rs:1-22` | Modulexporte (22 statt 21) |
| `launcher/src/app.rs:11-118` | `launcher/src/app.rs:11-117` | `Page` |
| `launcher/src/screens.rs:269-330` | `launcher/src/screens.rs:269-332` | `screen`/`screen_for`/`unavailable_screen` |
| `launcher/src/screens.rs:741-819` | `launcher/src/screens.rs:866-957` | `home` |
| `launcher/src/screens.rs:1393-1780` | `launcher/src/screens.rs:1631-2052` | Upscaler-Screen (Tabelle und Bullet) |
| `launcher/src/screens.rs:1811-2229` | `launcher/src/screens.rs:2083-2501` | Extras-Screen (Tabelle und Bullet) |
| `launcher/src/screens.rs:1968-2077` | `launcher/src/screens.rs:2240-2348` | `extras_music_card` (Tabelle, Bullet, Musik-Import) |
| `launcher/src/screens.rs:355-441` | `launcher/src/screens.rs:357-443` | `rollback_window` |
| `launcher/src/screens.rs:2231-2311` | `launcher/src/screens.rs:2539-2621` | `update` |
| `launcher/src/screens.rs:841-924` | `launcher/src/screens.rs:1082-1196` | `logs` |
| `launcher/src/screens.rs:1013-1073` | `launcher/src/screens.rs:1285-1345` | `versions` |
| `launcher/src/screens.rs:1263-1338` | `launcher/src/screens.rs:1535-1610` | `engine` |
| `launcher/src/screens.rs:496-527` | `launcher/src/screens.rs:498-539` | `action_button`/`primary_action` |
| `launcher/src/screens.rs:663-739` | `launcher/src/screens.rs:780-864` | `page_screen`/`page_screen_with` |
| `launcher/src/app.rs:205-339` | `launcher/src/app.rs:289-513` | `impl EngineUi` (Screens und Grenzen) |
| `launcher/src/app.rs:909-1001` | `launcher/src/app.rs:1246-1338` | `impl UpscalerUi` |
| `launcher/src/app.rs:388-682` | `launcher/src/app.rs:563-857` | `impl ExtrasUi` |
| `launcher/src/app.rs:1069-1094` | `launcher/src/app.rs:1406-1430` | Extras-Aktionen (Screens und Grenzen) |
| `launcher/src/app.rs:1319-1333` | `launcher/src/app.rs:2012-2022` | ausgeblendete Reiter |
| `launcher/src/app.rs:1152-1184` | `launcher/src/app.rs:1845-1876` | Fenstergroesse/Config |
| `launcher/src/app.rs:1145-1150` | `launcher/src/app.rs:1838-1843` | `load_update_notice` |
| `launcher/src/app.rs:1280-1290` | `launcher/src/app.rs:1973-1983` | Update-Hinweis in `view` |
| `launcher/src/app.rs:382-385` | `launcher/src/app.rs:557-560` | `ExtrasUi`-Musikfelder |
| `launcher/src/app.rs:418-420` | `launcher/src/app.rs:593-597` | Musik-State in `production` |
| `launcher/src/app.rs:494-505` | `launcher/src/app.rs:669-680` | Demo-Musik 68 von 125 |
| `launcher/src/app.rs:627-682` | `launcher/src/app.rs:802-856` | `ExtrasUi::import_music` |
| `launcher/src/app.rs:1087-1093` | `launcher/src/app.rs:1424-1430` | `extras_music_action` |
| `launcher/src/screens.rs:2165` | `launcher/src/screens.rs:2437` | Musik-Karte kompaktes Layout |
| `launcher/src/screens.rs:2224` | `launcher/src/screens.rs:2496` | Musik-Karte Desktop-Layout |
| `launcher/src/screens.rs:273-293` | `launcher/src/screens.rs:273-295` | `screen_for` |
| `launcher/src/screens.rs:295-330` | `launcher/src/screens.rs:297-332` | `unavailable_screen` |
| `launcher/src/screens.rs:299` | `launcher/src/screens.rs:301` | `EXTRAS.disabled` |
| `launcher/src/screens.rs:300` | `launcher/src/screens.rs:302` | Upscaler-Hinweis |
| `launcher/src/screens.rs:821-851` | `launcher/src/screens.rs:1097-1103` | Log-Buttons verdrahtet statt no-op |
| `launcher/src/app.rs:1004-1066` | `launcher/src/app.rs:1341-1403` | Upscaler-Aktionen |
| `launcher/src/app.rs:311-338` | `launcher/src/app.rs:486-512` | `EngineUi::switch_selected` |
| `launcher/src/app.rs:1315-1319` | `launcher/src/app.rs:2008-2012` | `nav_row`/`nav_row_for` |
| `launcher/src/app.rs:1326` | `launcher/src/app.rs:2019` | `Page::all_for`-Iteration |

Unveraendert gueltig und nachgezaehlt: `screens.rs:35-57` (SETUP),
`:59-81` (PACKS), `:131-153` (SETTINGS), `:254-267` (`spec`),
`:155-177` (UPDATE), `:227-252` (LOGS), `:179-201` (VERSIONS),
`:203-225` (ENGINE), `:9-33` (ScreenSpec), `:269-271` (`screens::screen`);
`app.rs:39-53`, `:39-45`, `:48-53`, `:121-176`;
`report.rs:1-5`, `:15-19`, `:419-437`, `:533`.

## Umfang

`git show --stat`: 2 Dateien geaendert, 156 Einfuegungen(+), 45 Loeschungen(-) (`docs/LAUNCHER.md`, `reports/launcher/doku-logvorschau-report.md`).

Nicht angefasst: `launcher/`, `scummvm/`, `third_party/`, `psp/`, `src/`,
`setup_wizard/`, `reports/launcher/acceptance.md`, `reports/launcher/summary.md`,
Assets; kein Push, kein Merge, kein Tag, nichts geloescht. Kein Build/Test in
diesem Lauf.

## Build-Lauf 20261217 (Builder)

Basis nach Rebase: `87caacd8` (Merge `logs-vorschau-ui` auf `3288e367`, enthaelt
`packs-state` und die verdrahtete Logs-Seite). `docs/LAUNCHER.md`-Zeilenangaben
fuer `app.rs`/`screens.rs` auf den gemergten Baum nachgezogen (Offset durch
`PacksUi`/`packs()` und `log_preview_window`/`refresh_log_preview`); die
Aussage "Logs-Seite nutzt den Dienst noch nicht" war nach dem Merge ueberholt
und beschreibt jetzt `log_preview_window` (`screens.rs:669`, Aufrufe `:1327`
/ `:1393`) und `refresh_log_preview` (`app.rs:1009`). Kein Code-Diff, kein
Build/Test in diesem Doku-Lauf.
