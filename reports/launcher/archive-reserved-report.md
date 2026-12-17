# COMI Archiv-Pruefung: Windows-reservierte Namen

## Ausgangslage (vorher)

- `launcher/src/services/archive.rs:28-53` `safe_rel(name, what)` lehnte nur leere
  Namen, NUL, absolute Pfade (`/`, `\`), Laufwerkspraefixe (`:`), `..`-Ausbruch und
  leere Pfade ab. Windows-reservierte Basisnamen (`CON`, `PRN`, `AUX`, `NUL`,
  `COM1`..`COM9`, `LPT1`..`LPT9`, auch mit Punkt/Suffix) sowie Segmente mit
  nachgestelltem `.` oder Leerzeichen wurden nicht geprueft.
- `safe_rel` wird von `extract_zip` (`:149`) und `extract_tar_gz` (`:260`) genutzt;
  `extract_engine_package` laeuft ueber diese Entpackwege.
- Bestehende Tests in `mod tests` (`:347`) deckten Pfadausbruch, absoluten Pfad,
  Symlink, Duplikate, Groessenlimits und tar-Links ab.
- Stand `reports/launcher/summary.md:117`: Self-Update-Paketvalidierung
  reservierte Namen `nicht gemessen`.

## Aenderung

- `safe_rel` prueft je Pfadsegment:
  - Segmentende `.` oder Leerzeichen -> Meldung `"... ends with dot or space"`.
  - Basis vor dem ersten Punkt in ASCII grossgeschrieben gegen die
    Windows-Reservierten-Liste (inkl. `COM1`..`COM9`, `LPT1`..`LPT9`) ->
    Meldung `"... uses a reserved Windows name"`.
- Helfer `is_windows_reserved`.
- Keine Aenderung an Entpackablauf, Limits, Symlink-/`..`-Regeln oder anderen
  Dateien.

## Tests (neu, `launcher/src/services/archive.rs` `mod tests`)

- `safe_rel_rejects_windows_reserved_names_and_trailing_dot_or_space`:
  Treffer `CON`, `com1.txt`, `dir/nul`, `dir/aux` (tar), `name.`, `name `;
  Nicht-Treffer `hd/objects/foo_0001.png`, `console.png`, `aux_1.png`,
  `de/readme.txt`, `nul_file.bin`, `com10.txt`.
- `extract_zip_rejects_windows_reserved_entry`: Ende-zu-Ende-Ablehnung von
  `build_zip(&[("CON", b"x", false)])` ohne Zielverzeichnis.

## Builder-Pruefung

- `./launcher/cargo.sh check`: rc=0.
- `./launcher/cargo.sh test --lib services::archive`: 5/5 gruen (inkl. der 2
  neuen Tests), rc=0.
- `./launcher/cargo.sh test --test smoke`: 4/4 gruen, rc=0 (Headless mit
  Puppeteer-SwiftShader per `VK_ICD_FILENAMES`/`LD_LIBRARY_PATH`, da der
  Wrapper-Pfad `/usr/lib/chromium/...` hier nicht existiert).
- Volle Suite `--no-fail-fast -- --skip theme::tests`: rc=0 ausser dem
  vorbestehenden `snapshots_match_with_pixel_tolerance` an
  `settings-640x400.png` (26,244 %, `settings-state-report.md:58`);
  `catalog_freshness` 5/5, `update_apply` 11/11, `update_rollback` 6/6,
  `self_build` 11/11, `engine_rollback` 4/4.
- `reports/launcher/summary.md:117` kann nach Messlauf auf den neuen Stand
  aktualisiert werden; keine Score-Zahl betroffen.
