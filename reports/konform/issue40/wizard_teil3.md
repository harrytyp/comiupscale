# Befund Issue #40 – Wizard Teil 3: CD-Musik-Schritt

Stand 2026-12-18, Branch `wizard-teil3-40`, Basis `wizard-teil2-40`
(`61165c69`, auf `e1adfbf1` aufgesetzt). Rolle: coder; kein Build, keine
Kompilierung, keine Emulation, keine schweren Messlaeufe. Leichte
Python-Selbsttests und der Score-Lauf sind unten woertlich belegt.

## Bestandsaufnahme je Issue-Punkt: vorher/nachher

| Issue-Punkt | Stand vor (`47a8e5d5` / `wizard-teil2-40`) | Stand nach (`wizard-teil3-40`) | Datei:Zeile |
|---|---|---|---|
| HD-Textur | `step_assets_download` holt im `express`-Modus die Texturpakete ueber `scripts/install.sh`; `full` erzeugt lokal via `step_upscale`/`step_deploy`. Seit `teil2` kommen Versions-/Update-Kennung aus `step_versions` dazu. | unveraendert abgedeckt; `step_versions` laeuft weiter direkt vor `step_assets_download`, `step_models` vor `step_alpha_bleed`. | `setup_wizard/pipeline.py:752-784` (`step_assets_download`), `422-485` (`step_versions`), `509-601` (`step_models`), `1093-1110` (`PIPELINE_STEPS`) |
| Musik | **nein**: kein Wizard-Schritt in der Pipeline; `config.yaml` ohne Musik-Abschnitt; nur unvollstaendiger ffmpeg-Eintrag in `pipeline_components.json` und manueller OST-Weg in `docs/CD_QUALITY_MUSIC.md`. | **ja**: neuer Schritt `step_music` liest `tools/music_map/hq_music_map.json` (125 Cues), meldet Abdeckung in `hd/audio/*.wav`, konvertiert einen konfigurierten `music.ost_dir` lokal ueber `tools/music_map/convert_ost.py` (vorhandene WAVs bleiben) und warnt ohne OST/ffmpeg/Quellen klar; kein Download. `config.yaml`/`DEFAULT_CONFIG` fuehren `music.enabled` und `music.ost_dir`. In `PIPELINE_STEPS` direkt nach `step_videos`. | `setup_wizard/pipeline.py:799-969` (Helfer + `step_music`), `1101` (Pipeline-Eintrag); `setup_wizard/config.py:46,177-178`; `setup_wizard/config.yaml:62-67` |
| Versionierung | **teilweise**: nur die deprecated Tk-Oberflaeche `gui.py` las `hd.json`/`assets_manifest.txt`; Pipeline las `hd_versions.json` nicht, `step_packcheck` uebergab keine Version. | **ja** (aus `teil2` uebernommen): `step_versions` kennzeichnet installierte/verfuegbare vollstaendige Version und Update ohne Netz; `hd.json`-Version wird aus `.patches` atomar nachgeschrieben, `step_packcheck` uebergibt Version an `scripts/pack_manifest.py` (atomares `hd.json`). In Teil 3 unveraendert. | `setup_wizard/pipeline.py:422-485`, `1013-1049`, `scripts/pack_manifest.py:122-133`; `docs/LAUNCHER_PLAN.md:217-218` |

Gewaehlt wurde der laut Tabelle einzige verbliebene fehlende Punkt ohne
Videopfad: **Musik**. Videos bleiben ausdruecklich Lane #32
(`setup_wizard/pipeline.py:786-797` unveraendert).

## Aenderungen (Datei:Zeile)

- `setup_wizard/pipeline.py:799-825`: `_music_map` liest die Cue-Karte als
  JSON-Objekt mit mindestens einer Cue und nicht-leerem `ost`-Feld; fehlende
  Datei, kaputtes JSON, Nicht-Objekt, leere Karte und Eintrag ohne `ost`
  ergeben `RuntimeError` mit klarem Text.
- `setup_wizard/pipeline.py:827-875`: `_music_names`, `_music_audio_name`,
  `_music_ost_source`, `_music_source_cues`, `_music_installed_cues` bilden
  die Namensregel von `convert_ost.py` nach (Praefix `ost_` und `.wav`
  entfernen, Unterstriche werden fuer den Zielnamen zu Leerzeichen; Quellen
  `_`/Leerzeichen in `.flac/.FLAC/.mp3/.MP3`). Gezaehlt werden Cues, nicht
  nur eindeutige OST-Tracks (`125` Cues aus `125` Map-Eintraegen, `68`
  eindeutige OST-Tracks).
- `setup_wizard/pipeline.py:878-969`: neuer Schritt `step_music`. Er nutzt
  das HD-Verzeichnis wie `step_versions`/`step_packcheck` (`_select_hd_dir`;
  `hd/audio`), respektiert `music.enabled`/`music.ost_dir` und erlaubt
  `target_dir`/`map_path`/`ost_dir`/`convert_script` als Test-Overrides.
  Ohne `ost_dir` meldet er nur den lokalen Abdeckungsstand. Mit `ost_dir`
  zaehlt er lokale OST-Quellen und ruft bei fehlenden WAVs
  `scripts`-frei `[_py(), tools/music_map/convert_ost.py, ost_dir, game_dir]`
  auf, nachdem `shutil.which("ffmpeg")` erfolgreich war; danach zaehlt er
  neu. `convert_ost.py` ueberspringt vorhandene WAVs selbst.
- `setup_wizard/pipeline.py:1101`: `("🎵  Musik", step_music)` in
  `PIPELINE_STEPS` direkt nach `step_videos`, vor `step_alpha`.
- `setup_wizard/config.py:46,177-178` und `setup_wizard/config.yaml:62-67`:
  `music.enabled: true`, `music.ost_dir: ""` als Defaults und in `fmt`.
- `tests/test_setup_wizard_pipeline.py:327-538`: `MusicStepTest` mit 12
  Selbsttests (Abdeckung ohne OST/Netz, deaktiviert, fehlende/kaputte Karte,
  Cue ohne `ost`, fehlender OST-Ordner, keine passenden Quellen, fehlendes
  ffmpeg, fehlendes `convert_ost.py`, erfolgreiche Konvertierung mit
  erhaltenem Nutzer-WAV, Konvertierungsfehler, kompletter Stand ohne Aufruf).
- `tests/test_setup_config.py:42-52`: Default `music`-Abschnitt und
  `Music OST` in `fmt` geprueft.
- `docs/LAUNCHER_PLAN.md:218`: Status-Zeile fuer `step_music`, Config und
  weiterhin offene Videos-Lane nachgetragen.

## Ausgaben und Fehlerfaelle

- `music.enabled: false`: `CD-Musik in config deaktiviert - uebersprungen`,
  Rueckgabe `False`, kein Unterprozess.
- Karte fehlt/kaputt/falsch: `Musik-Cue-Karte ... nicht lesbar: ...` bzw.
  `... ist kein gueltiges JSON: ...`, `... enthaelt kein JSON-Objekt`,
  `... enthaelt keine Cues`, `... Cue ... hat kein ost`; Warnung, Rueckgabe
  `False`, kein Absturz.
- Kein `ost_dir` gesetzt: `CD-Musik: <n>/125 Cues in <audio> installiert;
  music.ost_dir mit OST-Ordner (FLAC/MP3) setzen`, Rueckgabe `True`.
- `ost_dir` fehlt: `CD-Musik: OST-Ordner nicht gefunden: <pfad>`, `False`.
- Keine passenden Quellen: `CD-Musik: keine passenden FLAC/MP3-Dateien fuer
  die 125 Cues in <pfad>`, `False`.
- `convert_ost.py` fehlt: `CD-Musik: convert_ost.py nicht gefunden: <pfad>`,
  `False`, kein ffmpeg-Aufruf.
- `ffmpeg` fehlt im PATH: `CD-Musik: ffmpeg fehlt im PATH; <n>/125 Cues in
  <audio>, <m> Cues ueber OST-Quellen moeglich; ffmpeg installieren oder
  Launcher-Musikimport nutzen`, `False`, kein Unterprozess. Der Wizard laedt
  ffmpeg nicht herunter.
- Konvertierung erfolgreich: `Converted ...`-Zeilen aus `convert_ost.py` als
  Info, dann `CD-Musik: <n>/125 Cues in <audio> abgedeckt (Karte <pfad>)`,
  `True`; vorhandenes `NN ...wav` bleibt bytegleich.
- Konvertierungsfehler: `CD-Musik: convert_ost.py fehlgeschlagen (exit <rc>):
  <letzte 3 Zeilen>` bzw. `... konnte nicht laufen: ...`, `False`, kein
  Absturz; `TimeoutExpired`/`OSError` werden abgefangen.
- Konvertierung lief ohne Ergebnis: `CD-Musik: convert_ost.py lief, aber keine
  WAVs in <audio> gefunden`, `False`.
- Abdeckung komplett: `CD-Musik: 125/125 Cues in <audio> komplett`,
  kein `convert_ost.py`-Aufruf.

Kein Download: `step_music` ruft `urllib.request.urlopen` nicht auf; der Test
ersetzt `urlopen` durch einen Abbruch und bleibt gruen. `convert_ost.py` ist
der bestehende lokale Konverter; ein neuer Netzpfad oder ffmpeg-Download
wurde nicht angelegt.

## Nachweis mit echter Cue-Karte (isoliert, ohne Netz)

Temp-HD unter `/opt/data/cache/scratch/opencode`, echte
`tools/music_map/hq_music_map.json`, ein vorhandenes
`hd/audio/10 A Cartographer Reformed.wav`:

```
returned True
info : CD-Musik: 1/125 Cues in /opt/data/cache/scratch/opencode/tmpw03dsueu/hd/audio installiert; music.ost_dir mit OST-Ordner (FLAC/MP3) setzen
```

Die Karte hat 125 Cues und 68 eindeutige OST-Tracks
(`len(m)=125`, `len({v["ost"] for v in m.values()})=68`).

## Python-Selbsttests (leicht, kein Build)

| Pruefung | Ergebnis | Exitcode |
|---|---|---|
| `python3 tests/test_setup_wizard_pipeline.py` | 32 Tests OK (20 alt + 12 neu) | 0 |
| `python3 tests/test_setup_config.py` | 21 Tests OK (20 alt + 1 neu) | 0 |
| `python3 tests/test_launcher_contract.py` | 8 Tests OK | 0 |
| `python3 tests/test_setup_wizard_bridge.py` | 16 Tests OK | 0 |
| `python3 tests/test_gui_plan.py` | 16 Tests OK | 0 |
| `python3 tests/test_convert_ost.py` | 12 Tests OK | 0 |

## Keine neuen getenv-Schalter

| Pruefung | Stand |
|---|---:|
| `grep -rn 'getenv' setup_wizard \| wc -l` | 0 |
| `grep -rn 'getenv' setup_wizard launcher/src \| wc -l` | 0 |
| `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` | 21 (unveraendert) |

## Pruefzeilen fuer die Build-Lane

Exakt im Lane-Worktree ausfuehren; erwartet werden jeweils Exitcode 0 und alle
Tests gruen:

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
```

- Erwartung Python: `test_setup_wizard_pipeline.py` 32 Tests (inkl.
  `MusicStepTest` 12), `test_setup_config.py` 21 Tests, `test_launcher_contract.py`
  8, `test_setup_wizard_bridge.py` 16, `test_gui_plan.py` 16,
  `test_convert_ost.py` 12; Ausgabe `COMI Upscaled v...` bei `setup.py --version`.
- Erwartung Rust: `pipeline_components`/`repair_button` unveraendert gruen;
  `music` prueft die bestehende Launcher-Musikstrecke (nicht Teil dieses
  Wizard-Patches).
- Zusaetzlich im Builder: `python3 setup.py --version` und ein Pipeline-Lauf
  mit Fixture-Karte/`music.ost_dir` und Fake-`ffmpeg` pruefen, dass
  `step_music` nach `step_videos` und vor `step_alpha` laeuft, vorhandene WAVs
  nicht ueberschreibt und ohne OST/ffmpeg keine Datei anlegt.

Hinweis: `tests/test_launcher_contract.py` braucht `pyfiglet` aus der
Shell-Umgebung (wie im Teil-2-Bericht); die uebrigen Python-Tests laufen auch
mit dem Venv-Python. In dieser Coder-Lane wurden keine Rust-Builds und keine
Emulator-/Headless-Laeufe gestartet.

## Offene Grenzen

- Der Wizard konvertiert nur einen vom Nutzer angegebenen OST-Ordner
  (`music.ost_dir`) mit lokalem `ffmpeg`; er laedt weder OST noch ffmpeg
  herunter. Ohne `ffmpeg` bleibt es bei einer klaren Warnung und dem Verweis
  auf den Launcher-Musikimport.
- Die Dateinamen folgen `convert_ost.py` und `hq_music_map.json`; es werden
  keine neuen Cues geraten. Videos bleiben unangetastet (Lane #32).
- Kein Build und kein vollstaendiger Launcher-/Wizard-Lauf in dieser Lane.

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(Stand 2026-12-18) meldet unveraendert:

```
COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```
