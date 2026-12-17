# COMI Launcher: Plattenplatzpruefung beim Download

Stand 2026-12-17, Branch `download-space`.

## Ausgangslage

- `launcher/src/services/download.rs:189` `download_to` validierte URL-Schema,
  `size == 0` und SHA-256 (`:197-206`), legte danach den Elternordner an
  (`:206-209`) und begann dann mit `.part` und Retry-Schleife. Eine
  Plattenplatzpruefung gab es im Modul nicht.
- Messweg bestand bereits in `launcher/src/services/pipeline.rs:833`
  (`free_disk_bytes`, `df -Pk`, Spalte 3 in KiB mal 1024, ueber `existing_dir`
  `:813`), wurde aber nur im Full-Upscaler-Vorflug (`:863`) genutzt.
- Abnahmepunkt `reports/launcher/summary.md` (Zeile 74): Plattenplatzpruefung
  beim Download/Installieren `nicht gemessen`.

## Aenderung

- `launcher/src/services/pipeline.rs:833`: `free_disk_bytes` von privat auf
  `pub(crate)` gehoben, sonst unveraendert.
- `launcher/src/services/download.rs`: `free_disk_bytes` importiert; neue
  Funktion `check_space(dest: &Path, size: u64) -> Result<(), String>`. Sie
  ermittelt den freien Platz auf dem Dateisystem des Zielordners und liefert
  `Err("not enough disk space: need {size} bytes, {free} bytes free in {dir}")`,
  wenn `free > 0 && free < size`. Bei `df`-Fehler (0 Bytes) laeuft sie wie
  bisher weiter. `check_space` ist `pub`, damit der Integrationstest sie ohne
  Netzaufruf direkt aufrufen kann (minimale Sichtbarkeitsöffnung).
- `download_to` ruft `check_space(dest, size)?` nach `create_dir_all` und vor
  `part_path`/Netzversuch auf; bei zu wenig Platz entstehen weder `.part` noch
  Zieldatei.
- Keine Aenderung an `app.rs`, `screens.rs`, `install.rs`, `updater.rs`,
  Assets, Konfiguration oder Umgebungsvariablen.

## Tests

Neu: `launcher/tests/download_space.rs`

1. `download_to_rejects_when_target_has_not_enough_space` (Zeile 19):
   `download_to("https://example.invalid/x", &dest, u64::MAX / 2, ...)` liefert
   `Err` mit `not enough disk space`; `dest` und `part_path(&dest)` existieren
   danach nicht. Kein Netzaufruf (Abbruch vor `.part` und Agent-Anfrage).
2. `check_space_accepts_when_enough_space_is_available` (Zeile 46):
   `check_space(&dest, 1)` auf einem Tempdir liefert `Ok(())`.

## Builder-Pruefung

```
./launcher/cargo.sh check                                          # rc=0
./launcher/cargo.sh test --test download_space                     # 2/2, rc=0
./launcher/cargo.sh test --lib services::download                  # 6/6, rc=0
./launcher/cargo.sh test --test install_preflight                  # 3/3, rc=0
./launcher/cargo.sh test -- --skip theme::tests                    # rc=101 (snapshots, s. u.)
./launcher/cargo.sh test -- --skip theme::tests \
    --skip snapshots_match_with_pixel_tolerance                    # rc=0
```

Korrektur zur urspruenglichen Pruefzeile: Es gibt kein Integrationstarget
`--test download` (`error: no test target named download`, rc=101); die
Download-Modultests laufen als `--lib services::download` (6/6 gruen).

Hinweise: `smoke.rs` (4/4) braucht
`LD_LIBRARY_PATH=/opt/data/.playwright/chromium-1228/chrome-linux64` und
`VK_ICD_FILENAMES=.../vk_swiftshader_icd.json`; der Wrapper-Default
`/usr/lib/chromium/vk_swiftshader_icd.json` existiert hier nicht.
`snapshots_match_with_pixel_tolerance` scheitert vorbestehend an
`settings-640x400.png` (26,244 %, siehe `settings-state-report.md:58`,
Baseline absichtlich unangetastet); `home-640x400.png` 0,0000 %. Keine
Test-Assertion und keine Baseline wurde geaendert.
