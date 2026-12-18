# Befund Issue #40 – Setup-Wizard holt Alpha-Bleed-Gewichte

Stand 2026-12-18, Branch `wizard-modell40` (Basis `origin/main` `e0028d16`).
Rolle: coder; kein Build, keine Emulation, keine Tests ausgefuehrt.

## Quelle belegt

Die GitHub-Release-Assets-Liste von `xinntao/Real-ESRGAN` nennt genau ein Asset
`RealESRGAN_x4plus_anime_6B.pth` im Release `v0.2.2.4`:

- URL: `https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth`
- Groesse laut API: `17938799` Byte
- HTTP-HEAD nach Redirect: `HTTP/2 200`, `content-type: application/octet-stream`,
  `content-length: 17938799`
- Lizenz: `BSD-3-Clause` (GitHub-API-Lizenzfeld und Upstream-`LICENSE`)
- SHA-256 der lokalen Datei `models/RealESRGAN_x4plus_anime_6B.pth`:
  `f872d837d3c90ed2e05227bed711af5671a6fd1c9f7d7e91c911a61f155e99da`
  (stimmt mit `docs/ASSETS.md:17` ueberein)

`setup_wizard/pipeline_components.json` Eintrag `alpha-bleed-model` traegt jetzt
`version` `0.2.2.4`, die URL fuer Windows/Linux/macOS, `bytes` `17938799`,
`license` `BSD-3-Clause` und `status` `vollstaendig` (belegt). Die
`sha256` bleibt `f872d837d3c90ed2e05227bed711af5671a6fd1c9f7d7e91c911a61f155e99da`.

## Aenderungen

- `setup_wizard/pipeline_components.json`: `alpha-bleed-model` belegt (siehe oben).
- `setup_wizard/pipeline.py`: neuer Schritt `step_models` vor `step_alpha_bleed`
  in `PIPELINE_STEPS`. Er liest `setup_wizard/pipeline_components.json`, prueft
  alle `target_dir == "models"`-Eintraege mit `file_name` unter `models/`.
  Vorhandene Datei mit passender sha256 bleibt ohne Netzanfrage liegen und wird
  geloggt; fehlende oder abweichende Datei wird per HTTPS in `<datei>.part`
  geladen, gegen `bytes` und `sha256` geprueft und erst danach atomar ersetzt.
  Abweichungen brechen mit klarer `Checksum mismatch`-Meldung ab. Eintraege ohne
  belegte Quelle (derzeit `realesrgan-model-x4plus`) werden als Warnung
  uebersprungen. `step_alpha_bleed` meldet einen fehlenden Modellpfad weiter wie
  bisher als Warnung. Keine neuen `getenv`-Schalter.
- `docs/LAUNCHER_PLAN.md:215`: Status 18.12.2026 nachgetragen; `COMI_MODEL_PATH`
  und `COMI_MODELS_DIR` aus `docs/TEXTURE_MASK_PIPELINE.md:185` genannt.
- `launcher/tests/pipeline_components.rs`: bestehende Erwartung angepasst, dass
  `alpha-bleed-model` jetzt vollstaendig ist (die uebrigen Eintraege bleiben
  unvollstaendig). Keine neue Testdatei.

## Nachweis (a) – vorhandene Datei, keine Netzanfrage

Aufruf von `step_models` mit einem Zielverzeichnis, das die Testsymlink-Kopie der beiden vorhandenen `.pth`-Dateien enthaelt; vorher wurde
`urllib.request.urlopen` durch eine Funktion ersetzt, die bei jedem Aufruf mit
`AssertionError('network request attempted')` abbricht. Ausgabe woertlich:

```
calling step_models(target_dir=existing)
  * RealESRGAN_x4plus.pth: present, sha256 4fa0d38905f75ac06eb49a7951b426670021be3018265fd191d2125df9d682f1 ok - no download
  * RealESRGAN_x4plus_anime_6B.pth: present, sha256 f872d837d3c90ed2e05227bed711af5671a6fd1c9f7d7e91c911a61f155e99da ok - no download
step_models returned True
```

Der `urlopen`-Stub wurde nicht erreicht; es gab keine Netzanfrage.

## Nachweis (b) – leerer Zielordner, echter Download

Aufruf von `step_models` auf ein leeres temporaeres Zielverzeichnis unter
`/opt/data/cache/scratch/opencode/comi40/b` (kein Netzstub). Ausgabe woertlich:

```
calling step_models(target_dir=empty)
  ! RealESRGAN_x4plus.pth: missing and no verified source (url/sha256) in pipeline_components.json - skipped
  * Downloading RealESRGAN_x4plus_anime_6B.pth from https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth
  ✓ RealESRGAN_x4plus_anime_6B.pth: downloaded 17938799 bytes, sha256 f872d837d3c90ed2e05227bed711af5671a6fd1c9f7d7e91c911a61f155e99da ok
step_models returned True
```

Nachgelagerte Pruefung der heruntergeladenen Datei:

```
$ ls -l .../b/RealESRGAN_x4plus_anime_6B.pth
-rwxrwx--- 1 hermes hermes 17938799 Dec 18 17:04 .../b/RealESRGAN_x4plus_anime_6B.pth
$ sha256sum .../b/RealESRGAN_x4plus_anime_6B.pth
f872d837d3c90ed2e05227bed711af5671a6fd1c9f7d7e91c911a61f155e99da  .../b/RealESRGAN_x4plus_anime_6B.pth
```

Fuer den Testlauf wurde `pyfiglet` im Testprozess gestubbt, weil es in der
System-Python installation fehlt und `setup_wizard/ui.py` es beim Import liest;
an den geaenderten Dateien selbst haengt kein Stub.

## Builder-Pruefung

- `cargo test --manifest-path launcher/Cargo.toml` (insbesondere
  `launcher/tests/pipeline_components.rs` und `launcher/tests/repair_button.rs`):
  Manifest-Parser muss den Status `vollstaendig` mit Version, URL, Bytes, SHA und
  Lizenz akzeptieren; uebrige Eintraege bleiben `unvollstaendig`.
- Eine Wizard-Pipeline im Modus `full` mit `alpha.edge: bleed` durchlaufen lassen
  und pruefen, dass `step_models` vor `step_alpha_bleed` die Gewichte holt und die
  Alpha-Bleed-Stufe ohne die Warnung "model weights missing" startet.

## Offene Grenzen

- `realesrgan-model-x4plus` hat weiterhin keine belegte Quelle; `step_models`
  warnt deshalb beim leeren Checkout fuer diese Datei, laedt sie nicht. Fuer
  Alpha Bleed ist sie nicht erforderlich.
- Kein Build und kein vollstaendiger Pipeline-Lauf in dieser Lane; geprueft ist
  der Schritt `step_models` isoliert in beiden Faellen oben.
- `scripts/upscale_esrgan.py` bleibt unveraendert; fuer dieses
  Entwicklerwerkzeug gelten weiter `COMI_MODEL_PATH` und `COMI_MODELS_DIR`.
