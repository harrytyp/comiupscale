# COMI Launcher Phase 1.2, 1.3, 1.4: App-Shell, Screens, Sicht-HTML

Stand 2026-12-15, Branch `launcher-screens` von `origin/main` (`a5349746`).
Umsetzung von Task 1.2 (App-Shell und Navigation), Task 1.3 (Screens mit
Zustandsvarianten) und Vorbereitung Task 1.4 (Sicht-HTML). Kein neues
`getenv`, kein neues `-D`, keine Score-Zahl geaendert.

## Dateien

- `launcher/src/app.rs` (neu): `Page` (7 Seiten: home, setup, packs, upscaler,
  extras, settings, update), `Stage` (5 Zustaende: empty, running, error,
  success, disabled), `State`, Fensterrahmen mit Kopfzeile, Zurueck-Knopf und
  Reiterleiste, Merken und Wiederherstellen der Fenstergroesse
  (`on_window_geometry`/`poll`, Datei `$XDG_CONFIG_HOME/comi-hd-launcher/window.txt`).
- `launcher/src/screens.rs` (neu): je Seite ein `ScreenSpec` (Texte, Schritte,
  Logzeilen, Details) und die Bausteine Titelblock, Zustandsabzeichen,
  Fortschritt mit Schrittliste, scrollbares Logfenster, Aktionsknoepfe.
  Startseite mit Hero, Spielen-Knopf und Statuskarte.
- `launcher/src/main.rs`: `--page` kennt die sechs neuen Seiten, neu `--state
  <empty|running|error|success|disabled>`; `--selftest` prueft Reiterleiste und
  Spielen-Knopf; `--dump-tree` schreibt `state` und `disabled` mit.
- `launcher/tests/snapshots.rs` (neu): Bildvergleich gegen gespeicherte
  Aufnahmen mit Pixeltoleranz, plus Dekoder fuer die unkomprimierten
  PNG-Blöcke (ohne `png`-Feature schreibt `rune::render::write_png`
  Stored-Blocks).
- `launcher/tests/snapshots/{home-640x400,settings-640x400,setup-error-390x844}.png`:
  Referenzaufnahmen.
- `reports/launcher/phase1/*.png`: neun Sichtbilder (7 Seiten 1280x800, zwei
  schmal 390x844), verlustfrei komprimiert (PNG optimal, volle Aufloesung).
- `reports/launcher/logs/phase1-cargo-test.log`: Testlauf.

## Verhalten

- Navigation: Reiter mit Rollen `tab`, Tastaturfokus, aktivem Zustand
  (`aria-current=page`); Druck wechselt `s.page`; Zurueck-Knopf ab jeder
  Nicht-Startseite.
- Zustandsvarianten: jeder Screen zeigt in jedem Zustand Meldung, Abzeichen
  (Leer/Laeuft/Fehler/Fertig/Gesperrt), und ab `running` Fortschrittsbalken mit
  Prozentwert und vier Schritten; ab `running`/`error`/`success` das Logfenster
  (Scroll-Viewport, 10 Zeilen, feste Hoehe). Aktion gesperrt bei `running` und
  `disabled`; bei `running` zusaetzlich Abbrechen.
- Groesses: ab Fensterbreite < 700 Punkte kompakte Abstaende/Schriftgroessen,
  Reiter und Kopfzeile umbrechen (`flex_wrap`), Layout bleibt vertikal.

## Tests (alle Exit 0, Log `reports/launcher/logs/phase1-cargo-test.log`)

1. `cargo test --manifest-path launcher/Cargo.toml` — 13 Tests gruen:
   - 11 Unit-Tests (CLI, Elementbaum, Layoutpruefung, Theme),
   - 1 Smoke-Test (`smoke_selftest_tree_and_headless_png`),
   - 1 Bildvergleich (`snapshots_match_with_pixel_tolerance`).
2. Layoutpruefung (`every_screen_state_and_size_fits_without_overlap`): alle
   7 Seiten x 5 Zustaende x 2 Groessen = 70 Layouts. Je Layout geprueft:
   Reiterleiste vollstaendig, kein abgeschnittener Text (`text_cut` false),
   jedes Element im Fenster (ausser Log-Inhalt unterhalb des Sichtbereichs),
   kein Text unsichtbar, keine ueberlappenden Geschwister.
3. Bildvergleich: drei Faelle (home/success/640x400, settings/running/640x400,
   setup/error/390x844); Abweichung > 24 je Kanal zaehlt als anderes Pixel,
   Grenze 1 % der Pixel.
4. `comi-hd-launcher --selftest` — Exit 0, Elementbaum mit Reitern und
   Spielen-Knopf.

## Sichtpruefung

Die neun Sichtbilder stehen als neuer Abschnitt oben in
`reports/sicht/offen_uebersicht.html` mit Frage und drei Antwortwegen.

## Offene Punkte

- Sichtfreigabe durch Kolja.
- Phase 2 (Manifest, Download, Archive, Patchkette, Komponenten) beginnt mit
  den Datentypen und einer sicheren Archiv- und Pfadpruefung; Phase 5.4 (CI,
  Release-Assets) ist Voraussetzung fuer einen Download.
