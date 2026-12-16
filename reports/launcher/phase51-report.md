# COMI Launcher Phase 5.1: Update-Pruefung und Release-Metadaten

Stand 2026-12-16, Branch `launcher-update-check` von `origin/main`
(`0125bd88`). Auftrag Task 5.1 aus `docs/LAUNCHER_PLAN.md:362-365`. Kein Push,
kein Merge, keine Issue-Aenderung, keine UI-Sichtpruefung.

## Dateien

Neu:

- `launcher/src/services/updater.rs` — Update-Pruefung, Release-Erkennung,
  Plattform-/Asset-Auswahl, Versionsvergleich, Fehlerzustaende und
  injizierbarer HTTP-Transport (`Transport`/`UreqTransport`).
- `launcher/tests/update_check.rs` — 8 Fixture-Tests mit In-Memory-Transport.
- `reports/launcher/phase51-report.md` — dieser Befund.

Geaendert:

- `launcher/src/services/mod.rs` — `updater` exportiert.
- `launcher/src/services/manifest.rs` — `BuildMetadata`, `official_build` am
  Manifest sowie optional je Launcher-/Engine-Eintrag; Schema bleibt `1`,
  unbekannte Felder bleiben toleriert, fehlendes `official_build` gilt als
  `true` (bestehende Fixtures bleiben gueltig).
- `launcher/src/services/state.rs` — `StateDoc.official_build` gelesen
  (Default `true` fuer alte States), geschrieben und getestet.
- `launcher/src/services/install.rs`, `catalog.rs`, `engine_versions.rs`,
  `launcher/tests/engine_versions.rs` — `official_build` in bestehenden
  State-Konstruktoren erhalten/gesetzt.

## Verhalten

- **Erstweg Redirect:** `GET /<repo>/releases/latest` ohne Redirect-Following,
  Tag aus `Location` (`/releases/tag/<tag>`), dann direkt
  `/<repo>/releases/download/<tag>/release.json` (kein API-Aufruf).
- **API-Fallback:** `GET /repos/<repo>/releases?per_page=100`; filtert Drafts,
  fuer `Channel::Stable` zusaetzlich `prerelease` und Prerelease-Tags; fuer
  `Channel::Beta` werden Prereleases einbezogen. Hoechste SemVer-Version
  gewinnt. API-Asset `release.json` wird bevorzugt, sonst URL aus dem Tag
  gebaut.
- **Rate-Limit:** HTTP 429, 403 mit `x-ratelimit-remaining: 0` oder
  Rate-Limit-Body wird als `UpdateError::RateLimited` mit `retry_after`
  abgebildet. Im Beta-Kanal (API zuerst) faellt die Pruefung auf den Redirect
  zurueck; im Stable-Kanal ist der Redirect der Erstweg und die API nur der
  Fallback.
- **Metadaten:** `release.json` liefert Launcher- und Engine-Asset mit Version,
  URL, Groesse und SHA-256; `build.official_build` (plus `commit`, `ref`,
  `built_at`) wird gelesen und in `UpdateCheck.build` repraesentiert. Dev-Builds
  (`official_build=false`, lokal oder im Release) liefern `UpdateState::DevBuild`
  und kein Self-Update.
- **Plattform:** `Platform` modelliert OS/Arch (`windows-x64`, `linux-x64`,
  `macos-arm64`, ...) mit Alias-Keys (`linux`, `windows`, `macos`, `darwin-*`)
  und waehlt das passende Asset; fehlt eins, kommt
  `MissingPlatformAsset { component, platform, available }`.
- **Versionen:** SemVer-Vergleich inkl. Prerelease (`newer`, `same`, `older`);
  gleiche oder aeltere Releases ergeben `UpToDate`, kein Downgrade-Vorschlag.
- **Fehler:** `Offline`, `RateLimited`, `InvalidResponse`,
  `MissingPlatformAsset`, `HttpStatus`, `NoRelease`; jeweils mit stabilem
  `code()` und Klartext-`Display`.
- **UI:** Der bestehende Update-Screen hat bereits die Zustaende
  empty/running/error/success/disabled; keine UI-Aenderung und keine
  Sichtpruefung in diesem Task.

## Tests und Build

| Pruefung | Ergebnis |
| --- | --- |
| `./launcher/cargo.sh check` | rc=0 |
| `./launcher/cargo.sh test --test update_check` | 8 passed, 0 failed |
| `./launcher/cargo.sh test --bin comi-hd-launcher` | 91 passed, 0 failed |
| `./launcher/cargo.sh test --test engine_versions` | 3 passed, 0 failed |
| `./launcher/cargo.sh test --test version_catalog` | 4 passed, 0 failed |

Abgedeckte Fixture-Faelle in `launcher/tests/update_check.rs`: neuer Patch
(Launcher + Engine), gleiche Version, aeltere Version, Prerelease-Filter
(Stable vs. Beta), fehlendes Plattform-Asset (Launcher und Engine), Rate-Limit
mit Redirect-Fallback und Rate-Limit-Fehler, offline, kaputtes `release.json`
und kaputte API-Antwort, `official_build` aus Build-Metadaten (auch Top-Level-
und Eintrags-Flag), Plattform-Aliase und SemVer-Vergleich.

## Offene Punkte

- Die Live-Anbindung des Update-Screens an `updater::check_update_with` ist
  nicht Teil dieses Tasks; der Screen bleibt wie in Phase 3 statisch mit Demo-
  Zustaenden. Die Service-Ergebnisse (`UpdateState`, `VersionStatus`,
  `SelectedAsset`, `build.official_build`) sind dafuer vorbereitet
  (`launcher/src/services/updater.rs:220-274`).
- Release-Kanal und `official_build` im State werden vom Settings-/Update-Screen
  noch nicht gesetzt/gelesen (`launcher/src/screens.rs:154-176`); die
  Persistenz in `StateDoc` ist vorhanden.
- Echte GitHub-Antworten und Redirect-Ketten wurden nicht gegen das Netz
  geprueft (kein Netzwerk in Tests); der HTTP-Pfad ist ueber
  `UreqTransport` (`launcher/src/services/updater.rs:446-508`) injizierbar und
  die Fixture-Tests decken Redirect, API, Rate-Limit und Fehler ab.
- Task 5.2 (Self-Update-Helfer, Staging/Tausch/Rollback) baut auf den hier
  gelieferten Asset-Metadaten und `official_build` auf und ist noch offen.
