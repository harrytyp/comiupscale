# Pruefung Issue #40 – Branch `wizard-modell40`

Stand 2026-12-18, Rolle build. Geprueft `wizard-modell40` `77d6444a` gegen `origin/main`
`30e53015` (Merge-Basis `e0028d16`), gemergt nach `build/pruefen-40` als `a7102313`.
Issue #40 bleibt offen (Launcher-Download-Link, Readme-Vereinfachung und
Dokumentation der Download-Quellen sind noch offen).

## Diff gegen `origin/main` (fuenf Pfade, keine weiteren)

`git diff origin/main...wizard-modell40 --stat`:

```
 docs/LAUNCHER_PLAN.md                    |   1 +
 launcher/tests/pipeline_components.rs    |  20 +++++
 reports/konform/issue40/wizard_modell.md | 103 ++++++++++++++++++++++++
 setup_wizard/pipeline.py                 | 129 +++++++++++++++++++++++++++++++
 setup_wizard/pipeline_components.json    |  16 ++--
 5 files changed, 261 insertions(+), 8 deletions(-)
```

`git diff origin/main...wizard-modell40 --name-status`:

```
M	docs/LAUNCHER_PLAN.md
M	launcher/tests/pipeline_components.rs
A	reports/konform/issue40/wizard_modell.md
M	setup_wizard/pipeline.py
M	setup_wizard/pipeline_components.json
```

Keine neuen `getenv`-Schalter im Diff (einziger Treffer ist der Berichtstext
"Keine neuen `getenv`-Schalter"). `git diff --check` rc 0.

## Lane-Bericht: beide Nachweise woertlich vorhanden

`reports/konform/issue40/wizard_modell.md` zitiert:

Nachweis (a) – vorhandene Datei ohne Netzanfrage:

```
calling step_models(target_dir=existing)
  * RealESRGAN_x4plus.pth: present, sha256 4fa0d38905f75ac06eb49a7951b426670021be3018265fd191d2125df9d682f1 ok - no download
  * RealESRGAN_x4plus_anime_6B.pth: present, sha256 f872d837d3c90ed2e05227bed711af5671a6fd1c9f7d7e91c911a61f155e99da ok - no download
step_models returned True
```

Nachweis (b) – Download in temporaeres Ziel mit sha256 `f872...`:

```
calling step_models(target_dir=empty)
  ! RealESRGAN_x4plus.pth: missing and no verified source (url/sha256) in pipeline_components.json - skipped
  * Downloading RealESRGAN_x4plus_anime_6B.pth from https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth
  ✓ RealESRGAN_x4plus_anime_6B.pth: downloaded 17938799 bytes, sha256 f872d837d3c90ed2e05227bed711af5671a6fd1c9f7d7e91c911a61f155e99da ok
step_models returned True
```

Eigene Nachpruefung mit dem Branch-Stand (temporaeres Verzeichnis, System-Python
ohne `pyfiglet` mit UI-Stub): (a) mit Symlinks auf die vorhandenen Modelle und
verbotenem `urlopen` rc 0, Ausgabe identisch; (b) echter Download rc 0,
17938799 Byte, sha256 `f872d837...`, kein `.part`-Rest; `PIPELINE_STEPS` hat
`step_models` direkt vor `step_alpha_bleed`, rc 0.

## Tests und Exitcodes

| Pruefung | Ergebnis | Exitcode |
|---|---|---|
| `./launcher/cargo.sh test --test pipeline_components` | 6 passed, 0 failed | 0 |
| `./launcher/cargo.sh test --test repair_button` | 5 passed, 0 failed | 0 |
| `tests/test_setup_wizard_pipeline.py` | 14 Tests OK | 0 |
| `tests/test_setup_wizard_upscale.py` | 15 Tests OK | 0 |
| `tests/test_setup_config.py` | 20 Tests OK | 0 |
| `tests/test_setup_wizard_bridge.py` | 16 Tests OK | 0 |
| Wizard-Nachpruefung (a) vorhandene Modelle, Netz verboten | ok | 0 |
| Wizard-Nachpruefung (b) Download temporaeres Ziel | ok | 0 |

## Hinweis zur Testdatei

`launcher/tests/pipeline_components.rs` ist **keine neue Datei**: sie existiert
bereits auf `origin/main` und wurde mit +20 Zeilen angepasst (Status `M`, nicht
`A`). Die Annahme "der Branch legt eine neue Rust-Testdatei an" trifft nicht zu;
der Lane-Bericht selbst schreibt zutreffend "Keine neue Testdatei." Die
Anpassung erweitert die bestehende Erwartung fuer `alpha-bleed-model` als
`vollstaendig` und die uebrigen Eintraege als `unvollstaendig`.

## Merge und Push

- Merge `--no-ff` in `build/pruefen-40`: `a7102313` ("Merge branch
  'wizard-modell40' into build/pruefen-40").
- `git diff 30e53015..a7102313 --name-only` enthaelt genau die fuenf oben
  genannten Pfade; dieser Bericht `reports/konform/issue40/pruefung.md` liegt
  als eigener Folgecommit `78a0867f` darueber.
- `git merge-base --is-ancestor wizard-modell40 origin/main` rc 0 nach Push.
- Erster Push `HEAD:main`: `78a0867f` (`origin/main` nach Merge- und
  Berichts-Commit); finaler `origin/main` ist der Nachtrag dieses Hash-Eintrags.
