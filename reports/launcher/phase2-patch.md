# COMI Launcher Phase 2.4: Patch-Kette und HD-Pack-Pruefung

Stand 2026-12-15, Branch `launcher-patch`. Beim `git fetch` stand `origin/main`
auf `8217176a` (Phase 2.3) aufbauend auf `d115b7e1` (Phase 2.2). Der Branch
wurde von diesem aktuellen `origin/main` gezogen; `download.rs` und
`Cargo.toml` der laufenden 2.3-Arbeit wurden nicht angefasst. `sha2 = "0.10"`
war auf `origin/main` bereits durch 2.3 vorhanden (`launcher/Cargo.toml:10`);
2.4 fuegt keine weitere Abhaengigkeit hinzu.

## Dateien

- `launcher/src/services/patch.rs` (neu):
  - `parse_manifest` liest das Pipe-Format `Version | Dateiname | URL |
    Groesse | sha256`, ueberspringt Leer-/Kommentarzeilen und prueft die Felder
    (`launcher/src/services/patch.rs:33`). Die Reihenfolge bleibt wie im
    Manifest.
  - `apply_chain` fuehrt den `.patches`-Marker im Zielordner, ueberspringt
    bereits angewendete Dateinamen und wendet den Rest deterministisch an
    (`launcher/src/services/patch.rs:386`).
  - Vor dem Entpacken werden Groesse und ZIP-SHA-256 gegen das Manifest
    geprueft (`launcher/src/services/patch.rs:414-428`), danach entpackt
    `archive::extract_zip` in ein Arbeitsverzeichnis
    (`launcher/src/services/patch.rs:431`).
  - `verify_package` prueft jede entpackte Datei gegen `SHA256SUMS` im
    ZIP-Wurzelverzeichnis, lehnt falsche Hashes, fehlende Eintraege und
    Eintraege ohne Datei mit klarer Meldung ab
    (`launcher/src/services/patch.rs:218`).
  - `apply_verified` schreibt erst nach erfolgreicher Pruefung, sichert
    vorhandene Zieldateien fuer den Rollback und aktualisiert den Marker
    atomar; bei Fehler wird der vorherige Stand wiederhergestellt
    (`launcher/src/services/patch.rs:264`, `:280`).
  - Kein Netzwerkzugriff: die Paketbytes liefert ein Aufrufer-Callback
    (`launcher/src/services/patch.rs:389`); `apply_zip_bytes` ist ein
    Byte-Helfer fuer Tests/Aufrufer (`launcher/src/services/patch.rs:448`).

- `launcher/src/services/packcheck.rs` (neu):
  - `parse_hd_json`/`read_hd_json` lesen `hd.json` gemaess `docs/HD_PACKS.md`
    mit Pflichtfeldern `name`, `title`, `version`, `scale`, optionalen
    Video-/Zaehlerfeldern und Pruefung von `manifest_sha256`
    (`launcher/src/services/packcheck.rs:193`, `:261`).
  - `build_manifest`/`write_hd_json` zaehlen Raeume (Hintergruende mit
    `NNNN_`-Praefix), Objekte und Kostueme, erkennen die Skalierung aus den
    PNG-IHDR-Breiten und schreiben `hd.json` atomar mit eigenem SHA-256
    (`launcher/src/services/packcheck.rs:343`, `:460`, `:502`, `:539`).
  - `required_pngs`/`inspect_pack` melden fehlende Basisordner mit dem
    fehlenden Baustein als Namen (`backgrounds`, `objects`) und pruefen die
    PNG-Signatur (`launcher/src/services/packcheck.rs:358`, `:460`).
  - `validate_pack`/`check_pack` vergleichen Manifest und Verzeichnis
    (Raeume, Objekte, Kostueme, Skalierung, Videos, Sprachsuffix-Warnung)
    (`launcher/src/services/packcheck.rs:545`, `:612`).
  - `check_byod_pack` akzeptiert einen BYOD-Ordner mit eigenen gueltigen
    HD-PNGs ohne `hd.json` (`launcher/src/services/packcheck.rs:617`).
  - Kein Netzwerkzugriff; nur lokale Dateisystem- und JSON-Operationen.

- `launcher/src/services/mod.rs`: `packcheck` und `patch` registriert
  (`launcher/src/services/mod.rs:6-7`).

## Tests

Neue Tests (11), jeder Fall aus Task 2.4 hat einen eigenen Namen:

- `patch`:
  - `parses_patch_manifest_in_order_and_skips_comments`
  - `applies_patches_in_manifest_order_and_checks_sums`
  - `second_run_applies_zero_patches` (zaehlt 0 angewendete)
  - `wrong_file_hash_aborts_without_partial_apply` (vorher/nachher belegt)
  - `missing_sum_aborts_without_partial_apply`
  - `wrong_zip_hash_aborts_without_apply`
  (`launcher/src/services/patch.rs:569-706`)
- `packcheck`:
  - `writes_reads_and_checks_hd_json_with_counts`
  - `missing_base_folder_reports_component_name`
  - `accepts_byod_folder_with_own_hd_pngs`
  - `rejects_incomplete_byod_folder_with_named_reason`
  - `rejects_suspect_video_names_and_bad_manifest_hash`
  (`launcher/src/services/packcheck.rs:665-780`)

Testausgaben:

- `cargo check --manifest-path launcher/Cargo.toml`: Exit 0.
- `cargo test --manifest-path launcher/Cargo.toml --bin comi-hd-launcher`:
  Exit 0, `test result: ok. 40 passed; 0 failed; 0 ignored` (vorher 29 auf
  `origin/main`, davon 25 auf `d115b7e1`; +11 neue Tests, Untergrenze 32
  erreicht).
- `cargo run --manifest-path launcher/Cargo.toml -- --selftest`: Exit 0,
  `selftest ok: page=home elements=34`.
- `cargo run --manifest-path launcher/Cargo.toml -- --headless --page home
  --size 640x400 --out <tmp>`: Exit 0, PNG 1024556 Bytes, Signatur
  `89504e470d0a1a0a`.

Bauumgebung: `CARGO_TARGET_DIR=/opt/data/cache/rune-target-launcher`,
`CARGO_BUILD_JOBS=1`, `CARGO_PROFILE_DEV_DEBUG=0`, `CARGO_INCREMENTAL=0`.

## Offene Punkte

- 2.4 ist eine Service-Bibliothek; die Verdrahtung in Installationsfluss und
  UI folgt in Task 3.2. Die Patch-Paketbytes werden bewusst per Callback
  geliefert, damit `patch.rs` netzwerkfrei bleibt und `download.rs` nicht
  beruehrt.
- `hd.json` zaehlt zusaetzlich das optionale Feld `costumes`; bestehende
  Manifeste ohne dieses Feld bleiben lesbar.
- Keine sichtbare UI-Aenderung, kein neues `getenv`, kein neues `-D`, kein
  Push, kein Merge.

Naechster Schritt: Task 2.5 (On-Demand-Komponentenmanager) auf `origin/main`
aufsetzen und `patch`/`packcheck` anschliessend in Task 3.2 verdrahten.
