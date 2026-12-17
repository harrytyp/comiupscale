# Extras-Layout: Hilfe/Info-Karte sprengt das Fenster

Rolle: coder. Branch `extras-layout` von `origin/main` `cbf59446`.

## Ausgangslage

Im vollen Lauf meldet `tests::every_screen_state_and_size_fits_without_overlap`
(`launcher/src/main.rs:551`) fuer `extras empty 1280x800`:
`app/screen-body outside window rect=[24.0, 138.20313, 1232.0, 936.6094]`
(Unterkante 936.61 > Fensterhoehe 800). Ursache ist die neue
`help_info_card` (`launcher/src/screens.rs:2563-2612`), die `extras()` in
beiden Zweigen anhaengt und die Screen-Hoehe ohne Scroll-Bereich ueber
800 schiebt.

## Gewaehlter Weg

Weg (b): Der gesamte Extras-Inhalt liegt jetzt in einem echten
Scroll-Bereich `extras-scroll`. Der Schluessel ist in der bestehenden
Scroll-Ausnahmeliste in `main.rs` ergaenzt; keine weitere Zusicherung des
Tests wurde geaendert. Keine Inhalte wurden gekuerzt, keine Snapshot-Baseline
angefasst oder neu angelegt.

## Geaenderte Zeilen

- `launcher/src/screens.rs`: `extras()` legt den bisherigen Screen (kompakt
  und nicht-kompakt) als Scroll-Viewport mit Key `extras-scroll`,
  `min_h(0.0)` und `ScrollSpec::default()` an; neuer Rahmen
  `extras_scroll_frame` mit Key `screen`, `grow(1.0)` und `min_h(0.0)`
  begrenzt die Hoehe auf den verfuegbaren Fensterbereich.
- `launcher/src/main.rs`: `check_page` ergaenzt `e.path.contains("extras-scroll")`
  in der vorhandenen Ausnahmeliste (Zeile 506).

## Vom Builder zu pruefen

1. `./launcher/cargo.sh test -j1 --no-fail-fast`
   - `tests::every_screen_state_and_size_fits_without_overlap` muss fuer
     `extras` in 1280x800 und 390x844 in allen Zustaenden 0
     Outside-Window- und 0 Ueberlappungsmeldungen liefern.
   - Die zuvor 382 gruenen Faelle bleiben gruen; einziger erwarteter roter
     Fall bleibt der bekannte `logs-640x400.png`-Snapshot (falls nicht separat
     nachgezogen).
2. `./launcher/cargo.sh run -j1 -- --dump-tree --page extras --state empty`
   - Baum enthaelt weiterhin alle Inhalte (Express/Full/BYOD, Speicherorte,
     Rechtliches, Kontakt) unter `extras-scroll`; keine Textkuerzungen.

## Offene Punkte

- Wegen Coder-Rolle kein Build/Testlauf in diesem Lauf; Verifikation durch
  den Builder.
