# Setup-Seite: Spielordner pruefen und Steam-/GOG-Link

Stand: 17.12.2026. Rolle: Coder. Kein Build, kein `cargo check`/`cargo test`/`cargo run`, keine Emulation und keine Messung in dieser Rolle; Build und Testlauf fuehrt der Builder aus.

## Ausgangslage

- `reports/launcher/summary.md:56` fuehrt "Fehlt das Spiel: Erklaerung und Link zu Steam/GOG" als `offen`; `docs/LAUNCHER_PLAN.md:45` nennt den Einrichtungsassistenten mit Spielordner.
- `launcher/src/screens.rs` hatte `setup()` nur mit optionaler BYOD-Karte; kein Spielordner-Feld, kein Pruefknopf, keine Shop-Links.
- `launcher/src/services/game.rs` bot `validate_game_dir` mit den sieben Pflichtdateien bereits an, unveraendert.
- `launcher/src/platform/mod.rs` hatte Prozessgruppen-Helfer, aber keinen URL-Oeffner.

## Aenderungen

- `launcher/src/app.rs`:
  - Neue `SetupUi` (`folder`, `report`, `error`, `url_opener`, `is_active`, `check`, `open_shop`) neben `ByodUi`; `url_opener` ist im Produktions-/Demo-Zustand `platform::open_url` und erlaubt Tests ohne Prozessstart.
  - `State` traegt `setup: SetupUi`, in `production()` und `demo()` als leeres Feld (ausgeblendet).
  - Neue Aktionen `setup_check_action`, `setup_open_steam_action`, `setup_open_gog_action`; Ergebnis oder Fehler landen in `SetupUi::error`.
- `launcher/src/screens.rs`:
  - Neue feste Shop-URLs `STEAM_SHOP_URL` und `GOG_SHOP_URL` sowie `setup_card`.
  - Eingabefeld `setup-game-field`, Knopf `setup-check-button`, Status `setup-status`, Klartextfehler `setup-error`, Erklaerung `setup-help`, Link-Knoepfe `setup-steam-link` und `setup-gog-link`, Karte `setup-card`.
  - `setup()` blendet die Karte wie BYOD aus, solange `SetupUi::is_active()` false ist; beide Karten koennen zusammen erscheinen (`setup-extras`).
- `launcher/src/platform/mod.rs`:
  - `check_url_scheme` erlaubt nur `http://` und `https://`.
  - `open_url` prueft zuerst das Schema und startet dann Linux `xdg-open`, macOS `open`, Windows `cmd /C start "" <url>` mit `Stdio::null()` fuer stdin/stdout/stderr.
  - `open_url_with` trennt Scheme-Check und Start, damit Tests belegen, dass bei abgelehntem Schema kein Start stattfindet.
- `launcher/src/services/game.rs`, `services/` overall unveraendert.

## Shop-URLs

- Steam: `https://store.steampowered.com/app/730820/The_Curse_of_Monkey_Island`
- GOG: `https://www.gog.com/en/game/the_curse_of_monkey_island`
- Beide am 17.12.2026 geprueft (laut Auftrag).

## Tests

Neue Datei `launcher/tests/setup_spielordner.rs`:

- `valid_temp_folder_with_seven_files_succeeds`: Temp-Ordner mit allen sieben Pflichtdateien ergibt `Stage::Success`, Report mit sieben gefundenen Namen und `setup-status`.
- `empty_folder_names_all_seven_missing_files`: leerer Ordner ergibt `Stage::Error`, `setup-error` nennt alle sieben Pflichtnamen, kein Report.
- `actions_never_spawn_when_scheme_check_rejects`: `file:`, `ftp:`, `javascript:`, `data:` und leer werden ohne Start abgelehnt; `https://` erreicht den Start-Stub; `setup_open_steam_action`/`setup_open_gog_action` rufen bei ablehnendem Opener je einmal die feste URL auf, starten keinen Prozess und schreiben den Fehler.
- `active_setup_tree_has_keys_and_empty_setup_tree_hides_card`: aktiver Setup-Zustand hat `setup-game-field`, `setup-check-button`, `setup-steam-link`, `setup-gog-link` (kompakt und Desktop); leerer Zustand blendet Karte und Keys wie BYOD aus.

## Offene Punkte / Builder-Hinweise

- Builder muss `cargo test --test setup_spielordner` und `--dump-tree --page setup --state empty` im Manifest `launcher/Cargo.toml` ausfuehren; rc=0 erwartet, im leeren Baum duerfen die neuen `setup-*`-Keys nicht erscheinen.
- Ordner-Auswahldialog, Erkennung der Steam-/GOG-Kandidaten im UI und E2E-Lauf mit echtem Browser sind nicht Teil dieses Auftrags.
- Score-Zahlen wurden nicht gemessen oder behauptet; `reports/launcher/summary.md` und `docs/` bleiben unveraendert.
