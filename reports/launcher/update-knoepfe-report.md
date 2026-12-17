# COMI Launcher Update-Screen: Rollback-Knopf und Release-Notes-Link verdrahtet

Stand 2026-12-17, Branch `update-knoepfe` von `main` (`833a2a40`, Merge
`download-space`). Rolle coder: kein Build, kein `cargo check`/`cargo test`, keine
Emulation, keine Messung; Build und Testlauf fuehrt der Builder aus.

## Ausgangslage

- `launcher/src/screens.rs:2729-2736` (Ausgangsstand): Die Release-Notes-URL war
  ein reiner `text(notes)` mit Key `update-notes-link`, ohne Rolle, Fokus und
  Handler; Fallback `"Keine Release-Notes-URL vorhanden."` in `update_feedback`.
- `launcher/src/screens.rs:2763-2770` (Ausgangsstand): `rollback-button` lief
  ueber `action_button`, also `primary_action`; der Handler-faehige Bau war
  `action_button_with` (`:503-512`).
- `launcher/src/app.rs:1838-1841` (Ausgangsstand): `update_check_action` ->
  `update_check_with_transport`; `UpdateUi` hielt `tag`, `notes_url`,
  `available_launcher`, `available_engine`, `message`, `error`, aber keinen
  Rollback-Handler und keine Installationspfade.
- Muster ohne OS-Prozess: `issue_open_action` (`launcher/src/app.rs:1058-1067`)
  schreibt die URL in ein State-Feld und in die Statuszeile.
- Rollback-Dienst vorhanden: `updater::rollback_with` (`launcher/src/services/updater.rs:2330`),
  Wrapper `rollback` (`:2556`), `RollbackRequest` (`:1911-1945`).
- Bestehende Tests: `launcher/tests/update_button.rs` mit 4 Faellen (inkl.
  `newer_launcher_and_engine_show_available_versions_and_notes_url`,
  `offline_check_reports_error_without_panic`,
  `http_error_check_reports_status_without_panic`,
  `current_version_is_up_to_date`), Keys `action-button` und `rollback-button`.

## Aenderungen

Geaendert:

- `launcher/src/app.rs`
  - `UpdateUi` (`:1742`) erweitert um `manifest`
    (`ReleaseManifest` aus der Update-Pruefung), Installationspfade
    `install_dir`, `launcher_path`, `engine_dir`, `state_path`, das
    Notes-URL-Feld `notes_link` sowie `rollback_result`, `rollback_message`,
    `rollback_error`. `production()` und `demo()` setzen alle neuen Felder.
  - `update_check_with_transport` (`:1888`) leert die Aktionsfelder und legt
    aus dem `UpdateCheck` das Release-Manifest ab
    (`update_manifest_from_check` `:1937`), damit der Rollback-Handler die
    Request ohne zweiten Metadaten-Abruf bilden kann.
  - `update_rollback_request` (`:1978`) bildet die `RollbackRequest` aus
    `UpdateUi` und Installation: `install_dir`, `launcher_path`, `engine_dir`,
    `state_path`, `Platform::host()`, `target_tag` aus `tag`, Manifest aus der
    Update-Pruefung. Fehlt `tag`, `available_launcher`, `available_engine` oder
    das Manifest, liefert die Funktion eine klare Meldung; der Handler ruft den
    Dienst dann nicht auf.
  - `update_notes_action` (`:2012`): schreibt die Notes-URL in
    `UpdateUi::notes_link` und die Statuszeile; ohne URL bleibt die klare
    Fallback-Meldung. Kein Browser-Prozess.
  - `update_rollback_action` (`:2035`): Default-Fetch ueber
    `services::download::download_to` (wie `updater::rollback`), ruft
    `update_rollback_with_fetch`.
  - `update_rollback_with_fetch` (`:2044`): injizierbarer Fetch-Pfad
    (`updater::UpdateFetch`), ruft `updater::rollback_with`, setzt bei Erfolg
    `Stage::Success`, `rollback_result` (`RollbackReport`),
    `rollback_message`, installierte Versionen und `UpdateUi::message`; bei
    Fehler `Stage::Error`, `rollback_error` und Klartext-Statuszeile.
- `launcher/src/screens.rs`
  - `action_button_with` (`:503`): der Knopf selbst ist jetzt ein fokussierbares
    `text`-Element mit `role("button")`, Key, Label, Disabled-Zustand und
    `on_press`; damit bleibt `update-notes-link` ein Knopf und vorhandene
    Elementtext-Pruefungen (`element_text`) sehen weiterhin das Label.
  - `update_feedback` (`:2700`): Notes-Zeile ist `action_button_with` mit Key
    `update-notes-link`, Label URL bzw. Fallback und Handler
    `app::update_notes_action`. Statuszeile bevorzugt Rollback-Ergebnis/Fehler
    und zeigt sonst Update-Pruefung/Meldung.
  - `update` (`:2776`): `rollback-button` jetzt ueber `action_button_with` an
    `app::update_rollback_action`; Disabled-Logik
    (`Stage::Running | Stage::Disabled`) unveraendert.
- `launcher/tests/update_button.rs`: 4 neue Faelle, bestehende 4 Faelle
  unveraendert:
  - `notes_button_is_focusable_and_handler_exposes_url` (`:424`) — Key
    `update-notes-link` ist Rolle `button`, fokussierbar, Text = URL; Handler
    setzt `notes_link` und Statuszeile.
  - `rollback_handler_with_fake_fetch_success_updates_state` (`:458`) —
    `FakeTransport` liefert `release.json` (Muster `FakeReply`), Fake-Fetch
    schreibt Fixture-Assets; Erfolg in `rollback_result`, `Stage::Success`,
    State-Datei auf 0.1.0/v0.0.74, Statuszeile.
  - `rollback_handler_with_fake_fetch_error_reports_plain_text` (`:545`) —
    Fake-Fetch liefert Fehler; `Stage::Error`, Klartext in `rollback_error`
    und Statuszeile, kein Report, State/Launcher unveraendert.
  - `rollback_handler_without_check_does_not_fetch` (`:617`) — fehlender
    Tag/Voraussetzung setzt klare Meldung, 0 Fetch-Aufrufe.

`launcher/src/services/` bleibt unveraendert (keine Aenderung an `updater.rs`
noetig; `release_manifest_for_tag_with` und `RollbackRequest::new` waren bereits
oeffentlich, das Manifest wird direkt aus dem `UpdateCheck` abgeleitet).
Nicht angefasst: andere Screens, `theme.rs`, `state.rs`, Snapshots,
`docs/LAUNCHER_PLAN.md`, `scummvm/`, `third_party/`, `psp/`, Assets.
Fremde Arbeitsbaum-Aenderungen (`scummvm/fork/.../FixFiles.bat`, `opencode.json`,
`run/`, `reports/konform/issue65b/scummvm_issue65.ini`,
`scripts/patches_manifest.txt`) bleiben unberuehrt.

## Was der Builder pruefen muss

```sh
./launcher/cargo.sh check
./launcher/cargo.sh test --test update_button
./launcher/cargo.sh test --bin comi-hd-launcher update
```

Erwartung: `check` rc=0; `update_button` alle 8 Faelle gruen (4 bestehende +
4 neue); Layout-/Dump-Tree-Ablauf fuer `--page update` laeuft ohne
Ueberlappung/Textcut; Keys `action-button`, `rollback-button`,
`update-notes-link` bleiben vorhanden.

## Offene Punkte

- Echtes Oeffnen der Notes-URL im Browser bzw. Clipboard bleibt ausserhalb
  dieses Auftrags; der Handler schreibt die URL nur in den State und die
  Statuszeile.
- Echter Netz-Rollback ueber `update_rollback_action`/`download_to`,
  Fortschrittsanzeige waehrend des synchronen Dienstaufrufs und ein GUI-Klick
  im Emulator sind nicht gefahren (Coder-Rolle ohne Build/Emulation).
- Die Rollback-Liste zeigt weiterhin die Demo-Zeilen aus Phase 5.3; der Knopf
  nutzt den Ziel-Tag/Manifest der letzten Update-Pruefung.
