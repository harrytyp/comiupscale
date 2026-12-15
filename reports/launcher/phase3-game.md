# COMI Launcher Phase 3.1: Spielerkennung

Stand 2026-12-15, auf `main` (`733a3ad9`). Task 3.1 aus `docs/LAUNCHER_PLAN.md:310-313`.

## Dateien

- `launcher/src/services/game.rs` (neu):
  - `REQUIRED_FILES`: COMI.LA0, COMI.LA1, COMI.LA2, RESOURCE, MUSIC, SOUND, VOXDISK1.BAT.
  - `validate_game_dir`: prueft Ordner, vergleicht Dateinamen ohne Gross-/Kleinschreibung
    (Windows-Ordner auf Linux), meldet jedes fehlende File einzeln in einer Zeile.
  - `candidates(os, home)`: Steam- und GOG-Ordner fuer Linux, macOS, Windows
    (plattformneutral gebaut, Windows-Pfade mit Backslash-Literalen).
  - `find_candidates`: nur Kandidaten, die `validate_game_dir` bestehen.
  - `clean_path`/`normalize_display`: lexikalische Pfadbereinigung, Ausgabe mit `/`.

## Tests

`launcher/cargo.sh test --bin comi-hd-launcher`: 49 Tests gruen, vier neue:
vollstaendiger Ordner besteht; jeder einzelne fehlende File wird genau benannt;
Kleinbuchstaben akzeptiert; Kandidatenliste fuer alle drei Systeme; nur gueltige
Kandidaten werden zurueckgegeben; Pfadbereinigung inkl. Windows-Beispielen.

## Offene Punkte

- Task 3.2 bis 3.7 (Express-Installation, Engine-Start, Logs/Bug-Report,
  Versionskataloge, Sichtpruefung Versionsbildschirm) folgen.
