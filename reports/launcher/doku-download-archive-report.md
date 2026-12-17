# Doku-Nachzug Plattenplatz-Pruefung und reservierte Archivnamen (`docs/LAUNCHER.md`)

Stand: 17.12.2026, Basis `main` = `e027e4cf` (Branchkopf beim Start von
`185df965` per Fast-Forward nachgezogen). Rolle coder: nur `docs/LAUNCHER.md`
und dieser Bericht geaendert; kein Build, kein `cargo check`/`cargo test`/
`cargo run`, keine Emulation, keine Messung.

## Ziel und Ergebnis

`docs/LAUNCHER.md` beschreibt den Stand `e027e4cf` (Merges `833a2a40`
download-space und `e027e4cf` archive-reserved-names): Plattenplatzpruefung
vor jedem Download (`check_space`) und Ablehnung Windows-reservierter
Archivnamen sowie Punkt/Leerzeichen am Segmentende. Alle im Diff genannten
`datei.rs:zeile`-Angaben wurden gegen `git show e027e4cf:<datei>` nachgezaehlt;
0 Abweichungen. Der Abschnitt `## Grenzen und Nicht-Ziele` blieb unveraendert,
weil seine Aussagen zur teilweisen UI-Verdrahtung weiterhin zutreffen.

## Geaenderte Zeilen in `docs/LAUNCHER.md`

| Zeile alt | Zeile neu | Aenderung |
| --- | --- | --- |
| 130 | 130 | Modulzeile `archive`: Windows-reservierte Namen (`CON`, `PRN`, `AUX`, `NUL`, `COM1`..`COM9`, `LPT1`..`LPT9`, auch mit Suffix) und Punkt/Leerzeichen am Segmentende ergaenzt; verschobene Zeilen `:149` -> `:167`, `:260` -> `:278`, neue Belege `:28`, `:38`, `:474`, `:501` und `reports/launcher/archive-reserved-report.md`. |
| 134 | 134 | Modulzeile `download`: Plattenplatzpruefung vor dem Netzversuch (`check_space`) ergaenzt; `download.rs:189` -> `:208` (`download_to`), neu `:192`, `:229`, `pipeline.rs:833`, `download_space.rs:19`, `:46` und `reports/launcher/download-space-report.md`. |
| 427 | 427-428 | Integrationstest-Suite `download_space` in die Aufzaehlung aufgenommen (Zeilenumbruch). |
| - | 436-444 | Neuer Bullet mit den gezielten Testbefehlen `./launcher/cargo.sh test --test download_space` und `./launcher/cargo.sh test --lib services::archive` inklusive Zeilenbelegen. |

## Gepruefte Zeilenangaben auf `e027e4cf`

| Datei:Zeile alt | Datei:Zeile neu | Inhalt laut `git show e027e4cf:<datei>` |
| --- | --- | --- |
| `archive.rs:1-2` | `archive.rs:1-2` | Moduldoku "Sichere Archive: ZIP und tar.gz ..." |
| `archive.rs:12` | `archive.rs:12` | `pub struct Limits {` |
| - | `archive.rs:28` | `fn is_windows_reserved(part: &str) -> bool {` |
| - | `archive.rs:38` | `fn safe_rel(name: &str, what: &str) -> Result<PathBuf, String> {` |
| `archive.rs:149` | `archive.rs:167` | `pub fn extract_zip(...)` |
| `archive.rs:260` | `archive.rs:278` | `pub fn extract_tar_gz(...)` |
| - | `archive.rs:474` | `fn safe_rel_rejects_windows_reserved_names_and_trailing_dot_or_space() {` |
| - | `archive.rs:501` | `fn extract_zip_rejects_windows_reserved_entry() {` |
| `download.rs:1-4` | `download.rs:1-4` | Moduldoku Download mit `.part` und Retry |
| `download.rs:189` | `download.rs:208` | `pub fn download_to(` |
| - | `download.rs:192` | `pub fn check_space(dest: &Path, size: u64) -> Result<(), String> {` |
| - | `download.rs:229` | `check_space(dest, size)?;` |
| - | `pipeline.rs:833` | `pub(crate) fn free_disk_bytes(path: &Path) -> u64 {` |
| - | `tests/download_space.rs:19` | `fn download_to_rejects_when_target_has_not_enough_space() {` |
| - | `tests/download_space.rs:46` | `fn check_space_accepts_when_enough_space_is_available() {` |

Abweichungen: 0.

## Offene Punkte

- UI-Anbindung der neuen Pruefungen liegt ausserhalb dieses Doku-Auftrags:
  `check_space` laeuft innerhalb von `download_to`, `safe_rel` innerhalb der
  Extraktionswege; Screens/Aufrufer wurden nicht geaendert.
- Builder-Pruefung im Folgelauf: `./launcher/cargo.sh check` (Quelltext
  unberuehrt, muss gruen bleiben) sowie Sichtung des Doku-Diffs. Optional die
  genannten gezielten Tests `./launcher/cargo.sh test --test download_space`
  und `./launcher/cargo.sh test --lib services::archive`.
- `reports/launcher/summary.md` wurde nicht angefasst (nicht Teil dieses
  Auftrags); keine Score-Zahl bewegt.
