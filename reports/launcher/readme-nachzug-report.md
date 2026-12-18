# README-Nachzug: Feature-Zahlen und "nicht verdrahtet"-Abschnitt

Stand: 18.12.2026, Branch `doku-readme-nachzug` von `origin/main`
(Kopf beim Start `be6fd68e`, enthaelt `04574b9a`).
Rolle coder: kein Build, kein `cargo`, keine Emulation, keine Messung.
Nur `README.md` und dieser Bericht geaendert.

## Nachgezaehlte Zahlen

Das Repo trackt `hd` als Symlink auf `release/linux/hd`; gezaehlt wurde im
Haupt-Repo `/opt/data/local/comi-hd-repo` ueber diesen Symlink:

| Groesse | Befehl | Ergebnis |
| --- | --- | ---: |
| Costume-Dateien / "costume frames" | `find /opt/data/local/comi-hd-repo/hd/costumes -maxdepth 1 -type f \| wc -l` | 25302 |
| Hintergrund-PNGs / "backgrounds" | `find /opt/data/local/comi-hd-repo/hd/backgrounds -maxdepth 1 -type f -name '*.png' \| wc -l` | 134 |
| Hintergrund-Dateien gesamt | `find /opt/data/local/comi-hd-repo/hd/backgrounds -maxdepth 1 -type f \| wc -l` | 134 |
| `hd/videos` im Repo | `git ls-tree HEAD hd/videos` (leer), `ls -ld hd/videos` (fehlt) | nicht vorhanden |

Die alten Angaben `25,303 costume frames`, `81 HD backgrounds` und
`15 HD videos` waren nicht reproduzierbar; `25,304` in Path B (extrahierte
Frames) wurde nicht angefasst.

## Geaenderte Zeilen (alt -> neu)

### Feature-Bullets (`README.md:31-33`)

- `:31` alt: `25,303 costume frames` -> neu: `25,302 costume frame files`,
  Definition `hd/costumes` im Text; Beleg: `find .../hd/costumes -maxdepth 1 -type f | wc -l` = 25302.
- `:32` alt: `81 HD backgrounds` -> neu: `134 background PNGs`, Definition
  `hd/backgrounds/*.png`; Beleg: `find .../hd/backgrounds -maxdepth 1 -type f -name '*.png' | wc -l` = 134.
- `:33` alt: `15 HD videos` -> neu: `HD videos`, optional in `hd/videos/`
  geladen und nicht im Repo; Beleg: kein `hd/videos`-Baum in HEAD, Downloadziel
  `hd/videos` aus `reports/launcher/phase71-report.md:12-19`, 4K-Option
  `README.md:251-254`.

### Abschnitt "What the Launcher does not cover" (`README.md:133-193`)

- Android-Bullet (`README.md:133-141`):
  alt: "the Upscaler and Extras pages are hidden (`app.rs:39-53`,
  `screens.rs:273-301`)" -> neu: `Page::available_on` filtert Upscaler, Extras
  und Build aus der Navigation, Seiten zeigen den Unavailable-Hinweis
  (`launcher/src/app.rs:42-50`, `launcher/src/screens.rs:306-332`); Kernservices
  unveraendert (`launcher/src/services/platform_caps.rs:3-6`). Build ist in
  derselben Matrix (`caps.self_build`) gesperrt.
- Self-build-Bullet (`README.md:142-156`):
  alt: "Self-build is service core only ... there is no own screen yet, and
  remote tarball, Windows/MSYS2/WSL and on-demand toolchain install are not part
  of this stand" -> neu: Build-Screen vorhanden und verdrahtet
  (`launcher/src/screens.rs:1765`, `launcher/src/app.rs:3213-3232`, `:3276`,
  `:3329`), lokale Uebernahme als `official_build=false`
  (`launcher/src/app.rs:3130-3155`, Tests `build_adopt`, `build_screen`),
  Remote-Tarball (`launcher/src/services/build.rs:475`,
  `launcher/src/app.rs:3223-3229`); offen bleiben Rueckumschaltung zum offiziellen
  Binary (`.official.bak` nur abgelegt), nicht end-to-end getesteter
  Remote-/Windows-Pfad (`reports/launcher/build-adopt-report.md:81-93`) sowie
  Windows/MSYS2/WSL und On-Demand-Toolchain-Installation im Build-Screen
  (`launcher/src/services/build.rs:590-629`,
  `reports/launcher/phase74-report.md:159-162`).
- "Two primary buttons are still demo-only" (`README.md:157-169`, ersetzt "Some screens are not wired yet"):
  alt: "Setup, Packs, Settings, Logs, Versions and Update still show demo views
  and do not trigger real runs" -> neu: die genannten Screens sind bis auf zwei
  Primaerknoepfe verdrahtet; Handler/Belege: Setup `app.rs:1933`, `:2216-2234`,
  `:2279-2294`; Packs `:1459-1479`; Settings `:2388-2403`; Logs `:1244-1291`;
  Versions `:1016-1088`; Update `:2693`, `:2824`, `:2847`; Engine/Upscaler/Extras/Build
  `:1006`, `:1794-1803`, `:1859-1883`, `:3213-3333`. Verbleibende Demo-Punkte:
  Primaer-`action-button` auf Packs ("Fehlende Pakete laden") und Settings
  ("Einstellungen speichern") ueber `action_button` -> `primary_action`, der nur
  den lokalen Stage aendert (`launcher/src/screens.rs:527-529`, `:561-566`,
  `:1354`, `:1481`).
- ffmpeg-Bullet (`README.md:170-175`):
  alt: `pipeline_components.json` ohne Zeile -> neu mit
  `setup_wizard/pipeline_components.json:140-156`, Status `:155` weiter
  `unvollstaendig`; Fehlerpfad `launcher/src/services/music.rs:214`,
  `launcher/src/services/components.rs:792-801`,
  `reports/launcher/phase72-report.md:108-116`.
- Engine-Katalog-Bullet (`README.md:176-185`):
  alt: "Engine catalog file is not generated." -> neu: Katalog wird im
  Release-Workflow mit `scripts/generate_release_catalog.py` erzeugt und als
  Artefakt hochgeladen (`.github/workflows/release.yml:214-231`); im Repo ist
  keine `engine_versions.json` getrackt (`git ls-files '*engine_versions*'`).
  Laufzeitmeldung bei fehlender Datei und nicht gemessene GUI-Klicks/echte
  archive.org-Antwort bleiben belegt (`reports/launcher/phase55-report.md:104-112`,
  `reports/launcher/phase71-report.md:127-133`).
- Full-run-Bullet (`README.md:186-190`):
  alt: nur `phase61-report.md:86-92` -> neu zusaetzlich Manifest
  `setup_wizard/pipeline_components.json:155` und Ablehnungspfad
  `launcher/src/services/components.rs:792-801`.
- Signing-Bullet (`README.md:191-193`): unveraendert, weiter belegt durch
  `docs/LAUNCHER_PLAN.md:147`.

## Umfang und Pruefung

- Geaenderte Dateien: `README.md`, `reports/launcher/readme-nachzug-report.md`.
- Kein Build/Testlauf in der Coder-Rolle; Builder kann die Zeilenangaben und
  `git diff --stat` pruefen.
- Fremde Arbeitsbaum-Aenderungen (`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`,
  `opencode.json`, `run/`) wurden nicht angefasst.
