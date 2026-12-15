# COMI Launcher Phase 2.1: Manifest- und State-Typen

Stand 2026-12-15, auf `main` aufbauend (`d98b6969`). Task 2.1 aus
`docs/LAUNCHER_PLAN.md:286-288`.

## Dateien

- `launcher/src/services/mod.rs`, `json.rs`, `manifest.rs`, `state.rs` (neu).
- Kein neues Crate im Launcher: eigener kleiner JSON-Leser/Schreiber in
  `json.rs` (unbekannte Felder werden toleriert, Pflichtfelder mit klarer
  Meldung abgelehnt). Ein Versuch, `serde`/`serde_json` als direkte
  Abhaengigkeiten aufzunehmen, scheiterte am Neubau der Rune-Bibliothek
  (OOM des Hosts bei ~1,5 GB frei); deshalb der eigene Leser.
- `manifest.rs`: `Asset` (URL, Groesse, SHA-256 mit Pruefung auf 64
  Hex-Zeichen), `parse_release` fuer `release.json` (Launcher plus
  Engine-Releases je Plattform), `parse_hd_packages` fuer `hd_packages.json`
  (Basis-/Patch-Pakete, `patch_from`, Bausteine). Schema-Version 1 wird
  verlangt.
- `state.rs`: `StateDoc` (Schema, `launcher_version`, `engine_version`,
  `hd_version`, `hd_path`, `components`, `patches`), `read_state`,
  `write_state_atomic` (tmp-Datei, `sync_all`, `rename`), `parse_state`.

## Tests

`cargo test --manifest-path launcher/Cargo.toml --bin comi-hd-launcher`:
18 Tests gruen (11 Shell/Layout + 5 neu: JSON-Roundtrip, kaputtes JSON,
Manifest gueltig, fehlende Pflichtfelder/kaputtes JSON/falsche Schemaversion/
schlechtes SHA/fehlendes `patch_from`, Asset-Pruefung, State-Roundtrip mit
unbekanntem Feld, Zustand nach zweitem Schreiben, kaputter Zustand mit
klarer Fehlermeldung, temporaere Datei verschwindet).

## Offene Punkte

- Task 2.2 (sichere Archive, Lock-Datei), 2.3 (Download mit Hash/Resume),
  2.4 (Patchkette), 2.5 (Komponentenmanager) folgen.
