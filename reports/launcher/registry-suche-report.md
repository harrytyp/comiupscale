# Registry-Suche fuer Steam/GOG unter Windows

## Ausgangslage

- `docs/LAUNCHER_PLAN.md:40` verlangt Registry-Erkennung unter Windows.
- `launcher/src/services/game.rs` kannte bisher nur feste Pfadkandidaten
  (`candidates(os, home)`, `find_candidates`), keinen `reg`-Aufruf und keinen Parser.
- `reports/launcher/summary.md:53` fuehrte die Registry-Erkennung als
  `nicht gemessen`.

## Umsetzung

Datei `launcher/src/services/game.rs`:

- `pub fn parse_steam_reg_output(output: &str) -> Vec<PathBuf>` liest die
  `SteamPath    REG_SZ    <wert>`-Zeile, akzeptiert `/` und `\`, vereinheitlicht
  auf `/`, bereinigt ueber `clean_path` und haengt
  `steamapps/common/The Curse of Monkey Island` an.
- `pub fn parse_gog_reg_output(output: &str) -> Vec<PathBuf>` liest jede
  `path    REG_SZ    <wert>`-Zeile (nur Schluesselname `path`); `gameName`, `exe`
  und Werte ohne Laufwerksbuchstabe oder UNC werden ignoriert.
- `pub fn registry_candidates() -> Vec<PathBuf>`:
  - unter `#[cfg(windows)]` startet es `reg query` per `std::process::Command`
    ohne Shell:
    - `HKCU\Software\Valve\Steam /v SteamPath`
    - `HKLM\SOFTWARE\WOW6432Node\GOG.com\Games /s`
    - bei Fehler zusaetzlich `HKLM\SOFTWARE\GOG.com\Games /s`
  - Fehler, fehlende `reg.exe` und leere Ausgaben ergeben leere Listen, kein Panic.
  - unter `#[cfg(not(windows))]` liefert es `Vec::new()` ohne Prozessstart.
- `find_candidates` haengt `registry_candidates()` nur bei `os == Os::Windows` an
  die festen Kandidaten an; die Reihenfolge der festen Kandidaten bleibt erhalten.
  Duplikate werden ueber `clean_path` verglichen und verworfen.

## Fixture-Auszuege in den Tests

Steam:

```
HKEY_CURRENT_USER\Software\Valve\Steam
    SteamPath    REG_SZ    C:/Program Files (x86)/Steam
```

GOG:

```
HKEY_LOCAL_MACHINE\SOFTWARE\WOW6432Node\GOG.com\Games\123
    gameName    REG_SZ    The Curse of Monkey Island
    exe    REG_SZ    C:\GOG Games\The Curse of Monkey Island\COMI.EXE
    path    REG_SZ    C:\GOG Games\The Curse of Monkey Island
```

## Tests (Testmodul `game.rs`)

- `steam_registry_fixture_yields_candidate`
- `gog_registry_fixture_yields_install_paths`
- `registry_candidates_is_empty_off_windows` (`cfg(not(windows))`)

Die vier bestehenden Tests im Modul bleiben unveraendert.

## Pruefung durch Builder

Die Rolle coder hat weder gebaut noch Tests ausgefuehrt. Builder bitte im
Launcher `cargo test --lib game` laufen lassen und rc=0 mit 7 Tests belegen.

## Offene Punkte

- Echte Registry-Messung unter Windows (`reg.exe`, reale Steam-/GOG-Schluessel)
  bleibt offen; hier lief nur die Fixture-Pruefung auf dem Linux-Buildhost.
- Die Windows-Parser wurden nicht gegen eine echte Windows-Registry-Ausgabe
  gemessen, sondern gegen Fixture-Strings.
