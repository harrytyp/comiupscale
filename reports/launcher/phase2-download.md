# COMI Launcher Phase 2.3: Download mit Hash, Resume, Retry

Stand 2026-12-15, auf `main` (`d115b7e1`). Task 2.3 aus
`docs/LAUNCHER_PLAN.md:293-296`.

## Dateien

- `launcher/src/services/download.rs` (neu): `download_to(url, ziel, groesse,
  sha256, optionen, fortschritt)`, `sha256_file`, `part_path`.
  Ablauf: `.part`-Datei, vorhandener Rest wird per `Range: bytes=N-` angefragt
  (Antwort 206 haengt an, 200 beginnt neu, 416 bei voller Datei gilt als
  fertig), `Content-Length` muss zur erwarteten Restgroesse passen, mehr Bytes
  als erwartet brechen ab, Fortschritts-Rueckruf kann abbrechen (`.part`
  bleibt fuer Resume), 5xx/429 und Netzfehler werden mit wachsendem Abstand
  wiederholt, 4xx brechen sofort ab. Nach voller Groesse wird SHA-256
  streamend ueber die `.part` gerechnet; erst bei Gleichheit wird sie auf das
  Ziel umbenannt, bei Hash- oder Groessenfehler wird die `.part` geloescht.
- `launcher/Cargo.toml`: `ureq = "3"` (ohne gzip, rustls-no-provider),
  `rustls = "0.23"` mit `ring`, `sha2 = "0.10"`. Diese Abhaengigkeiten
  aendern die Rune-Abhaengigkeiten nicht (kein Rune-Neubau, kein OOM).

## Tests

`cargo test --manifest-path launcher/Cargo.toml --bin comi-hd-launcher`:
29 Tests gruen, davon 6 neue in `services::download::tests` mit einem lokalen
HTTP-Server auf 127.0.0.1 (kein Netz):
1. Erfolg: Datei vollstaendig, `.part` weg, Anfrage mit User-Agent.
2. Falscher Hash und zu grosse Antwort: Fehler, weder Ziel noch `.part` da.
3. Zu kurze Antwort ohne Content-Length: Fehler „incomplete“, kein Ziel.
4. Zwei 500er, dann 200: Erfolg, genau drei Anfragen.
5. Abbruch mitten im Strom: `.part` bleibt, zweiter Lauf schickt `Range`,
   Ergebnis bytegleich; erste Anfrage ohne Range.
6. Server ignoriert Range (immer 200) mit alter `.part`: Neustart, Erfolg.

## Offene Punkte

- Task 2.4 (Patchkette, SHA256SUMS-Pruefung, hd.json/Packcheck), 2.5
  (Komponentenmanager) folgen.
