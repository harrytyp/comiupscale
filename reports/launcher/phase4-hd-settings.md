# Phase 4.1 + 4.2: ScummVM HD-Schalter Kern

## Aufgaben

- Task 4.1: Config-Auflösung (`hd_enabled`, `hq_music`, `hd_path`) als reine, testbare C++-Logik; `ScummEngine::init()` nutzt sie, registriert Defaults und überspringt HD bei `hd_enabled=false`.
- Task 4.2: Lokale Statusprüfung eines HD-Ordners (`hd.json` + Basisordner), ohne Exception und ohne Netzwerk.
- Keine GUI-Änderungen, keine Theme-Dateien, keine neuen `getenv`-Schalter, keine Änderung an der HD-Zeichenlogik.

## Neue/geänderte Dateien

- Neu: `scummvm/fork/engines/scumm/hd_settings.h`
- Neu: `scummvm/fork/engines/scumm/hd_settings.cpp`
- Geändert: `scummvm/fork/engines/scumm/module.mk` (`hd_settings.o`)
- Geändert: `scummvm/fork/engines/scumm/scumm.cpp` (Defaults, Helper-Nutzung, `_hqMusic` aus Config, 8-Bit-Fallback mit Warnung; `hd_enabled=false` loggt nur `debug(1)`)
- Geändert: `scummvm/fork/engines/scumm/imuse_digi/dimuse_bndmgr.cpp` und `dimuse_sndmgr.cpp` (CD-Musik nur bei `_hqMusic=true` und aktivem HD-Pfad; `hd_enabled=false`/`hq_music=false` lassen die Originalmusik unangetastet)
- Neu: `scummvm/fork/test/engines/scumm/hd_settings.h`
- Geändert: `scummvm/fork/test/module.mk` (Scumm-Testblock, `libscumm.a`; `cxxtestgen` über `python3` aufgerufen, weil das eingecheckte Skript CRLF-Shebang hat)
- Bericht/Logs: `reports/launcher/phase4-hd-settings.md`, `reports/launcher/logs/phase4-make-test.log`, `reports/launcher/logs/phase4-make-scummvm.log`

## Testnamen

- `HdSettingsTestSuite::test_defaults`
- `HdSettingsTestSuite::test_disabled_has_no_hd_path`
- `HdSettingsTestSuite::test_path_order`
- `HdSettingsTestSuite::test_hq_music_false_from_values`
- `HdSettingsTestSuite::test_config_manager_reads_values`
- `HdSettingsTestSuite::test_config_manager_defaults`
- `HdSettingsTestSuite::test_status_valid_pack`
- `HdSettingsTestSuite::test_status_missing_manifest`
- `HdSettingsTestSuite::test_status_broken_json`
- `HdSettingsTestSuite::test_status_missing_folders`
- `HdSettingsTestSuite::test_status_missing_directory_and_empty_path`

## Läufe

1. Tests:
   `cd scummvm/fork/build-x11 && flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1 test`
   Exit 0, 406 Tests, `OK!`; Log: `reports/launcher/logs/phase4-make-test.log`.
   (CxxTest StdioPrinter gibt nur Punkte aus; die neuen Namen stehen oben und im generierten `test/runner.cpp`.)
2. Engine:
   `cd scummvm/fork/build-x11 && flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1 scummvm`
   Exit 0, Ziel/Binary `build-x11/scummvm`; Log: `reports/launcher/logs/phase4-make-scummvm.log`.

## Offene Punkte

- Task 4.3 (GUI-Tab): `hd_enabled`, `hq_music`, `hd_path` in `EditGameDialog` nur für COMI-Domains, Statuszeile und "Check HD Pack" an `checkHdPack()` anbinden; Layouts/Theme und non-COMI-Sichtbarkeitstest fehlen noch.
- Task 4.4 (Sichtprüfung/Regression): realer 8-Bit-Lauf mit `hd_enabled=false` vs. HD-Lauf mit `hd_enabled=true`, Originalmusik mit `hq_music=false`, Screenshot-Sammlung und `build-all.sh`/Regress-Nachweise stehen aus.
