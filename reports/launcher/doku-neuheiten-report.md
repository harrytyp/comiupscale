# Launcher-Doku: neue gemergte Funktionen nachgezogen

Stand: 17.12.2026, Branch `doku-launcher-neuheiten`, Basis `origin/main`
(`c51cf754`). Rolle: Coder. Kein Build, kein `cargo check`/`cargo test`/`cargo
run`, keine Emulation und keine Messung in diesem Lauf.

## Geaenderte Abschnitte in `docs/LAUNCHER.md`

- **Screens-Tabelle:** `Setup` beschreibt nur noch die optionale BYOD-Karte und
  haelt die Express-UI ausdruecklich offen; `Packs` nennt den verdrahteten
  Reparaturknopf und den weiterhin demoartigen `action-button`; `Upscaler`
  nennt die OS-/Architekturpruefung und `express_offered`; `Extras` fuehrt die
  Hilfe/Info-Karte in beiden Layouts; `Settings` und `Update` trennen Demo und
  verdrahtete Pruefung/Notizen/Rollback; `Logs` und `Engine` nutzen aktuelle
  Zeilenbereiche; `Versions` benennt `demo_catalog` und den fehlenden
  Wechsel-Handler.
- **Screens-Beschreibung:** Abschnitt zu verdrahteten und Demo-Fluessen
  aktualisiert; neuer Absatz zum Vorflug mit Plattformpruefung und
  Express-Angebot; neuer Absatz zur Hilfe/Info-Karte der Extras-Seite; neuer
  Absatz zum erzeugten Engine-Katalog samt leerer `files`-Manifeste und dem
  weiterhin demoartigen HD-Versionsscreen.
- **Modultabelle:** `engine_versions` verweist zusaetzlich auf
  `scripts/generate_release_catalog.py` und den Release-Workflow.
- **Bauen und Testen:** Snapshot-Test und nachgezogene Settings-Baseline
  (`settings-640x400.png`) ergaenzt; die Logs-Baseline bleibt als offener
  Punkt im Bericht benannt.
- **Grenzen und Nicht-Ziele:** Abschnitt zur UI-Verdrahtung neu gefasst:
  Express-Installation im `Setup`, primaere Ablaeufe in `Packs`/`Settings`/
  `Versions`, HD-Versionswechsel und i18n-UI bleiben offen; BYOD-Pruefung,
  Packs-Reparatur, Update-Pruefung/Notizen-Link/Rollback, Logs-Verdrahtung
  und Engine-Tab sind als verdrahtet belegt. Upscaler- und Engine-Absaetze
  nennen Vorflug/Express-Berichtsfeld bzw. erzeugten Katalog und weiterhin
  offene Express-Umschaltung, `files`-Manifeste und HD-Versionswechsel.

## Stichprobe gepruefter Datei:Zeile-Angaben (Branch `c51cf754`)

- `launcher/src/screens.rs:771-778`: `setup()` zeigt nur die optionale
  `byod_card`; `launcher/src/screens.rs:828-857` verdrahtet
  `byod-check-button` an `byod_check_action`.
- `launcher/src/screens.rs:2563-2616`: `help_info_card()` mit `help-info`,
  `help-modes`, `help-paths`, `help-legal`, `help-contact`; Aufrufe in
  `launcher/src/screens.rs:2706` (kompakt) und `:2766` (Desktop).
- `launcher/src/services/pipeline.rs:640-648` (`PreflightFacts` inkl.
  `platform`), `:695-720` (Plattformpruefung gegen `linux-x64`,
  `windows-x64`, `macos-arm64`), `:672-688` (`PreflightReport` mit
  `express_offered` und Meldung), `:793-799` (`express_offered: !ok`),
  `:883-896` (`preflight_facts` nutzt `Platform::host().id()`).
- `scripts/generate_release_catalog.py:2-15`, `:300` (`build_engine_catalog`),
  `:369-384` (`--engine-output`); `.github/workflows/release.yml:212-219`
  ruft den Generator mit `--engine-output dist/engine_versions.json` auf.
- `launcher/src/app.rs:291-332`: Engine-Screen liest den echten Katalog aus
  Cache, Installations- oder Arbeitsordner und meldet fehlende Datei;
  `launcher/src/services/engine_versions.rs:38-40` und `:596-600`: Versionen
  ohne `files`-Manifest bleiben sichtbar, aber nicht auswaehlbar.
- `launcher/src/screens.rs:1411-1414`: `versions_window()` nutzt
  `demo_catalog`; `launcher/src/screens.rs:1502-1506`:
  `version-switch-button` ohne Handler.
- `launcher/tests/snapshots.rs:136-160`: sechs Seiten mit 1 %-Toleranz.

Alle neuen Datei:Zeile-Angaben wurden gegen den Branch-Stand geprueft
(`git show HEAD:<pfad>`); Stichprobe der Bereichsgrenzen ohne Treffer ausserhalb
der jeweiligen Dateien.

## Bewusst offen benannt

- Express-Installation im Setup-Screen (nur BYOD-Karte vorhanden).
- Express-Umschaltung im UI (Vorflug setzt nur `express_offered` und erweitert
  die Meldung; kein UI-Flow).
- HD-Versionsscreen (`demo_catalog`, kein Wechsel-Handler).
- Engine-Versionen ohne `files`-Manifest bleiben nicht auswaehlbar.
- i18n-UI (Hilfe/Info-Texte sind statisch deutsch hinterlegt).
- Primaere `action-button`-Ablaeufe in `Setup`, `Packs`, `Settings`, `Versions`.
- Logs-Snapshot-Baseline bleibt gemaess Settings-Snapshot-Bericht offen.

## Builder-Hinweis

Reiner Doku-Diff (`docs/LAUNCHER.md`, dieser Bericht); kein Build oder Test
notwendig. Die genannten Zeilenangaben beziehen sich auf `c51cf754`; spaetere
Code-Aenderungen koennen sie verschieben.
