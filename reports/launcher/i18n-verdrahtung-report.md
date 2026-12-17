# Bericht i18n-Verdrahtung Launcher

Datum: 2026-12-17
Basis: `origin/main` / Kopf `ef780e5e`
Rolle: coder (kein Build, kein Testlauf, keine Messung in diesem Lauf)

## Ausgangslage

- `launcher/src/i18n.rs` lieferte bereits `Language`, `from_locale`, `from_env`, `KEYS`,
  `catalog`, `t` und `I18n`, wurde auf `main` aber nirgends benutzt
  (`reports/launcher/i18n-modul-report.md`, Abschnitt "Offener Punkt").
- Seitentitel und Navigation standen als feste deutsche Literale in
  `launcher/src/app.rs` (`Page::title`, `nav_row_for`) und `launcher/src/screens.rs`.
- `StateDoc` hatte noch kein Feld fuer die manuelle Sprachwahl.
- Ohne gespeicherten Wert muss die Startsprache `De` bleiben, damit die deutschen
  Snapshot-Baselines und `State::demo` unveraendert bleiben.

## Aenderungen

### StateDoc (`launcher/src/services/state.rs`)

- `StateDoc.language: Option<String>` (`:22`), `fresh()` setzt `None` (`:43`).
- Validierung nur `en`/`de` (`:70-76`), leeres Feld wird vom Parser als nicht gesetzt
  behandelt.
- Parser `parse_language` (`:157`) normalisiert `en`/`de`, lehnt andere Werte mit
  `state: unsupported language ...` ab; `parse_state` bindet es an `:113`.
- `to_json` schreibt `language` als String oder `null` (`:426`).
- Die uebrigen `StateDoc`-Literale in `services/catalog.rs`, `services/updater.rs`,
  `services/engine_versions.rs` und `services/install.rs` wurden nur um das neue Feld
  ergaenzt; die drei Update-/Installationspfade uebernehmen einen vorhandenen Wert aus
  `previous_doc`, damit eine Sprachwahl beim Paket-/Engine-Wechsel nicht verloren geht.
  Test-Fixtures in `launcher/tests/*.rs` wurden entsprechend um `language: None`
  ergaenzt.

### Aktive Sprache und Titel/Navigation (`launcher/src/app.rs`)

- `Page::title_key` / `Page::title(language)` (`:88`, `:104`) und
  `Page::nav_translation_key` (`:120`) bilden die Seiten auf `page.*`/`nav.*` ab;
  `Page::nav_key` bleibt als Element-Key unveraendert.
- `State.language: Language` (`:2441`); `State::production` liest
  `comi-hd-state.json` und setzt die Sprache ueber `language_from_doc` (`:1923`,
  `:2462-2478`), ohne Wert oder Datei `Language::De`.
- `State::demo` nutzt `Language::De` (`:2504`), damit Headless-Snapshots deutsch bleiben.
- `language_code` (`:1930`) liefert `de`/`en`; `SettingsUi.language` (`:1906`) wird aus
  dem StateDoc gefuellt und faellt ohne Wert auf `de` zurueck.
- Header-Titel (`app.title`), Header-Seitentitel (`:2620`) und Navigationsbuttons
  (`nav_row`/`nav_row_for`, `:2644`, `:2695`, `:2718`) verwenden `i18n::t`.

### Screens (`launcher/src/screens.rs`)

- `title_block`-Aufrufe fuer alle Seiten kommen aus `i18n::t`/`Page::title`:
  `unavailable_screen` (`:312`), `page_screen_with` (`:1038`), Settings (`:1214`),
  Packs (`:1318`), Logs (`:1498`), Versionen (`:1678`), Engine (`:1940`),
  Upscaler (`:2377`), Extras (`:2868`), Update (`:3037`).
- `screen_for` reicht `state.language` an `unavailable_screen`, `versions` und
  `page_screen` weiter; `setup` reicht die Sprache an `page_screen_with`.
- Settings-Detailzeile `settings-language` ("Sprache: de/en") am Ende der
  `settings-*`-Liste (`:1227`), Wert aus `SettingsUi.language`.

### Tests (`launcher/tests/i18n.rs`)

- Neu: `state_doc_language_en_parses_and_writes_en_back` (parse, Write/Read-Roundtrip,
  `language: "en"` im geschriebenen JSON).
- Neu: `missing_or_empty_state_language_defaults_to_de` (fehlendes/leeres Feld ->
  `None`, `language_from_doc` -> `De`, `State::demo` -> `De`, Settings-Anzeige `de`,
  Gegenprobe `en`).
- Neu: `unsupported_state_language_is_rejected` (fremder Wert und falscher Typ).
- Neu: `page_titles_and_nav_keys_translate_for_en_and_de` (alle Seiten: `Page::title`
  und `nav.*`-Schluessel in EN/DE, Stichproben `Overview`/`Übersicht`,
  `Settings`/`Einstellungen`).

## Vom Builder zu pruefen

- `./launcher/cargo.sh check` (rc=0)
- `./launcher/cargo.sh test --test i18n` (rc=0)
- Snapshot-Lauf: bei `Language::De` muessen die fuenf 640x400-Snapshots
  (`home-`, `settings-`, `logs-`, `versions-`, `engine-640x400.png`), `hello.png` und
  `setup-error-390x844.png` unveraendert bleiben. Die neue Settings-Zeile steht am Ende
  der Detailkarte und liegt bei 640x400 voraussichtlich im abgeschnittenen Bereich;
  das ist in diesem Coder-Lauf nicht gemessen.
- `docs/LAUNCHER.md` wurde nicht angefasst, weil die Sprachwahl dort nicht beschrieben
  ist.

## Offene Punkte

- Keine Sprachwahl-Knoepfe auf der Settings-Seite: der Weg zum Zurueckschreiben nur des
  `language`-Feldes in die bestehende StateDoc-Datei ist nicht in 10 Zeilen vorhanden und
  wurde gemaess Auftrag ausgelassen. Naechster Lauf: Schreibfunktion analog
  `write_video_status`/`write_music_state` in `services/state.rs` plus zwei Knoepfe
  Deutsch/English, die `State.language` und den StateDoc aktualisieren.
- Weitere Texte (Subtitles, Buttons, Status, Logs) sind noch nicht an `i18n` verdrahtet.
- `Language::from_env` bleibt als automatische Erkennung ungenutzt; die Startsprache ist
  ohne gespeicherten StateDoc-Wert bewusst `De`.
