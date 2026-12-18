# Bericht: docs/LAUNCHER.md auf gemergten Stand nachgezogen

Branch `doku-launcher-2566`, Basis `2566b916` (Merge `version-switch-ui`).
Rolle coder: kein Build, kein `cargo`, keine Emulation, keine Messung.
Geaendert wurden nur `docs/LAUNCHER.md` und dieser Bericht.

## Vorher/Nachher (docs/LAUNCHER.md)

- Vorher `:88` (Setup-Tabellenzeile): "die Express-Installation ist noch nicht an
  den Screen verdrahtet".
  Nachher `:88`: BYOD-Karte und Express-Installation (`setup-express-button`,
  `setup-express-status`) sind verdrahtet, Belege
  `launcher/src/screens.rs:808-967`, `launcher/src/screens.rs:1013-1095`,
  `launcher/src/app.rs:2224-2234`, Test
  `express_action_installs_fixture_and_writes_report_and_state`
  (`launcher/tests/express_setup.rs:308`).
- Vorher `:95` (Versions-Tabellenzeile): "nutzt weiterhin `demo_catalog`, der
  Wechselknopf `version-switch-button` hat keinen Dienst-Handler".
  Nachher `:95`: echter `hd_versions.json`-Katalog (`launcher/src/app.rs:543-613`,
  `launcher/src/screens.rs:1661-1763`), `version-switch-button` ruft
  `hd_switch_action` auf, nach Bestaetigung `catalog::switch_version`
  (`launcher/src/screens.rs:2103-2124`, `launcher/src/app.rs:1016-1087`),
  Tests `launcher/tests/versions_hd.rs:278` und `:313`.
- Vorher `:103-111`: Aufzaehlung verdrahteter Dienste ohne Build-Screen,
  Express-Installation und Versionswechsel; "Ablaeufe von Setup, Packs, Settings
  und Versions bleiben Demo".
  Nachher `:103-114`: Build-Screen, Express-Installation, Versionsseite mit
  echtem Katalog/Wechsel und Setup-BYOD/Express sind als verdrahtet genannt;
  offene Demo-`action-button`-Ablaeufe auf `Setup`, `Packs`, `Settings` begrenzt
  (Versions hat keinen `action-button` mehr, sondern `version-switch-button`),
  Belege `launcher/src/screens.rs:295-323`, `launcher/src/app.rs:2693-2860`,
  `:1459-1480`, `:1933-1939`, `:2224-2234`, `:1091-1095`.
- Vorher `:143-144`: "Die Texte stehen statisch im Code; eine i18n-UI ist nicht
  vorhanden."
  Nachher `:141-160`: i18n-UI ist vorhanden: `i18n::t` fuer Seitentitel und
  Navigation (`launcher/src/app.rs:110-112`, `:3613-3636`,
  `launcher/src/i18n.rs:53-77`, `:247-252`), Sprachwahl per
  `language-de-button`/`language-en-button` schreibt `language` in den StateDoc
  (`launcher/src/screens.rs:1352-1368`, `launcher/src/app.rs:2388-2404`), Tests
  `launcher/tests/i18n.rs:192`, `:288`, `:309`. Praezise offen: nur die Texte der
  Hilfe/Info-Karte selbst sind nicht uebersetzt; `help_info_card(compact)` nimmt
  keine Sprache entgegen und nutzt feste deutsche Zeichenketten
  (`launcher/src/screens.rs:3187-3240`, Abschnitte `:3196-3237`).
- Vorher `:157-158`: "Der HD-Versionsscreen nutzt weiterhin `demo_catalog`".
  Nachher `:172-181`: echter `hd_versions.json`-Katalog aus Cache, Installation
  oder Arbeitsordner, installierte Version aus StateDoc oder `hd.json`, kein
  Demo-Fallback (`launcher/src/app.rs:543-613`,
  `launcher/src/screens.rs:1661-1763`), Tests
  `production_catalog_has_nine_versions_three_selectable_six_incomplete`
  (`launcher/tests/versions_hd.rs:102`) und
  `missing_catalog_shows_error_with_zero_rows`
  (`launcher/tests/versions_hd.rs:161`).
- Vorher `:380-387`: "Der Dienst schreibt nichts in die Installation ...; Einbau
  in einen Screen, Installation und Versionsbildschirm-Umschaltung sind noch
  nicht vorhanden."
  Nachher `:402-427`: `adopt` schreibt selbst nichts, aber `adopt_build_artifact`
  installiert das Artefakt und schreibt den State (`launcher/src/app.rs:3130-3152`,
  `persist_adopted_state` `:3104-3126`); Build-Screen mit Vorflug/Start/Abbruch
  ist verdrahtet (`launcher/src/screens.rs:1765-2025`,
  `launcher/src/app.rs:3213-3341`), `apply_build_exit` adoptiert
  (`:3154-3208`), Statuszeile `build-adopted` (`screens.rs:1795-1806`); Tests
  `launcher/tests/build_screen.rs:59`, `launcher/tests/build_adopt.rs:165`,
  `:252`. Die Dienstzeilenangaben fuer `adopt_at`/`adopt` auf den Branch-Stand
  gezogen (`launcher/src/services/build.rs:1086`, `:1118`).
- Vorher `:395-399`: "Ein Remote-Tarball (Phase 7.4b) ist auf `main` nicht
  vorhanden".
  Nachher `:432-441`: `fetch_remote_source` (`launcher/src/services/build.rs:531-539`,
  Implementierung `:475-529`) laedt/entpackt den Quell-Tarball und
  `build_preflight_action` nutzt ihn fuer Remote-Refs
  (`launcher/src/app.rs:3221-3229`), Tests
  `launcher/tests/self_build.rs:630` und `:737`.
- Vorher `:566-585`: Express-Installation im Setup, HD-Versionswechsel und
  i18n-UI offen; `Versions` liest `demo_catalog`; `version-switch-button` ohne
  Handler.
  Nachher `:609-641`: offen bleiben nur die primaeren `action-button`-Ablaeufe in
  `Setup`, `Packs`, `Settings` (`launcher/src/screens.rs:1151`, `:1354`, `:1481`);
  verdrahtet aufgefuehrt sind BYOD (`launcher/src/screens.rs:1013-1095`,
  `launcher/src/app.rs:1933-1939`), Express (`screens.rs:834-967`,
  `app.rs:2224-2234`, Test `express_setup.rs:308`), HD-Katalog und Wechsel
  (`app.rs:543-613`, `screens.rs:1661-1763`, `:2122-2123`, `app.rs:1016-1087`,
  Tests `versions_hd.rs:278`, `:313`), i18n (`i18n.rs:53-77`,
  `app.rs:110-112`, `screens.rs:1352-1368`, `app.rs:2388-2404`, Tests
  `i18n.rs:192`, `:288`, `:309`), Build-Screen (`screens.rs:1765-2025`,
  `app.rs:3130-3341`), Packs-Reparatur (`screens.rs:1482-1485`,
  `app.rs:1459-1480`), Update (`screens.rs:3447-3453`, `:3477-3490`,
  `app.rs:2693-2860`) und Logs/Vorschau (`screens.rs:1559-1566`,
  `app.rs:1244-1291`, `screens.rs:1545`, `:699`, `:1591`, `:1657`,
  `app.rs:1231`).
- Vorher `:607-609`: "Die Hilfe/Info-Karte ist nur statisch deutsch hinterlegt;
  eine i18n-UI fehlt".
  Nachher `:663-671`: i18n-UI vorhanden (`launcher/src/i18n.rs:53-77`,
  `launcher/src/app.rs:110-112`); offen bleibt einzeln benannt nur die fehlende
  Uebersetzung der Help-Texte selbst (`launcher/src/screens.rs:3187-3240`,
  Aufrufe `:3332`/`:3394`, Test `help_texts_explain_modes_paths_and_legal` in
  `launcher/tests/hilfe_info.rs:71`).
- Vorher `:628-630`: "Der HD-Versionsscreen nutzt weiter `demo_catalog` und ist
  nicht verdrahtet".
  Nachher `:687-697`: echter Katalog und `version-switch-button` ueber
  `hd_switch_action` an `catalog::switch_version` verdrahtet
  (`launcher/src/app.rs:543-613`, `launcher/src/screens.rs:1661-1763`,
  `:2122-2123`, `launcher/src/app.rs:1016-1087`), Tests
  `launcher/tests/versions_hd.rs:102`, `:278`.
- Vorher `:641-648`: Selbstbau "nicht an Screen, Installation oder
  Versionsbildschirm angeschlossen"; "Remote-Tarball (7.4b) ... nicht umgesetzt".
  Nachher `:709-720`: Build-Screen, `adopt_build_artifact` und
  `fetch_remote_source` sind angebunden (`launcher/src/services/build.rs:1086-1120`,
  `launcher/src/app.rs:3130-3341`, `launcher/src/screens.rs:1765-2025`,
  `launcher/src/services/build.rs:475-539`, `launcher/src/app.rs:3221-3229`,
  Tests `self_build.rs:630`, `:737`). Offen bleiben Windows/MSYS2/WSL,
  Toolchain-Nachinstallation sowie nicht gemessene echte Builds ueber den
  Launcher und PE-/Mach-O-Ausfuehrung.

## Referenzpruefung (gegen Branch-Stand `2566b916`)

Alle im Diff neu genannten `Datei:Zeile`-Angaben wurden mit `grep -n`/`nl -ba`
geprueft; zusaetzlich lief eine Bereichspruefung auf Existenz und Zeilengrenzen
(keine Treffer mit `BAD RANGE`/`MISSING FILE`).

Gepruefte neu genannte Stellen:

- `launcher/src/screens.rs:808-967` (`setup`, `setup_card`,
  `setup-express-button` Z. 923/954, `setup-express-status` Z. 963)
- `launcher/src/screens.rs:1013-1095` (`byod_card`, `byod-check-button`)
- `launcher/src/screens.rs:1151`, `:1354`, `:1481` (`action-button` in
  Setup/Settings/Packs)
- `launcher/src/screens.rs:1352-1368` (`language-de-button`/`language-en-button`)
- `launcher/src/screens.rs:1482-1485` (`repair-button`)
- `launcher/src/screens.rs:1545` (`logs`), `:1559-1566`
  (`report-save-button`/`issue-open-button`), `:1591` und `:1657`
  (`log_preview_window`-Aufrufe), `:699` (`log_preview_window`)
- `launcher/src/screens.rs:1661-1763` (`versions_window`,
  `version_rows` Z. 1665, Auswahlhandler Z. 1731)
- `launcher/src/screens.rs:1765-2025` (`build`, Preflight Z. 1856, Start Z. 1997,
  Abbruch Z. 2004), `:1795-1806` (`build-adopted`)
- `launcher/src/screens.rs:2103-2124` (`versions`, `version-switch-button`
  Z. 2122 mit `.on_press(crate::app::hd_switch_action)` Z. 2123)
- `launcher/src/screens.rs:3187-3240` (`help_info_card`), `:3196-3237` feste
  deutsche Texte, `:3332`/`:3394` Aufrufe
- `launcher/src/screens.rs:295-323` (`screen`, `screen_for`)
- `launcher/src/screens.rs:3447-3453` (`update-notes-link`), `:3477-3490`
  (`action-button` Update, `rollback-button`)
- `launcher/src/app.rs:110-112` (`Page::title`), `:543-613` (`HdVersionsUi::load`,
  echter Katalog ohne Demo-Fallback), `:1016-1087` (`hd_switch_action` mit
  Bestaetigung und `catalog::switch_version` Z. 1066)
- `launcher/src/app.rs:1091-1095` (`play_action`), `:1459-1480`
  (`repair_action`), `:1933-1939` (`byod_check_action`), `:2224-2234`
  (`setup_express_action`)
- `launcher/src/app.rs:2388-2404` (`language_de_action`/`language_en_action`/
  `language_action` mit `write_language` Z. 2401)
- `launcher/src/app.rs:2693-2860` (`update_check_action`,
  `update_notes_action`, `update_rollback_action`)
- `launcher/src/app.rs:1244-1291` (`report_save_action`, `issue_open_action`),
  `:1231` (`refresh_log_preview`)
- `launcher/src/app.rs:3104-3126` (`persist_adopted_state`), `:3130-3152`
  (`adopt_build_artifact`), `:3154-3208` (`apply_build_exit`), `:3213-3341`
  (`build_preflight_action`, `build_start_action`, `build_cancel_action`)
- `launcher/src/app.rs:3221-3229` (Remote-Ref-Zweig mit
  `resolve_remote_ref`, `fetch_remote_source`, `preflight_source`)
- `launcher/src/app.rs:3613-3636` (`nav_row(_for)` mit `i18n::t`)
- `launcher/src/services/build.rs:475-529` (`fetch_remote_source_with`),
  `:531-539` (`fetch_remote_source`), `:1086` (`adopt_at`), `:1118` (`adopt`)
- `launcher/src/i18n.rs:53-77` (`KEYS`), `:247-252` (`t`)
- `launcher/tests/i18n.rs:192` (`page_titles_and_nav_keys_translate_for_en_and_de`),
  `:288` (`settings_page_contains_language_buttons`), `:309`
  (`language_actions_update_state_and_state_doc`)
- `launcher/tests/express_setup.rs:308`
  (`express_action_installs_fixture_and_writes_report_and_state`)
- `launcher/tests/versions_hd.rs:102`
  (`production_catalog_has_nine_versions_three_selectable_six_incomplete`),
  `:161` (`missing_catalog_shows_error_with_zero_rows`), `:278`
  (`hd_switch_action_without_target_or_confirmation_sets_error_and_never_loads`),
  `:313` (`switch_report_and_error_are_visible_on_versions_screen`)
- `launcher/tests/build_screen.rs:59` (`build_tree_contains_required_keys`)
- `launcher/tests/build_adopt.rs:165`
  (`successful_build_adopts_artifact_into_install_and_state`), `:252`
  (`missing_or_invalid_artifact_leaves_install_untouched_and_reports_error`)
- `launcher/tests/self_build.rs:630`
  (`remote_source_downloads_extracts_builds_and_adopts_tarball`), `:737`
  (`remote_source_reports_missing_script_missing_fork_and_bad_archive`)
- `launcher/tests/hilfe_info.rs:71`
  (`help_texts_explain_modes_paths_and_legal`)

## Erfolgskriterien

- Keine Aussage "i18n-UI nicht vorhanden", "Remote-Tarball nicht vorhanden",
  "Versions liest demo_catalog" oder "version-switch-button hat keinen Handler"
  mehr in `docs/LAUNCHER.md` (per `grep -n` geprueft).
- Offene UI-Punkte einzeln benannt: primaere `action-button`-Ablaeufe in `Setup`,
  `Packs`, `Settings`; fehlende Uebersetzung der Help-Texte selbst;
  Windows/MSYS2/WSL und Toolchain-Nachinstallation; nicht gemessene echte
  Builds/GUI-Laeufe.
- Sichtbare Aenderung im Worktree neben dem eigenen Commit:
  `scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat` (fremd, unangetastet),
  `opencode.json` und `run/` (fremd, unangetastet).

## Builder-Hinweis

Reine Doku-Aenderung; kein Build/Testlauf in der Coder-Rolle. Zu pruefen ist nur
der Diff von `docs/LAUNCHER.md` gegen `2566b916` und die obige Referenzliste;
Services/Tests wurden nicht veraendert.
