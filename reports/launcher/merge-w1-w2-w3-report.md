# Merge-Bericht: w1/w2/w3 auf main und Logs-Snapshot

Rolle: build. Basis beim Start: `origin/main` `cbf59446`. Build-Branch:
`build/merge-w1-w2-w3`.

## Merges auf den Build-Branch

Die drei Coder-Branches aendern disjunkte Dateien; `git merge --no-ff` lief ohne
Konflikt:

- `doku-launcher-neuheiten` `90be203d` -> Merge `f7f5b1a8`:
  `docs/LAUNCHER.md`, `reports/launcher/doku-neuheiten-report.md`.
- `setup-spielordner` `ce9479aa` -> Merge `466a0c24`:
  `launcher/src/app.rs`, `launcher/src/platform/mod.rs`,
  `launcher/src/screens.rs`, `launcher/tests/setup_spielordner.rs`,
  `reports/launcher/setup-spielordner-report.md`.
- `updater-paketvalidierung` `0824da0b` -> Merge `54d70e08`:
  `launcher/src/services/updater.rs`, `launcher/tests/update_apply.rs`,
  `reports/launcher/updater-paketvalidierung-report.md`.

Hinweis: Waehrend der Pruefung wurde `origin/main` von parallelen Merge-Lanes auf
`ef780e5e` fortgesetzt (`6345e74f` setup-spielordner, `0a1c7031`
updater-paketvalidierung, `ea50ee5a` extras-layout, `ef780e5e` hd-path-ini).
Der Build-Branch wurde danach konfliktfrei per `--no-ff` mit `origin/main`
zusammengefuehrt (`fc1c536b`). Die Ergebnisse unten nennen den geprueften
Drei-Branch-Stand vor dieser Uebernahme und den Endstand danach.

## Befehle und Ergebnisse

Umgebung fuer alle Cargo-Laeufe:
`VK_ICD_FILENAMES=/opt/hermes/tools/chromium-1254/chrome-linux64/vk_swiftshader_icd.json`,
`LD_LIBRARY_PATH=/opt/hermes/tools/chromium-1254/chrome-linux64`, `-j1`.

| Befehl | rc | Ergebnis |
| --- | --- | --- |
| `./launcher/cargo.sh check -j1` (Endstand) | 0 | ok |
| `./launcher/cargo.sh test -j1 --test setup_spielordner --test update_apply` (Endstand) | 0 | `setup_spielordner`: 9 passed, 0 failed; `update_apply`: 14 passed, 0 failed (11 bestehende + 3 neue Faelle) |
| `./launcher/cargo.sh test -j1 --lib` (Drei-Branch-Stand) | 0 | 93 passed, 0 failed |
| `./launcher/cargo.sh test -j1 --lib` (Endstand) | 0 | 96 passed, 0 failed |
| `./launcher/cargo.sh test -j1 --test snapshots -- --nocapture` (Endstand) | 0 | 1 passed, 0 failed; alle sechs Snapshots 0.0000 % |
| `./launcher/cargo.sh test -j1 --no-fail-fast` (Drei-Branch-Stand, vor Baseline-Update) | 101 | 394 passed, 2 failed, 0 ignored (35 Suites) |
| `./launcher/cargo.sh test -j1 --no-fail-fast` (Drei-Branch-Stand, nach Baseline-Update) | 101 | 395 passed, 1 failed, 0 ignored (35 Suites) |
| `./launcher/cargo.sh test -j1 --no-fail-fast` (Endstand nach `origin/main`-Uebernahme) | 0 | 402 passed, 0 failed, 0 ignored (35 Suites) |
| `PYTHONPATH=/opt/data/home/.local/lib/python3.14/site-packages python3 tests/test_launcher_contract.py` | 0 | 8 Tests, alle ok |

Der Vertragstest brauchte `pyfiglet` aus dem Benutzer-Python
(`/opt/data/home/.local/lib/python3.14/site-packages`).

## Logs-Snapshot

Render: `--headless --page logs --state success --size 640x400` (rc=0; zweimal
bytegleich, deterministisch). Vergleich gegen die alte Baseline
`launcher/tests/snapshots/logs-640x400.png`:

- Anteil: 2,0480 % der Pixel (5243 von 256000) ueber Kanaltoleranz 24, Limit 1 %;
  ohne Toleranz 6802 Pixel (2,6570 %).
- Region: Rechteck x 32..607, y 191..307; sieben Textzeilenbaender
  y 191-203, 210-222, 228-240, 246-258, 264-275, 282-293, 301-307.
  Links (x 32..258) stehen die alten sieben Demo-Logzeilen, rechts
  (x 577..607) die neuen Status-Labels "fehlend".
- Ursache: Die gemergte Log-Vorschau (`9a0ef816`, auf `main` nach der Baseline
  `9043455a`; Dienst `af9ece63`) ersetzt auf `screens.rs::logs()` den alten
  `log_window`-Demotext durch `log_preview_window(&state.report.logs, compact)`
  mit vier Logquellen (`Launcher-Log`, `Pipeline-Log`, `hd_state.log`,
  `Engine-Log`) und rechtsstehendem Zustand. Der Diff passt genau zu dieser
  Karte. Keiner der drei gemergten Coder-Branches aendert `logs()`.

Der Unterschied ist damit vorbestehend und erklaert; die Baseline wurde auf den
neuen Render nachgezogen (`5405d6fb`). Gegenprobe: alle sechs Snapshots 0.0000 %,
insbesondere `logs-640x400.png: differing pixels 0.0000 %`.

## Rote Faelle

1. `tests::every_screen_state_and_size_fits_without_overlap`
   (`launcher/src/main.rs:511`): `extras empty 1280x800: app/screen-body outside
   window rect=[24.0, 138.20313, 1232.0, 936.6094]` (Unterkante 936.61 > 800).
   Vorbestehend aus `extras-layout`, nicht in den drei gemergten Branches und
   hier nicht angefasst. Auf dem Endstand nach der `origin/main`-Uebernahme
   (dort ist `extras-layout` `f49b32b6` bereits enthalten) gruen.
2. `snapshots_match_with_pixel_tolerance` (`launcher/tests/snapshots.rs:144`):
   `logs-640x400.png` 2,048 % (Limit 1 %). Vorbestehende Log-Vorschau-Aenderung
   gemaess Abschnitt oben; mit nachgezogener Baseline 0.0000 %, kein roter Fall
   mehr.

Auf dem Drei-Branch-Stand bleibt nach Baseline-Update nur der bekannte
Extras-Layout-Fall rot (395 passed, 1 failed).

## Doku-Stichprobe (`docs/LAUNCHER.md`)

Drei neue Datei:Zeile-Angaben gegen den Doku-Branch-Stand `90be203d` und den
Endstand geprueft, alle drei passen:

- `launcher/src/services/pipeline.rs:640-648` -> `pub struct PreflightFacts` mit
  Plattform-, Vulkan-, RAM-, Plattenplatz- und Komponentenfeldern.
- `launcher/src/app.rs:213-230` -> `pub struct EngineUi` mit Katalog, Pfaden,
  installierter/ausgewaehlter Version, Report und Fehler.
- `launcher/src/services/engine_versions.rs:768-786` -> `pub fn switch_engine`
  mit Download-Schliesser und Aufruf von `switch_engine_with`.

Hinweis: Die `screens.rs`-Zeilenangaben der Doku beziehen sich auf den
Doku-Branch-Stand; auf dem kombinierten Baum verschiebt der gemergte
Setup-Block sie (z. B. `logs` `1295-1408` -> `1439-1553`). Die Doku wurde im
Auftrag nicht umgeschrieben.

## Diff-Umfang

`git diff origin/main..HEAD --stat` (Endstand): nur
`docs/LAUNCHER.md` (+113/-44), `launcher/tests/snapshots/logs-640x400.png`,
`reports/launcher/doku-neuheiten-report.md` (+79) und dieser Pruefbericht.
Keine Aenderung an `scummvm/`,
`third_party/`, `psp/`, `src/`, Assets, `tools/oracle/`, Snapshots ausser dem
begruendeten Logs-Baseline-PNG, kein neues `getenv`/`std::env::var`/`-D`.
Setup- und Updater-Branch-Dateien sind bereits durch die parallelen Merges auf
`origin/main`.

## Merge-Entscheidung

- `doku-launcher-neuheiten`: **Ja** (nur Doku/Bericht, Stichprobe passt, keine
  Testaenderung).
- `setup-spielordner`: **Ja** (`setup_spielordner` 9/0, kein neuer roter Fall
  ausserhalb des bekannten Extras-Falls).
- `updater-paketvalidierung`: **Ja** (`update_apply` 14/0, voller Lauf ohne
  Zusatzfehler).
- Logs-Baseline `5405d6fb`: nachgezogen, Gegenprobe 0.0000 %.
- Build-Branch `build/merge-w1-w2-w3` nach diesem Bericht auf `main`/`origin`
  gepusht (Fast-Forward, `main=origin`).
