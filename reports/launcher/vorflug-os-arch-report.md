# Vorflug OS/Architektur und Express-Angebot

Stand: 17.12.2026. Rolle: Coder. Kein Build, kein `cargo check`/`cargo test`/`cargo run`, keine Emulation und keine Messung in dieser Rolle; Build und Testlauf fuehrt der Builder aus.

## Ausgangslage

- `docs/LAUNCHER_PLAN.md:69` verlangt im Vorflug auch OS/Architektur und bei fehlenden Mindestanforderungen eine klare Erklaerung mit Express-Angebot.
- `reports/launcher/summary.md:91` und `reports/launcher/phase63-report.md:11` fuehrten OS-/Architekturpruefung und Express-Fallback als nicht belegt; `check_preflight` pruefte nur GPU/Vulkan, RAM, Plattenplatz und Komponenten.
- `PreflightFacts` (`launcher/src/services/pipeline.rs:640`) hatte kein Plattformfeld, `message()` (`launcher/src/services/pipeline.rs:681`) nannte keinen Express-Fallback.
- Vorhandene Plattformkennung: `updater::Platform::host().id()` (`launcher/src/services/updater.rs:81,91,107`), z.B. `linux-x64`; `scripts/release_manifest.py:30` listet `linux-x64`, `windows-x64`, `macos-arm64`.

## Aenderungen

- `launcher/src/services/pipeline.rs`:
  - `PreflightFacts` (`:640`) traegt `pub platform: String`; `healthy()` (`:651`) setzt `"linux-x64"`; `preflight_facts()` (`:883`) setzt `crate::services::updater::Platform::host().id()`.
  - `PreflightReport` (`:673`) traegt `pub express_offered: bool` (`:677`), gesetzt als `!errors.is_empty()` (`:798`).
  - `check_preflight()` (`:695`) prueft zuerst `id: "platform"`, `label: "Betriebssystem/Architektur"` (`:701`); `ok` genau fuer `linux-x64`, `windows-x64`, `macos-arm64`; Detail nennt die erkannte Plattform, bei Fehler zusaetzlich die drei unterstuetzten; Fehlertext beginnt mit `Vorflug: nicht unterstuetzte Plattform ...`.
  - `message()` (`:681`) haengt bei Fehlern `" Stattdessen Express anbieten."` an; der Erfolgstext bleibt unveraendert.
- `launcher/tests/upscaler.rs`:
  - Bestehender Test `preflight_errors_appear_before_helper_is_started` (`:353`) nur auf fuenf Checks und IDs `["platform", "gpu", "ram", "disk", "components"]` angepasst; keine weitere Assertion geaendert.
  - Neu: `unsupported_platform_fails_and_offers_express` (`:409`): `linux-arm64` ergibt `ok == false`, `express_offered == true`, Fehler-/Detailtext und Express-Satz geprueft.
  - Neu: `healthy_platform_check_is_ok` (`:444`): `healthy().platform == "linux-x64"`, `ok == true`, `express_offered == false`, Plattform-Check und unveraenderter Erfolgstext geprueft.

## Offene Punkte / Builder-Hinweise

- Build und Test: `cargo test --test upscaler` (manifest `launcher/Cargo.toml`) muss rc=0 liefern; insbesondere die fuenf Vorflug-Checks in `preflight_errors_appear_before_helper_is_started` und die zwei neuen Tests.
- Der Check prueft die Host-Plattformkennung gegen die drei unterstuetzten Ziele aus `scripts/release_manifest.py`; weitere Build-Ziele sind nicht freigegeben.
- `express_offered` ist ein Berichts-/Meldungsfeld; die tatsaechliche Express-Umschaltung im UI ist nicht Teil dieses Auftrags.
