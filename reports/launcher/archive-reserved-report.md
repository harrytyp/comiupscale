# COMI Archiv-Pruefung: Windows-reservierte Namen

## Ausgangslage (vorher)

- `launcher/src/services/archive.rs:29-53` `safe_rel(name, what)` lehnte nur leere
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

## Offene Punkte / Builder-Pruefung

- Builder-Lauf: `./launcher/cargo.sh check`, `./launcher/cargo.sh test --lib
  services::archive` und `./launcher/cargo.sh test --test smoke`.
- `reports/launcher/summary.md:117` kann nach Messlauf auf den neuen Stand
  aktualisiert werden; keine Score-Zahl betroffen.
