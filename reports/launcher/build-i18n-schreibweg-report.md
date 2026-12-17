# Build-Pruefung i18n-schreibweg

Stand: 2026-12-17, Branch `i18n-schreibweg`, Commit `4ae26d4d` auf Basis
`0a061cff`, geprueft in `/opt/data/worktrees/comi-build`.
`origin/main` stand vor der Pruefung auf `1a36780e` und enthaelt `aa7334d5`.

## Stand und Merge

- `4ae26d4d` (5 Dateien, +271/-2) nur unter `launcher/` und `reports/launcher/`;
  keine Sperrpfade (`scummvm/`, `third_party/`, `psp/`, `src/`), keine
  `Cargo.toml`, kein `getenv`/`-D`.
- `git merge origin/main` in `i18n-schreibweg` (`b7c0028d`): rc=0, konfliktfrei.
  `origin/main` brachte nur `launcher/src/services/manifest.rs`, `app.rs` (+1),
  `scripts/`, `tests/` und Reports mit; kein Konflikt mit den Sprachknoepfen.
- Gegenprobe Schreibweg: `write_language` prueft `en`/`de`, liest und
  validiert das StateDoc, setzt nur `language`, schreibt atomar via
  `write_json_atomic` und legt bei fehlender Datei keine an. Ein Klick auf
  `Deutsch`/`English` aktualisiert `State.language` und
  `State.settings.language` und schreibt nur `language` in die vorhandene
  `comi-hd-state.json`; die uebrigen Felder bleiben erhalten
  (`write_language_sets_en_and_preserves_other_fields`,
  `language_actions_update_state_and_state_doc`).

## Befehle und Ergebnisse

Umgebung fuer die Headless-/Snapshot-Laeufe:
`VK_ICD_FILENAMES=/opt/hermes/tools/chromium-1254/chrome-linux64/vk_swiftshader_icd.json`,
`LD_LIBRARY_PATH=/opt/hermes/tools/chromium-1254/chrome-linux64`.

| Befehl | rc | Ergebnis |
| --- | --- | --- |
| `./launcher/cargo.sh check` | 0 | kompiliert (nur bestehende Warnungen) |
| `./launcher/cargo.sh test --test i18n` | 0 | 21 passed / 0 failed (16 bestehende + 5 neue Faelle) |
| `./launcher/cargo.sh test --test snapshots -- --nocapture` | 0 | 1 passed / 0 failed; alle 6 Baselines 0,0000 % |
| `./launcher/cargo.sh test --no-fail-fast` | 101 | 419 passed / 1 failed in 35 Suites; nur der bekannte Layout-Fall rot |

Der bekannte rote Fall bleibt der einzige rote Fall:
`tests::every_screen_state_and_size_fits_without_overlap` meldet
`settings running 1280x800: app/screen-body outside window rect=[24.0, 138.20313, 1232.0, 678.0156]`
(`screen-body` endet bei 816,2 > 800, 16,2 px Ueberstand durch die Zeile
`settings-language` aus `7b9bac2d`). Die neuen Sprachknoepfe liegen bei
1280x800 in derselben Aktionszeile (`actions` rect=[24.0, 772.0, 1232.0, 44.2];
`action-button` x=24..244, `language-de-button` x=256..476,
`language-en-button` x=488..708, alle y=772..816) und erhoehen die Hoehe nicht;
kein neuer Fehler durch die Sprachknoepfe.

## Snapshot-Baseline `settings-640x400.png`

- Render `settings running 640x400` gegen die alte Baseline auf dem Branch:
  4,6137 % der Pixel ueber Kanaltoleranz 24, jede Pixelabweichung 4,6805 %,
  Bounding-Box x=16..623, y=368..399. Das ist die bekannte Zeile
  `settings-language` ("Sprache: de") aus `7b9bac2d` am unteren Rand.
- Der Render ist pixelgleich mit der in `build/pruefung-main-snapshots`
  (`24a28d3e`) begruendet nachgezogenen Baseline: 0,0000 % (jede
  Pixelabweichung 0,000 %) gegen `24a28d3e:launcher/tests/snapshots/settings-640x400.png`.
  Die Sprachknoepfe liegen bei 640x400 in `actions` rect y=731,5..831,5 und
  damit ausserhalb des 640x400-Bilds; sie aendern das Bild nicht.
- Baseline daher auf diesen Render nachgezogen (Blob
  `65035f58ea3100e1eb2c872280f94735026df284`, identisch zu `24a28d3e`), in
  diesem Commit begruendet enthalten.
- Die uebrigen Baselines `home-`, `logs-`, `versions-`, `engine-` und
  `setup-error-390x844.png` sind unveraendert und alle 0,0000 % gruen.

## Aenderungen dieses Pruef-Branches

- `launcher/tests/snapshots/settings-640x400.png` (bekannte Abweichung durch
  `settings-language`, nachgezogen)
- `reports/launcher/build-i18n-schreibweg-report.md` (dieser Bericht)

Fremde Arbeitsbaum-Aenderungen (`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`,
`opencode.json`, `run/`) wurden nicht angefasst. `scripts/setup_build_env.sh`
hat md5 `fd16220aa68794985af1709393507c74` wie HEAD.
