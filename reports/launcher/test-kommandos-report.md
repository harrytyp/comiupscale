# Launcher-Testkommandos: SwiftShader-Erkennung und default-run

## Ausgangslage

- `launcher/cargo.sh:18` setzte `VK_ICD_FILENAMES` fest auf
  `/usr/lib/chromium/vk_swiftshader_icd.json`; dieser Pfad existiert auf dem Host nicht.
- Belegte Builder-Laeufe: `--test smoke` war ohne Env rc=101 ("no GPU adapter", Laeufe
  20261217-224841 und 20261217-224152). Mit vorhandenem SwiftShader-ICD ueber
  `VK_ICD_FILENAMES` plus `LD_LIBRARY_PATH` auf denselben Ordner rc=0, 4 bestanden.
  Ein Smoke-Lauf auf `/usr/lib/chromium/vk_swiftshader_icd.json` scheiterte in
  20261217-142632 ebenfalls mit rc=101.
- `launcher/Cargo.toml` hatte kein `default-run`. Beide Binaries
  (`comi-hd-launcher`, `update_helper`) machten
  `./launcher/cargo.sh run -- --selftest` mehrdeutig: rc=101 in 20261217-142632;
  mit `--bin comi-hd-launcher` rc=0 (`selftest ok: page=home elements=34`).

## Aenderungen

- `launcher/cargo.sh`: Nur wenn `VK_ICD_FILENAMES` leer ist, wird der erste
  existierende Kandidat gewaehlt (fester Systempfad sowie uebliche
  Chromium-/Playwright-/Puppeteer-Orte unter `/opt/...`). Liegt
  `libvk_swiftshader.so` im selben Ordner, wird dieser Ordner vorne an
  `LD_LIBRARY_PATH` gestellt, sofern er dort noch nicht enthalten ist. Wird
  kein Kandidat gefunden, bleibt der bisherige Default
  `/usr/lib/chromium/vk_swiftshader_icd.json` gesetzt und das Skript bricht
  nicht ab. Eine explizit gesetzte `VK_ICD_FILENAMES`-Umgebung wird nicht
  ueberschrieben.
- `launcher/Cargo.toml`: `default-run = "comi-hd-launcher"` in `[package]`
  ergaenzt, sonst nichts geaendert.
- Keine neuen Abhaengigkeiten, keine Aenderung an `src/`, Tests, Lockfile,
  Assets oder Doku.

## Builder-Kommandos zur Abnahme

Ohne vorher exportierte Vulkan-/Library-Variablen:

```sh
./launcher/cargo.sh check
./launcher/cargo.sh test --test smoke
./launcher/cargo.sh run -- --selftest
```

Erwartung: `check` rc=0; `test --test smoke` rc=0 mit mindestens 4 bestanden;
`run -- --selftest` rc=0 mit `selftest ok`. Zusaetzlich pruefen, dass ein
explizit gesetzter `VK_ICD_FILENAMES` auf einen anderen gueltigen ICD nicht
ueberschrieben wird.

## Hinweis

Die SwiftShader-Pfade wurden nur fuer Linux auf diesem Host und die dort
ueblichen `/opt/...`-Ablagen hinterlegt. Windows-/macOS-Pfade sind nicht
gemessen und nicht beruecksichtigt.
