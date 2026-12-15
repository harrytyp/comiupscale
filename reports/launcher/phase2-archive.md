# COMI Launcher Phase 2.2: sichere Archive und Lock

Stand 2026-12-15, auf `main` (`c90318ee`). Task 2.2 aus
`docs/LAUNCHER_PLAN.md:289-292`.

## Dateien

- `launcher/src/services/archive.rs` (neu): `extract_zip`,
  `extract_tar_gz`, `Limits` (Eintraege, Gesamtgroesse, Einzelgroesse).
  Abwehr: absolute Pfade, `..`, Laufwerkspraefixe, NUL, Symlinks (ZIP ueber
  Unix-Attribute, tar Typ 1/2), doppelte Eintraege, verschluesselte ZIPs,
  Groessenlimits, Datenbereiche ausserhalb des Archivs. Entpackt in ein
  Nachbarverzeichnis `<ziel>.tmp-<pid>` und benennt erst bei Erfolg um; bei
  Fehler wird das Zwischenverzeichnis entfernt, das Ziel bleibt frei.
  ZIP: stored und deflate (flate2, kein Rune-Neubau), tar.gz ueber GzDecoder
  mit Groessenkappe.
- `launcher/src/services/lock.rs` (neu): `Lock::acquire` (create_new, Datei
  mit PID und Zeitstempel), `Drop` entfernt die Datei; Stale-Erkennung
  (toter PID unter /proc oder aelter als 3600 s oder unlesbar) uebernimmt
  alte Sperren.
- `launcher/Cargo.toml`: `flate2 = "1"` (Flate-Implementierung in Rust,
  aendert die Rune-Abhaengigkeiten nicht).

## Tests

`cargo test --manifest-path launcher/Cargo.toml --bin comi-hd-launcher`:
23 Tests gruen. Neu: guter ZIP entpackt; Pfadausbruch, absoluter Pfad,
Symlink, doppelter Eintrag, zu grosses Archiv und zweites Ziel werden
abgelehnt und hinterlassen kein Ziel; deflate-Eintrag entpackt; tar.gz
entpackt, Pfadausbruch und Link abgelehnt; Lock: zweiter Erwerb schlaegt
fehl, Drop gibt frei, toter/garbage/alter Lock wird uebernommen.

## Offene Punkte

- Task 2.3 (Download mit Hash/Resume/Retry), 2.4 (Patchkette, Packcheck),
  2.5 (On-Demand-Komponentenmanager) folgen.
