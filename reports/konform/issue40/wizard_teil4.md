# Befund Issue #40 – Wizard Teil 4: Bestandsaufnahme abgeschlossen, kein weiterer Nicht-Video-Punkt fehlt

Stand 2026-12-18, Branch `wizard-teil4-40`, Basis `wizard-teil3-40`
(`c8f9ccac`, auf `wizard-teil2-40` `61165c69` aufgesetzt). Rolle: coder; kein
Build, keine Kompilierung, keine Emulation, keine schweren Messlaeufe. Es wurde
kein Quelltext und kein Test geaendert; nur dieser Bericht und eine Statuszeile
in `docs/LAUNCHER_PLAN.md` kamen hinzu.

## Bestandsaufnahme je Issue-Punkt: vorher/nachher

Die Tabelle ist aus `reports/konform/issue40/wizard_naechster.md` und
`reports/konform/issue40/wizard_teil3.md` uebernommen, nicht neu geraten. Stand
vor = `wizard-teil3-40` (`c8f9ccac`), Stand nach = dieser Branch (unveraendert).

| Issue-Punkt | Stand vor (`wizard-teil3-40`, `c8f9ccac`) | Stand nach (`wizard-teil4-40`) | Datei:Zeile |
|---|---|---|---|
| HD-Textur | **ja**: `step_assets_download` holt im `express`-Modus die Texturpakete ueber `scripts/install.sh --holen`; im `full`-Modus erzeugen `step_upscale`/`step_deploy` die Texturen lokal. | unveraendert **ja**, kein neuer Handlungsbedarf. | `setup_wizard/pipeline.py:752-784` (`step_assets_download`), `121-185` (`step_upscale`), `693-738` (`step_deploy`) |
| Musik | **ja** (seit `teil3`): `step_music` liest `tools/music_map/hq_music_map.json` (125 Cues), zaehlt `hd/audio/*.wav`, konvertiert `music.ost_dir` lokal ueber `tools/music_map/convert_ost.py`, vorhandene WAVs bleiben, klare Warnungen ohne OST/ffmpeg/Quellen, kein Download; `music.enabled`/`music.ost_dir` in Config. | unveraendert **ja**, kein neuer Handlungsbedarf. | `setup_wizard/pipeline.py:799-969` (Helfer + `step_music`, Eintrag `PIPELINE_STEPS` Zeile 1101); `setup_wizard/config.py:46,178`; `setup_wizard/config.yaml:64-67` |
| Videos | **Lane #32** (ausdruecklich ausgenommen): `step_videos` zaehlt nur vorhandene `*.mp4` unter `ScummVM/monkey3/hd/videos` und meldet `download or extract needed`; kein Download/Abgleich. | unveraendert Lane #32, in dieser Lane nicht angefasst. | `setup_wizard/pipeline.py:786-797` (`step_videos`), `PIPELINE_STEPS` Zeile 1100 |
| Versionierung | **ja** (seit `teil2`): `step_versions` liest `hd_versions.json` und die installierte Version aus `hd.json`/`.patches`, kennzeichnet installierte/verfuegbare vollstaendige Version und Update ohne Netz, schreibt Platzhalter-/alte Versionen atomar nach; `step_packcheck` nutzt dasselbe HD-Verzeichnis und uebergibt die Version an `scripts/pack_manifest.py`. | unveraendert **ja**, kein neuer Handlungsbedarf. | `setup_wizard/pipeline.py:422-485` (`step_versions`), `1013-1048` (`step_packcheck`), `PIPELINE_STEPS` Zeile 1096; `scripts/pack_manifest.py:122-133` (`write_atomic`); `docs/LAUNCHER_PLAN.md:217-219` |

**Ergebnis:** In der Bestandsaufnahme-Tabelle ist nach `wizard-teil3-40` kein
Issue-#40-Punkt ohne Videopfad mehr als fehlend markiert. Der einzige verbliebene
offene Punkt ist Videos, der ausdruecklich zu Lane #32 gehoert und nicht
angefasst wird. Gemaess Auftrag ("Steht in der Tabelle kein Punkt mehr als
fehlend, ist das mit der Tabelle belegt der Bericht und es wird nichts
umgebaut.") wurde deshalb **nichts umgebaut**: `setup_wizard/` und `tests/`
bleiben bytegleich zu `c8f9ccac`.

## Aenderungen (Datei:Zeile)

- `reports/konform/issue40/wizard_teil4.md`: dieser Bericht mit der
  vorher/nachher-Tabelle je Issue-Punkt.
- `docs/LAUNCHER_PLAN.md:219`: Status-Fortsetzung 3 nachgetragen (Bestandsaufnahme
  fuer Issue #40 ohne Videopfad vollstaendig, kein weiterer Umbau, Videos bleiben
  Lane #32; `gfx.cpp`-`getenv`-Zahl unveraendert 21).

Keine Aenderung an `setup_wizard/pipeline.py`, `setup_wizard/config.py`,
`setup_wizard/config.yaml`, `tests/`, `scripts/`, `scummvm/`, `launcher/`.

## Ausgaben und Fehlerfaelle

Keine neuen Ausgaben oder Fehlerfaelle, weil kein Wizard-Schritt geaendert wurde.
Die vorhandenen Ausgaben/Falltexte der abgedeckten Schritte stehen unveraendert
in `wizard_naechster.md` (`step_versions`) und `wizard_teil3.md` (`step_music`);
`step_models` ist in `wizard_modell.md` belegt. Videos bleibt wie in
`setup_wizard/pipeline.py:786-797` (Zaehlung und Hinweis, kein Download).

## Keine neuen getenv-Schalter

| Pruefung | Stand |
|---|---:|
| `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` | 21 (unveraendert) |
| `grep -rn 'getenv' setup_wizard \| wc -l` | 0 |
| `grep -rn 'getenv' launcher/src \| wc -l` | 0 |

`git diff --check` rc 0. Keine neuen `getenv`-Schalter im Diff.

## Pruefzeilen fuer die Build-Lane

Exakt im Lane-Worktree ausfuehren; erwartet werden jeweils Exitcode 0 und alle
Tests gruen (Stand der bestehenden Suite aus `wizard_teil3.md`, durch diesen
Branch nicht veraendert):

```bash
python3 tests/test_setup_wizard_pipeline.py
python3 tests/test_setup_config.py
python3 tests/test_launcher_contract.py
python3 tests/test_setup_wizard_bridge.py
python3 tests/test_gui_plan.py
python3 tests/test_convert_ost.py
python3 setup.py --version
./launcher/cargo.sh test --test pipeline_components
./launcher/cargo.sh test --test repair_button
./launcher/cargo.sh test --test music
grep -c getenv scummvm/fork/engines/scumm/gfx.cpp
grep -rn 'getenv' setup_wizard | wc -l
```

- Erwartung Python: `test_setup_wizard_pipeline.py` 32 Tests (inkl.
  `MusicStepTest` 12), `test_setup_config.py` 21, `test_launcher_contract.py` 8,
  `test_setup_wizard_bridge.py` 16, `test_gui_plan.py` 16,
  `test_convert_ost.py` 12; `setup.py --version` gibt `COMI Upscaled v...` aus.
  Wie in `wizard_teil3.md` braucht `test_launcher_contract.py` `pyfiglet` aus der
  Shell-Umgebung.
- Erwartung Rust: `pipeline_components`/`repair_button`/`music` unveraendert gruen.
- Erwartung `getenv`: `21`, `0`, `0` (zusaetzlich `grep -rn 'getenv' launcher/src
  | wc -l` = `0`).
- Zusaetzlich im Builder: `git diff --stat c8f9ccac..HEAD` enthaelt nur
  `docs/LAUNCHER_PLAN.md` und `reports/konform/issue40/wizard_teil4.md`; keine
  Datei unter `setup_wizard/` oder `tests/` ist gegenueber `c8f9ccac` geaendert.

Hinweis: In dieser Coder-Lane wurden kein Build, keine Rust-Tests, keine
Emulator-/Headless-Laeufe und kein vollstaendiger Wizard-Lauf gestartet; nur
`git diff --check`, die drei `getenv`-Zaehlungen und der Score-Lauf wurden
ausgefuehrt.

## Offene Grenzen

- Videos (`step_videos`) bleiben ausdruecklich Lane #32 und unveraendert.
- Issue #40 bleibt offen; es gibt keine `decisions/pending`-Datei und keine
  GitHub-Kommentare.
- Der Wizard selbst wurde in dieser Lane nicht ausgefuehrt; die Pruefzeilen oben
  sind fuer die Build-Lane bestimmt.

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(Stand 2026-12-18) meldet unveraendert:

```
COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```
