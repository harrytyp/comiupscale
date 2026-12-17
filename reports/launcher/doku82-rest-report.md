# Launcher-Doku Rest (Task 8.2): README.md und docs/RELEASE-PROCESS.md

Stand 2026-12-17, Rolle: coder, Branch `launcher-doku-rest` von lokalem `main`
(`00140292`, `origin/main` = `00140292`). Kein Push, kein Merge, kein Tag, keine
Builds, keine Tests, keine Emulator-/Headless-Laeufe. Keine Score-Aenderung.

## Geaenderte Abschnitte

- `README.md:65-174` (`### 2. Install the HD Textures`): Launcher als One-Click-
  Nutzerweg und Link auf `docs/LAUNCHER.md`; Liste der abgedeckten
  Launcher-Funktionen (Express-/Portable-State, HD-Versionskatalog und Rezepte,
  Engine-Build-Auswahl, Updates/Rollback, ScummVM-HD-Tab, Extras inkl. 4K-Videos
  und Musik-Import, Full-Upscaler); Liste der Grenzen auf diesem Stand (kein
  Android-Build und Matrix, Selbstbau nur Dienstkern, nicht verdrahtete Screens,
  unvollstaendige ffmpeg-/Full-Komponenten-Specs, fehlender Engine-Katalog,
  fehlende Signierung/Notarisierung); rechtliche Hinweise aus
  `docs/LAUNCHER_PLAN.md:140-148` und `LICENSING.md`.
- `README.md:240-244` (Textur-Update-Absatz): GUI-Knoepfe als deprecated
  Entwickler-GUI `setup_wizard/gui.py` bezeichnet, beide rufen
  `scripts/install.sh`.
- `README.md:536-538` (Dokumentationsindex): Zeile `docs/LAUNCHER.md` ergaenzt,
  `launcher/` verlinkt auf `docs/LAUNCHER.md`, `setup.sh` als deprecated
  markiert.
- `docs/RELEASE-PROCESS.md:51-75` (`## Wer was liest`): Launcher als Nutzerweg
  mit Katalog- und Update-/Patch-Diensten; Hinweis, dass Setup/Packs/Update noch
  nicht verdrahtet sind; Gegenprobe bleibt der bestehende Wrapper
  `scripts/install.sh` (deprecated, funktionsfaehig); GUI-Knoepfe der deprecated
  Entwickler-GUI zugeordnet; Katalog-Rezeptpflicht fuer `complete: true`.
- `reports/launcher/doku82-rest-report.md`: dieser Bericht.

Nicht angefasst: jeglicher Code, `docs/LAUNCHER.md`,
`docs/LAUNCHER_PLAN.md`, `docs/ASSET_PIPELINE.md`, `docs/BUILD_MATRIX.md`,
andere Berichte, `scummvm/`, `tools/`, `Cargo.toml`/`Cargo.lock`. Fremde
uncommittete Aenderungen (`scripts/setup_build_env.sh`, `opencode.json`, `run/`)
stehen gelassen und sind nicht im Commit.

## Nachgezaehlte Zeilenangaben (63 eindeutige Referenzen, 0 tot)

Alle Referenzen wurden am Arbeitsbaum geprueft: Zieldatei vorhanden, Zeilenbereich
innerhalb der Dateilaenge. `setup_wizard/gui.py` ist im Sparse-Worktree nicht
ausgecheckt; deshalb enthaelt der Text keine Zeilenangabe darauf, nur den Pfad
und den Beleg `reports/launcher/phase83-report.md:12-13`.

- `README.md`:
  `docs/LAUNCHER_PLAN.md:7`, `:17-19`, `:105`, `:146`, `:147`, `:153`;
  `scripts/release_manifest.py:30`;
  `reports/launcher/phase32-bericht.md:14-32`, `:97-100`;
  `reports/launcher/phase4-hd-tab.md:18-26`;
  `reports/launcher/phase4-hd-settings.md:6`;
  `reports/launcher/phase51-report.md:82-86`;
  `reports/launcher/phase52-report.md:15-21`, `:48-61`, `:100-102`;
  `reports/launcher/phase53-report.md:32-43`, `:67-73`, `:93-95`;
  `reports/launcher/phase54-report.md:12-26`, `:38-45`, `:121-124`;
  `reports/launcher/phase55-report.md:19-24`, `:25-48`, `:104-108`, `:109-112`;
  `reports/launcher/phase61-report.md:86-92`;
  `reports/launcher/phase63-report.md:7-16`;
  `reports/launcher/phase71-report.md:27-35`, `:127-133`;
  `reports/launcher/phase72-report.md:36-41`, `:86-96`, `:108-116`;
  `reports/launcher/phase74-report.md:148-162`;
  `reports/launcher/phase75-report.md:12-18`, `:29-30`, `:41-42`;
  `reports/launcher/phase83-report.md:12-13`;
  `scripts/install.sh:40-43`;
  `launcher/src/services/install.rs:425-445`, `:649-653`;
  `launcher/src/services/components.rs:305-320`;
  `launcher/src/app.rs:39-53`, `:1153-1181`;
  `launcher/src/services/engine_versions.rs:584`, `:768-786`, `:920-952`;
  `launcher/src/services/updater.rs:1005`, `:1346`, `:1421`, `:1533`, `:2330`;
  `launcher/src/services/videos.rs:315`;
  `launcher/src/services/music.rs:104`, `:163`;
  `launcher/src/services/pipeline.rs:692`, `:950`;
  `launcher/src/services/platform_caps.rs:9-64`;
  `launcher/src/screens.rs:273-301`;
  `launcher/src/services/build.rs` (ohne Zeilenangabe).
- `docs/RELEASE-PROCESS.md`:
  `launcher/src/services/catalog.rs:436`, `:1048`;
  `launcher/src/services/patch.rs:386`;
  `launcher/src/services/updater.rs:1005`;
  `reports/launcher/phase32-bericht.md:97-100`;
  `reports/launcher/phase51-report.md:82-86`;
  `reports/launcher/phase52-report.md:100-102`;
  `reports/launcher/phase53-report.md:93-95`;
  `reports/launcher/phase83-report.md:12-13`;
  `reports/launcher/phase54-report.md:12-26`, `:132-135`;
  `scripts/install.sh:2-4`, `:40-43`.

## Offen Gelassenes mit Grund

- `docs/LAUNCHER.md`: nicht angefasst; laeuft ggf. parallel in `launcher-doku2`
  und ist ausdruecklich gesperrt. README/RELEASE-PROCESS verlinken nur darauf.
- `docs/LAUNCHER_PLAN.md`, `docs/ASSET_PIPELINE.md`, `docs/BUILD_MATRIX.md`:
  nicht angefasst (Nicht-anfassen-Liste; Erfolgskriterium erlaubt nur die drei
  Dateien).
- Launcher-Funktionen, die nur geplant oder nicht gemessen sind (Android-Build,
  Selbstbau-Screen/Remote-Tarball/Toolchain-Nachinstallation, Live-Verdrahtung
  der Screens Setup/Packs/Settings/Logs/Versions/Update, echte Tag- und
  GUI-Klicklaeufe), sind im README/RELEASE-PROCESS als Grenze bzw. offen
  gekennzeichnet statt als vorhanden beschrieben.

## Was der Builder pruefen muss

1. `git diff --stat main...HEAD` beruehrt nur `README.md`,
   `docs/RELEASE-PROCESS.md` und diesen Bericht.
2. Stichprobe der Zeilenangaben in den neuen Absaetzen; Dateien und
   Zeilenbereiche muessen im vollen Checkout existieren (im Sparse-Worktree
   sind 63 von 63 Referenzen gueltig; `setup_wizard/gui.py` ohne Zeilenangabe).
3. `README.md:536-537` und `docs/RELEASE-PROCESS.md:51-75` gegen den Stand von
   `main` (`00140292`) lesen; keine Aussage ueber nicht gemessene Funktionen.
4. `docs/RELEASE-PROCESS.md`-Gegenprobe (`scripts/install.sh --aktualisieren`
   in zwei Laeufen) bleibt wie dokumentiert; keine Ausfuehrung durch den Coder.

## Builder-Pruefung (2026-12-17)

- Diff `00140292..332e4062`: genau 3 Dateien, +244/-8 (`README.md` +114/-6,
  `docs/RELEASE-PROCESS.md` +21/-2, `reports/launcher/doku82-rest-report.md`
  +109/-0); keine ausfuehrbare Zeile, keine Aenderung an `launcher/`,
  `scummvm/`, `Cargo.toml`/`Cargo.lock`, `docs/LAUNCHER.md` oder
  `docs/LAUNCHER_PLAN.md`.
- Zeilenangaben: 71 Referenzen (63 eindeutige `Datei:Zeile`-Paare) aus
  `README.md` und `docs/RELEASE-PROCESS.md` per Skript gegen `332e4062` und
  `00140292` geprueft; alle Zieldateien vorhanden, alle Bereiche innerhalb der
  Dateilaenge, 0 tot, keine Korrektur noetig. Stichproben passen
  (`catalog.rs:436` `parse_catalog`, `:1048` `switch_version`,
  `patch.rs:386` `apply_chain`, `updater.rs:1005` `check_update_with`,
  `:2330` `rollback_with`, `platform_caps.rs:9` `enum Platform`,
  `screens.rs:273` `screen_for`, `app.rs:39` `available_on`).
- Tests: `cargo test --manifest-path launcher/Cargo.toml` rc=0, 260 bestanden,
  0 fehlgeschlagen (Lib 85, bin 96, `update_helper` 0, Integration 79,
  Doc-Tests 0). Der Sparse-Worktree hatte `LICENSES/` nicht ausgecheckt;
  `git sparse-checkout add LICENSES` behebt das lokal ohne Branch-Diff.
  Headless/Snapshot-Tests brauchten SwiftShader per `VK_ICD_FILENAMES` und
  `LD_LIBRARY_PATH` (`/opt/data/.playwright/chromium-1228/chrome-linux64`) und
  liefen danach gruen (`tests/smoke.rs` 4/4, `tests/snapshots.rs` 1/1).
- Build-Check: Slot-Worktree hat kein konfiguriertes `scummvm/fork/build-x11`;
  `flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1` im
  Haupt-Repo `/opt/data/local/comi-hd-repo/scummvm/fork/build-x11` auf `main`
  gefahren: rc=0 (nichts zu bauen; Branch beruehrt kein C++).
- Fremde uncommittete Aenderungen (`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`,
  `opencode.json`, `run/`) unberuehrt gelassen. Freigabe: Branch-Diff weiterhin
  genau die drei Dateien; keine Score-Zahl bewegt.
