# COMI Launcher Phase 7.1: 4K-Videos von archive.org

Stand 2026-12-16, Branch `launcher-71` auf Basis lokalem `main` (`593646fb`).
Auftrag Task 7.1 aus `docs/LAUNCHER_PLAN.md:406-409`, Anforderungen `:77`.
Kein Scoring-Fortschritt, keine Aenderung ausserhalb `launcher/` und
`reports/launcher/`. Kein Push, kein Merge, kein Tag.

## Umsetzung

- `launcher/src/services/videos.rs` (neu, in `launcher/src/services/mod.rs`
  eingetragen):
  - `METADATA_URL` (`:17`) = `https://archive.org/metadata/COMI_4k`,
    `DOWNLOAD_BASE_URL` (`:18`) =
    `https://archive.org/download/COMI_4k`, Ziel `hd/videos` (`:19`, `:51`).
  - `VideoEntry` (`:22`) traegt `name`, `url`, `size`, optional `md5`,
    `length`, `width`, `height`.
  - `valid_video_name` (`:40`) akzeptiert nur `<SAN>.mp4` mit mindestens einem
    Grossbuchstaben/einer Ziffer und lehnt `../x.mp4`, `BBSAN.MOV` und
    `BBSAN.mp4.part` ab.
  - `parse_metadata` (`:136`) parst das `files`-Array, behaelt ausschliesslich
    `source=original` mit gueltigem Namen (keine `derivative`, keine Thumbs),
    verlangt eine positive Groesse und liest `size`/`width`/`height` als String
    oder Zahl. `md5` wird nur bei 32 Hex-Zeichen uebernommen.
  - `fetch_metadata` (`:150`) holt die Liste per `ureq`, prueft HTTP 200 und
    liefert bei Netz-/HTTP-/JSON-Fehlern klare Meldungen mit Praefix
    `video list:`; `fetch_default_list` (`:179`) nutzt die archive.org-URLs.
  - `ensure_video` (`:315`) laedt einzeln nach `<ziel>/hd/videos/<name>`:
    vorhandene Datei mit gleicher Groesse wird uebersprungen (0 Bytes, kein
    Request); abweichende vorhandene Datei bleibt unberuehrt und ergibt
    einen Fehler. Sonst Resume ueber `download::part_path` mit
    `Range: bytes=<n>-` (Muster `download.rs`, ohne zweiten allgemeinen
    Downloader), Groessenpruefung, MD5-Pruefung (abhaengigkeitsfreie
    Implementierung `md5_file` `:428`, nur bei vorhandenem Hash), atomares
    Umbenennen `.part` -> Ziel, Retry wie `DownloadOptions`. Bei MD5-Fehler
    wird die `.part` entfernt.
- `launcher/src/services/state.rs`:
  - Neues optionales State-Feld `videos` (`VIDEOS_FIELD` `:126`) als Objekt
    `Dateiname -> Status` (`geladen`/`vorhanden`). Schema bleibt `1`.
  - `parse_video_status` (`:149`), `read_video_status` (`:155`) und
    `write_video_status` (`:165`): fehlendes/`null`-Feld gilt als leere Map,
    bestehende State-Dateien bleiben lesbar; bestehende Felder und Schema
    bleiben beim Schreiben erhalten (`write_json_atomic` `:236`, gemeinsam mit
    `write_state_atomic` `:231`). `parse_state` toleriert das neue Feld wie
    bisher unbekannte Felder.
- `launcher/src/app.rs`:
  - `ExtrasUi` (`:348`) mit Liste, Auswahl (`BTreeSet`), Status aus State,
    Ziel-/State-Pfad, Metadaten-/Download-URL, Fortschritt (`VideoProgress`),
    Report (`VideoReport`) und Fehlern.
  - `ExtrasUi::production` (`:363`) liest `comi-hd-state.json` und leitet den
    Zielordner aus `hd_path` ab (fuer `.../hd` wird der Elternordner genutzt,
    damit `hd/videos` stimmt); `ExtrasUi::demo` (`:407`) liefert Fixture-Daten
    mit echten archive.org-Groessen und 2880x2160 fuer Demo/Headless-Pfade.
  - `refresh_list` (`:470`) holt die Liste, waehlt alle Eintraege vor und
    setzt klare Fehler; `download_selected` (`:494`) laedt die Auswahl
    (leere Auswahl bedeutet alle, Auswahl bleibt optional), ueberspringt
    vorhandene Dateien, aktualisiert Fortschritt/Report und schreibt den
    Status ueber `state::write_video_status`.
  - Aktions-Handler `extras_refresh_action` (`:590`) und
    `extras_download_action` (`:599`) nach Muster `engine_switch_action`.
- `launcher/src/screens.rs`:
  - `Page::Extras => extras(...)` (`:273`); der bisherige Demo-Screen wird
    durch `extras` (`:1508`) mit `extras_window` (`:1321`) ersetzt.
  - Liste zeigt Name, Groesse in Bytes und lesbar (z. B. MB), Aufloesung,
    Auswahlmarker, klickbares Umschalten (`toggle_selected`) und Status je
    Datei (aus `ExtrasUi.statuses`). `video-progress` (`:1385`) zeigt Datei
    i/n, Prozent und Bytes.
  - Fehler/Erfolg als `videos-error`/`videos-report` (`extras_feedback` `:1420`),
    Hinweis auf SD ohne Videos als `videos-sd-hint` (`:1411`) sowie im
    Empty-Text; Buttons `extras-download-button` (`:1537`) und
    `extras-refresh-button` (`:1544`) sind an die Handler gebunden.
  - Extras-Logs auf echte 2880x2160-Aufloesung und reale Groessen aktualisiert.
- `launcher/src/main.rs`: `video-scroll` in der Layout-Pruefung wie die
  bestehenden Scroll-Bereiche von der Cut-/Rect-Pruefung ausgenommen (`:502`).
- `launcher/tests/videos.rs` (neu, integriert mit lokalem `TcpListener` inkl.
  `Range`/`206`-Server, Muster `tests/version_catalog.rs`).

## Tests (Erfolgskriterium)

`cargo test --manifest-path launcher/Cargo.toml` muss gruen sein; neu sind
diese sieben Integrationstests in `launcher/tests/videos.rs` plus zwei Unit-Tests
in `videos.rs`:

1. `fixture_list_keeps_exactly_two_original_mp4_entries` (`:145`):
   Fixture mit 2 Original-MP4, 1 Derivative, 1 Thumbnail ergibt genau 2
   Eintraege (BBSAN.mp4 10 B, FG010GP.mp4 6 B, 2880x2160, MD5, lokale URL),
   Derivative/Thumbs werden gefiltert.
2. `video_name_rule_rejects_path_traversal_and_mov_extension` (`:177`):
   `../x.mp4` und `BBSAN.MOV` werden abgelehnt; `parse_metadata` filtert sie.
3. `download_resumes_part_and_second_run_downloads_zero_bytes` (`:192`):
   3-Byte-`.part` setzt per `Range: bytes=3-` zu 10 Bytes fort
   (`downloaded_bytes=7`), Datei liegt unter `hd/videos`, `.part` verschwindet;
   zweiter Lauf skipped, 0 Bytes, 0 Server-Requests.
4. `download_fresh_file_is_placed_under_hd_videos_and_bad_md5_is_rejected`
   (`:235`): frischer Download landet unter `hd/videos`; falscher MD5 ergibt
   `md5 mismatch` und keine Zieldatei/`.part`.
5. `existing_file_with_wrong_size_is_left_untouched_and_network_error_is_clear`
   (`:264`): vorhandene Datei mit falscher Groesse bleibt bytegleich und
   Fehler; nicht erreichbarer Server und HTTP 404 ergeben klare Meldung
   mit `video list`.
6. `state_video_status_roundtrips_without_schema_break` (`:306`):
   alter State ohne `videos` liefert leere Map; `write_video_status` erhaelt
   Schema und alle bestehenden Felder, `parse_state` liest ihn weiter,
   `read_video_status` liefert die Status-Map.
7. `extras_screen_dump_tree_shows_list_and_all_five_stages` (`:335`):
   `--dump-tree --page extras --state <empty|running|error|success|disabled>
   --size 1280x800` laeuft fuer alle fuenf Stages ohne Panik und enthaelt
   Liste (OPENING.mp4, 2880x2160), Groessen, Fortschritt, Fehler-/Erfolgskarte
   und beide Buttons; Empty zeigt den SD-Hinweis.
8. Unit-Tests in `videos.rs`: Namensregel (`:578`) und MD5-RFC-Vektoren
   (`:590`, `d41d8cd...`, `900150...`).

## Was der Builder pruefen muss

1. `cargo test --manifest-path launcher/Cargo.toml` (erwartet gruen, Exit 0).
2. Falls vorhanden zusaetzlich `./launcher/cargo.sh test` bzw. `./launcher/cargo.sh
   check`.
3. Headless-/Dump-Tree-Pfad: `./target/debug/comi-hd-launcher --dump-tree
   --page extras --state success --size 1280x800` und die vier weiteren
   Zustände; Elementbaum enthaelt `video-list-title`, `video-scroll`,
   `video-row-*`, `video-progress`, `extras-download-button`,
   `extras-refresh-button` sowie den SD-Hinweis ohne Videos.

## Offene Punkte / Hinweise

- Fuer diesen Coder-Lauf wurden keine Builds, keine Tests und keine
  Emulator-/Headless-Laeufe ausgefuehrt; die Tests werden vom Builder gefahren.
- Die echte archive.org-Antwort wurde gemaess Auftrag nicht neu abgerufen; die
  Fixture bildet die vorgegebene Liste (15 Original-MP4, `derivative`,
  Thumbnails) nach. Hashpruefung nutzt MD5 aus der Liste, da kein SHA-256
  vorhanden ist und keine neue Cargo-Abhaengigkeit eingefuehrt wurde.
- Die Klickpfad-Verdrahtung der Extras-Buttons ist ueber `on_press` an
  `extras_download_action`/`extras_refresh_action` gebunden; ein interaktiver
  GUI-Klick wurde nicht ausgefuehrt.

## Builder-Pruefung (2026-12-16)

- `./launcher/cargo.sh test` (entspricht `cargo test --manifest-path
  launcher/Cargo.toml`): Exit 0; 82 Lib-Unit-Tests, 93 Bin-Unit-Tests
  (inkl. der 2 neuen Videos-Unit-Tests), alle Integrationstests gruen
  (u. a. `tests/videos.rs` 7/7, `tests/smoke.rs` 4/4, `tests/snapshots.rs`
  1/1), insgesamt 235 bestanden, 0 fehlgeschlagen.
- `./launcher/cargo.sh check`: Exit 0.
- `--dump-tree --page extras --state <empty|running|error|success|disabled>
  --size 1280x800`: fuenf Laeufe je Exit 0, ohne Panik; Elementbaum enthaelt
  `video-list-title`, `video-scroll`, `video-row-*` (3 Zeilen),
  `video-progress`, `extras-download-button` und `extras-refresh-button`; bei
  `empty` zusaetzlich der SD-Hinweis.
- Fuer Headless-Laeufe im Build-Slot wurde der vorhandene SwiftShader-Vulkan-
  ICD samt `libvulkan.so.1` (Puppeteer-Chrome) per `VK_ICD_FILENAMES` und
  `LD_LIBRARY_PATH` genutzt, da das Hostsystem keinen systemweiten Vulkan-
  Treiber installiert hat. Das fehlende `LICENSES/`-Verzeichnis im sparse
  Worktree wurde lokal per `git sparse-checkout add LICENSES` verfuegbar
  gemacht; am Branch-Diff aendert beides nichts.
- C++-Build `flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1`:
  Exit 0. Der Slot-Worktree hat kein konfiguriertes `build-x11`; der Build lief
  daher im Haupt-Repo `/opt/data/local/comi-hd-repo/scummvm/fork/build-x11` auf
  `main` (Branch-Quelltext aendert kein C++).
- Stichprobe der Zeilenangaben in diesem Bericht gegen den Branch-Stand: keine
  Abweichung.
