# Build-/Emulationsbericht: Settings-Snapshot nachziehen

Stand: 17.12.2026, Branch `build/settings-snapshot`, Basis `origin/main`
`f04b12d6eeb3c1befc57eea46a717f66fbdfeb25` (Kopf beim Start nachgezogen,
`git rev-parse origin/main` = `f04b12d6`). Kein Code in `launcher/src/`, keine
Test-Assertion oder Toleranz geaendert.

## Ausgangslage

- `launcher/tests/snapshots.rs:140-148` (`check_snapshot`) erlaubt hoechstens
  1 % abweichende Pixel (Toleranz 24 je Kanal); die Settings-Baseline wird in
  Z. 155 geprueft.
- Settings-Screen wurde nach der Baseline geaendert (`4b0ada34`, `9030a8fe`);
  der fruehere Settings-Bericht hat die Baseline absichtlich stehen gelassen
  (`reports/launcher/settings-state-report.md:56-60`).
- Headless-Render braucht SwiftShader; das Wrapper-Default-ICD
  `/usr/lib/chromium/vk_swiftshader_icd.json` fehlt hier, daher benutzt:
  `VK_ICD_FILENAMES=/opt/hermes/tools/chromium-1254/chrome-linux64/vk_swiftshader_icd.json`
  `LD_LIBRARY_PATH=/opt/hermes/tools/chromium-1254/chrome-linux64`.

## Befehle und Ergebnisse

### 1. Roter Fall vor der Aenderung

```
VK_ICD_FILENAMES=/opt/hermes/tools/chromium-1254/chrome-linux64/vk_swiftshader_icd.json \
LD_LIBRARY_PATH=/opt/hermes/tools/chromium-1254/chrome-linux64 \
./launcher/cargo.sh test --test snapshots
```

- rc=101.
- `home-640x400.png: differing pixels 0.0000 %`.
- `snapshot settings-640x400.png differs from baseline: 26.244 % of pixels
  (limit 1 %)` (Testsuite bricht bei Settings ab, Logs wird nicht erreicht).
- Alte Baseline vorher nach `reports/launcher/snapshot-vorher/settings-640x400.png`
  kopiert (identischer SHA-256
  `15972d70d3cb4653d737bc29da85a1cfe7504339d43e375babae1b228ab4a32d`; nichts
  geloescht).

### 2. Neue Settings-Baseline erzeugt

Das im Auftrag genannte `cargo run -- ...` scheitert am Crate mit zwei Binaries
(`comi-hd-launcher`, `update_helper`); mit `--bin comi-hd-launcher`:

```
VK_ICD_FILENAMES=/opt/hermes/tools/chromium-1254/chrome-linux64/vk_swiftshader_icd.json \
LD_LIBRARY_PATH=/opt/hermes/tools/chromium-1254/chrome-linux64 \
./launcher/cargo.sh run --bin comi-hd-launcher -- \
  --headless --page settings --state running --size 640x400 \
  --out launcher/tests/snapshots/settings-640x400.png
```

- rc=0, `headless ok: page=settings state=running size=640x400`.
- Neue Datei: 1.024.556 Bytes, 640x400, 1.485 Farben, 256.000 von 256.000
  Pixeln nicht schwarz; SHA-256
  `b14a607eb51ca0c58d8510c74120b79bf4ac5549766fb17783dace27565bc611`.
- Plausibilitaet: kein leeres Bild, Groesse 640x400; Inhalt entspricht dem
  unveraenderten Settings-Screen-Render (deterministisch, siehe unten). Keine
  ueberlappenden Texte im aktuellen Render festgestellt (Renderer-Layout aus
  `launcher/src/` unangetastet; Baseline ist der direkte Headless-Render).
- Abweichung alt gegen neu (Toleranz 24): **26,2437 %** (deckt sich mit den
  26.244 % des roten Laufs).
- Abweichung neu gegen frischen zweiten Render (Toleranz 24): **0,0000 %**,
  Dateien sogar byteidentisch (gleicher SHA-256).

### 3. Snapshot-Test nach Baseline-Update

```
VK_ICD_FILENAMES=... LD_LIBRARY_PATH=... ./launcher/cargo.sh test --test snapshots
```

- rc=101.
- `home-640x400.png: differing pixels 0.0000 %`
- `settings-640x400.png: differing pixels 0.0000 %` (Settings-Baseline jetzt
  gruen, Limit 1 % eingehalten)
- `setup-error-390x844.png: differing pixels 0.0000 %`
- danach rot ausserhalb des Settings-Umfangs:
  `snapshot logs-640x400.png differs from baseline: 2.048 % of pixels (limit 1 %)`.
  Die Logs-Baseline ist seit `9a0ef816` (Logs-Vorschau, bereits in
  `reports/launcher/logs-vorschau-ui-report.md` als Kandidat mit 2,048 %
  vermerkt) veraltet. Laut Auftrag bleibt `launcher/tests/snapshots/` ausser
  der einen Settings-Baseline unangetastet; daher wurde die Logs-Baseline nicht
  neu erzeugt. Der Render von `logs-640x400.png` ist deterministisch und
  byteidentisch mit `reports/launcher/logs-vorschau-ui-640x400.png`.
- `git status --short launcher/tests/snapshots` meldet nur
  `M launcher/tests/snapshots/settings-640x400.png`; die uebrigen sechs PNGs
  sind bytegleich/unveraendert.

### 4. Voller Launcher-Testlauf

`LICENSES/` ist im Checkout vorhanden (`OFL-Cinzel.txt`, `OFL-EBGaramond.txt`),
daher ohne `--skip theme::tests`:

```
VK_ICD_FILENAMES=... LD_LIBRARY_PATH=... \
./launcher/cargo.sh test --no-fail-fast
```

- rc=101.
- 31 Test-Binaries (3 unittests + 28 Integrationstests) plus Doc-tests = 32
  Ergebnisbloecke; **356 passed, 1 failed, 0 ignored**.
- Einziger roter Fall: `tests/snapshots.rs::snapshots_match_with_pixel_tolerance`
  (Logs-Baseline 2,048 %, s. o.). Settings selbst ist 0,0000 %.
- Alle uebrigen Targets gruen (passed/0 failed):
  - `src/lib.rs` 88, `src/main.rs` 100, `src/bin/update_helper.rs` 0
  - `catalog_freshness` 5, `component_repair` 3, `download_space` 2,
    `engine_rollback` 4, `engine_versions` 3, `home_status` 8,
    `install_preflight` 3, `log_preview` 4, `logs_vorschau_ui` 8, `music` 5,
    `packs_state` 8, `pipeline_components` 6, `play_button` 8,
    `repair_button` 8, `report_buttons` 8, `self_build` 11,
    `settings_state` 8, `smoke` 4, `state_fields` 4, `update_apply` 11,
    `update_button` 13, `update_check` 8, `update_rollback` 6, `upscaler` 8,
    `version_catalog` 4, `versions_sicht` 1, `videos` 7
  - `snapshots` 0 passed / 1 failed; Doc-tests 0 passed / 0 failed.

## Aenderungen im Branch

- `launcher/tests/snapshots/settings-640x400.png` (neue Baseline)
- `reports/launcher/snapshot-vorher/settings-640x400.png` (Vorher-Kopie)
- `reports/launcher/build-settings-snapshot-report.md` (dieser Bericht)

Kein `launcher/src/`, kein `launcher/tests/*.rs`, keine weitere Baseline,
keine Assets, kein `scummvm/`/`third_party/`/`psp/`/`getenv`/`-D`/`LICENSES/`.
Fremde Arbeitsbaum-Aenderungen (`scummvm/.../FixFiles.bat`, `opencode.json`,
`run/`) wurden nicht angefasst.

## Offene Punkte

- `launcher/tests/snapshots/logs-640x400.png` bleibt die bekannte veraltete
  Baseline aus `9a0ef816` (2,048 % Abweichung, Kandidat
  `reports/launcher/logs-vorschau-ui-640x400.png`). Fuer ein `snapshots` rc=0
  muesste diese Baseline in einem eigenen, freigegebenen Umfang nachgezogen
  werden; innerhalb dieses Auftrags war nur die Settings-Baseline erlaubt.
