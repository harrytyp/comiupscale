# COMI Launcher Phase 7.2: OST-Import mit ffmpeg on demand

Stand 2026-12-16, Branch `launcher-72` auf Basis lokalem `main` (`e67f6c38`).
Auftrag Task 7.2 aus `docs/LAUNCHER_PLAN.md:410-413`, Anforderungen
`docs/LAUNCHER_PLAN.md:79`. Der Branch enthaelt **6 Commits** ab `e67f6c38`
(fruehere Done-Marke nannte faelschlich 5). Keine Builds, keine Tests und keine
Emulatorlaeufe ausgefuehrt (Rolle coder). Kein Push, kein Merge, kein Tag,
keine Aenderung an `tools/music_map/`, `setup_wizard/` oder den gesperrten
Launcher-Dateien.
Abweichung zur getenv-Aussage: `launcher/src/services/music.rs:128` liest
`std::env::var_os("PATH")`, um den ffmpeg-Cache vorne an den PATH des
`convert_ost.py`-Kindprozesses zu setzen. Das ist kein Secret und kein
Konfigurationspfad; ein Umbau erfolgte nicht.

## Umsetzung

- `launcher/src/services/state.rs`:
  - Optionales State-Feld `music` (`MUSIC_FIELD` `:193`), Schema bleibt `1`.
  - `MusicState` (`:196`) mit `status`, `covered`, `missing`, `total`,
    `ost_dir`.
  - `parse_music_state` (`:250`), `read_music_state` (`:256`),
    `write_music_state` (`:282`): fehlendes oder `null`-Feld gilt als leer,
    bestehende State-Dateien bleiben lesbar; beim Schreiben bleiben alle
    anderen Felder und der Schema-Wert erhalten.
- `launcher/src/services/music.rs` (neu, in `services/mod.rs` eingeordnet):
  - `parse_map` (`:51`) / `read_map` (`:69`) lesen die Cue->OST-Zuordnung aus
    `hq_music_map.json` (Eintrag braucht nicht-leeres `ost`).
  - `ost_source_for` (`:75`) findet FLAC/MP3-Kandidaten mit Unterstrich- und
    Leerzeichen-Schreibweise wie `convert_ost.py`; `analyze_coverage` (`:91`)
    zaehlt Cues mit gefundener OST-Quelldatei als abgedeckt
    (`total`, `covered`, `missing`).
  - `ensure_ffmpeg` (`:104`) ruft ausschliesslich
    `components::ensure_feature(..., Feature::MusicFfmpeg, ...)` auf und
    liefert die Cache-Verzeichnisse fuer den Kindprozess-PATH. Keine eigene
    Konvertierung, keine Aenderung an `convert_ost.py`.
  - `import_ost` (`:163`) prueft Ordner und Skript, berechnet die Abdeckung,
    stellt ffmpeg on demand sicher, startet
    `python3 convert_ost.py <ost_dir> <game_dir>` per `Command` (ohne Shell,
    mit ffmpeg-Cache vorne im PATH), und schreibt danach Status sowie
    `covered`/`missing`/`total`/`ost_dir` in das optionale State-Feld. Die
    vorhandenen WAV-Skip-Regeln bleiben im unveraenderten `convert_ost.py`.
  - `load_ffmpeg_specs` (`:214`) liest die ffmpeg-Spec unveraendert aus
    `setup_wizard/pipeline_components.json` fuer `Feature::MusicFfmpeg`;
    `repo_root` (`:219`) findet die Repo-Marker, `default_python` (`:239`)
    waehlt `python3` bzw. `python`.
- `launcher/src/app.rs`:
  - `ExtrasUi` (`:353`) traegt zusaetzlich `music: Option<MusicState>`,
    `music_path: TextEdit`, `music_report` und `music_error`; `production`
    liest das Musik-Feld aus `comi-hd-state.json`, `demo` zeigt ein
    Fixture-Ergebnis mit 68 von 125 Cues und Status `konvertiert`.
  - `ExtrasUi::import_music` (`:610`) baut die Anfrage mit Repo-Map,
    Repo-Skript, OST-Ordner aus dem Pfadfeld, Spielordner und State-Pfad,
    laedt die ffmpeg-Specs und uebergibt einen Download-Fetcher an
    `music::import_ost`; Ergebnis oder Fehler landen zusaetzlich im UI.
  - `extras_music_action` (`:1070`) setzt den Stage-Zustand wie die
    bestehenden Extras-Aktionen. Der Video-Teil bleibt unveraendert.
- `launcher/src/screens.rs`:
  - `extras_music_card` (`:1917`) zeigt Titel, Pfadfeld
    (`music-path-field` `:1963`/`:1991`), Abdeckungstext
    `<covered> von <total> Cues` (`music-coverage` `:1948`), Status
    (`music-status`), optional Report/Fehler und Knopf
    `Musik-Import starten` (`music-import-button` `:1976`/`:1999`).
    Desktop: Feld und Knopf in einer Zeile; kompakt: Feld darueber, Knopf
    darunter. Die Karte ist in beiden Extras-Layouts nach der Video-Karte
    eingehaengt; die Video-Karte selbst ist unveraendert.

## Tests (nicht ausgefuehrt; Builder fuehrt aus)

`launcher/tests/music.rs` (neu):

1. `fixture_map_with_two_ost_files_reports_two_of_three_cues` (`:101`):
   Fixture-Map mit 3 Cues und 2 vorhandenen OST-Dateien ergibt exakt
   `total=3, covered=2, missing=1`.
2. `import_runs_convert_script_updates_music_state_and_keeps_existing_wav`
   (`:122`): echter unveraenderter `convert_ost.py` in
   Fixture-Kopie mit Fixture-Map, Fake-`ffmpeg` als Cache-Kommando und
   echten Dateien: ffmpeg wird genau einmal ueber
   `Feature::MusicFfmpeg` geladen, Abdeckung 2 von 3, neues WAV ist
   `FAKE-WAV`, vorhandene WAV bleibt bytegleich `USER-KEEP-WAV`, State-Feld
   `music` enthaelt Status `konvertiert` und Zahl 2, Schema bleibt `1`, alle
   alten State-Felder bleiben gleich, keine `.tmp`-Datei.
3. `missing_ffmpeg_reports_clear_error_without_panicking` (`:195`): leere
   Spec-Liste ergibt klare Meldung mit `ffmpeg`; ffmpeg-Spec mit fehlgeschlagenem
   Download ergibt Meldung mit `ffmpeg` und `music-ffmpeg`; kein WAV/State-
   Eintrag, keine Panik.
4. `repo_music_map_has_125_cues_and_stays_unchanged` (`:235`):
   `tools/music_map/hq_music_map.json` hat 125 Cues; SHA-256 vor und nach dem
   Lesen identisch
   `efee430c8e9684f826927bf802f7594b39e9489aa365a82a746555baa9c5f4d2`.
5. `extras_dump_tree_shows_music_import_controls` (`:252`):
   `--dump-tree --page extras --state success --size 1280x800` enthaelt
   `music-card`, `music-title`, `music-path-field`, `music-coverage`,
   `music-status`, `music-import-button` und `68 von 125 Cues`.

Repo-Zahlen: `hq_music_map.json` hat 125 Cue-Eintraege und 68 eindeutige
OST-Spuren; beide Repo-Dateien unter `tools/music_map/` sind unveraendert.

## Was der Builder pruefen muss

1. `cargo test --manifest-path launcher/Cargo.toml` (erwartet gruen, Exit 0;
   neu `launcher/tests/music.rs`).
2. Falls vorhanden zusaetzlich `./launcher/cargo.sh test` bzw. `./launcher/cargo.sh
   check`.
3. Headless-/Dump-Tree-Pfad:
   `target/debug/comi-hd-launcher --dump-tree --page extras --state success --size 1280x800`
   sowie die uebrigen Stages; Layout-Pruefung deckt die neue Musik-Karte mit
   ab (Kompakt- und Desktop-Groesse).
4. Fachlicher Hinweis: Der Repo-Eintrag `ffmpeg` in
   `setup_wizard/pipeline_components.json` ist weiterhin
   `unvollstaendig`; deshalb liefert ein echter Import bis zur Vervollstaendigung
   der Spec eine klare Fehlermeldung aus `feature_specs` und laedt nichts.
   Die Fixture-Tests liefern eine vollstaendige ffmpeg-Spec ueber
   `MusicRequest::ffmpeg_specs` (inklusive Fake-Kommando statt echtem ffmpeg).
   Falls der Builder zusaetzlich einen echten Importlauf pruefen will, muss
   die ffmpeg-Spec in einer Testkopie vollstaendig sein; das Repo-Manifest
   wurde bewusst nicht angefasst.

## Builder-Pruefung (Build/Emulation)

Stand 2026-12-17, Branch `launcher-72`:

- Compile-Korrektur (minimal, keine Musik-Logik geaendert):
  `music.rs:116` Closure-Typ `|dir: &PathBuf|`, `app.rs:622` Rueckgabetyp des
  Closures `Result<MusicImportReport, String>`, `tests/music.rs:204`
  `game_dir: game_dir.clone()`.
- `./launcher/cargo.sh test`: rc=0, 248 Tests bestanden, 0 fehlgeschlagen
  (gegenueber 243 auf `main` genau die 5 neuen Tests aus `tests/music.rs`,
  alle gruen; alle uebrigen Suites gruen). Fuer die 4 Headless-Smoke-Tests
  wurde das vorhandene SwiftShader-ICD (`vk_swiftshader_icd.json` +
  `LD_LIBRARY_PATH`) genutzt, da das System keinen Vulkan-ICD vorhaelt; fuer
  `theme::tests::fonts_load_and_have_licenses` wurde `LICENSES/` lokal in den
  Sparse-Checkout des Slot-Worktrees aufgenommen (Dateien unveraendert).
- `./launcher/cargo.sh check`: rc=0.
- `--dump-tree --page extras --state <empty|running|error|success|disabled>
  --size 1280x800`: alle fuenf rc=0, keine Panik; im `success`-Baum
  `music-card`, `music-title`, `music-path-field`, `music-coverage`,
  `music-status`, `music-import-button` und `68 von 125 Cues` vorhanden.
- Build-Check: Im Slot-Worktree ist kein `build-x11` konfiguriert; daher
  `flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1` in
  `/opt/data/local/comi-hd-repo/scummvm/fork/build-x11` (main) gefahren,
  rc=0.
- `tools/music_map/hq_music_map.json` unveraendert
  (SHA-256 `efee430c...`), keine Cargo-Abhaengigkeit ergaenzt; Aenderungen
  nur unter `launcher/` und `reports/launcher/`.
