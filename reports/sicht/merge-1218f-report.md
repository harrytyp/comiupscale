# Merge-Pruefung Coder-Branches 1218f

- Stand: 2026-12-18
- Lane-Branch: `build/sichtbranches-1218f`
- Basis: `origin/main` beim Start `02311e31d0947bf9d85942aa8da0d4d1ee4b8392`
- Arbeitsbaum: `/opt/data/worktrees/comi-build`
- Rolle: build (Pruefung, Merges, Build, Tests, Push, Bericht; keine Quelltextfixes, kein Loeschen)

## Arbeitsbaum beim Start

`git status --short`:

```
 M scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat
?? opencode.json
?? run/
```

Diese fremden Aenderungen wurden unangetastet gelassen und nicht committet.
Fuer den Build wurde `scummvm/fork/build-x11/` aus dem Haupt-Repo in den
Lane-Worktree kopiert (173 MB, unversioniert) und aus dem Sparse-Worktree
`launcher/` nachgezogen.

## Offene Branches auf `origin` (Stand beim Start)

`git ls-remote --heads origin`:

```
02311e31d0947bf9d85942aa8da0d4d1ee4b8392  refs/heads/main
a02bcfd62f4d865aacbb21801fb58d642633a0ff  refs/heads/release-pipeline-asset
```

`origin/master` lag lokal noch als Ref `a969258c` vor; auf `origin` selbst
gab es beim Start nur `main` und `release-pipeline-asset`. Die Coder-Branches
liegen als lokale Refs im Sharing-Repo und wurden gegen `origin/main`
geprueft.

## Heute seit Sweep 1218e fertig gewordene Coder-Branches

| Branch | Commit | Issue | Commits / Dateien | Bericht / Belege | Entscheidung | Grund / Merge |
|---|---|---|---|---|---|---|
| `wizard-teil3-40` | `c8f9ccac` | #40 | 1 Feature-Commit `c8f9ccac` (+ Merge `9b280072` mit `wizard-teil2-40`); 7 Dateien, +582/-1 | ja: `reports/konform/issue40/wizard_teil3.md` (176 Z.), Pipeline/Config/Tests, Doku | **merge ja, bereits auf main** | vollstaendig, alle Tests gruen, keine Loeschungen, keine neuen `getenv`; waehrend dieses Laufs extern als `6ced1764` (`--no-ff`) auf `main` gemergt und gepusht (19:55:30Z), nicht doppelt gemergt |
| `wizard-teil4-40` | `a5f1b77b` | #40 | 1 Commit `a5f1b77b`; 2 Dateien, +114/-0 | ja: `reports/konform/issue40/wizard_teil4.md` (113 Z.), `docs/LAUNCHER_PLAN.md` | **merge ja, bereits auf main** | ausdruecklicher Bestandsaufnahme-Auftrag: Tabelle belegt, dass ohne Videopfad kein Issue-#40-Punkt fehlt; kein Quelltext umgebaut; waehrend dieses Laufs extern als `ee603143` (`--no-ff`) auf `main` gemergt und gepusht (19:55:38Z), nicht doppelt gemergt |
| `issue32-video-doku` | `bebcaeb6` | #32 | 1 Commit `bebcaeb6`; 3 Dateien, +202/-6 | ja: `reports/konform/issue32/BEFUND_VIDEO_DOKU.md` (179 Z.), `README.md`, `setup.sh` | kein Merge noetig | bereits auf `main` via `9dcb4647` (und im Verlauf von `issue32-video-holen` via `ee80c762`/`66ba5692`) |
| `issue32-video-holen` | `66ba5692` | #32 | 2 Commits (`66ba5692` + Merge `ee80c762`); 3 Dateien gegen `issue32-video-doku`, +335/-17 | ja: `reports/konform/issue32/BEFUND_VIDEO_HOLEN.md` (165 Z.), `scripts/install.sh`, `README.md`; enthaelt doku | kein Merge noetig | bereits auf `main` via `a4008868` / `3eb69bcc`; `--holen`-Video-Schritt und ffmpeg-Hinweis sind enthalten |
| `alligator59-ursache2` | `07264e67` | #59 | Ref zeigt auf den bereits in `main` liegenden Stand `07264e67` | Lane `comi-w2` beim Start aktiv (`current_comi-w2`, Briefing `1942-briefing-comi-59-ursache2.md`) | **nein** | laufende Lane, nicht mergen |
| `issue32-wizard-videos-32` | `5ceb9228` | #32 | waechst waehrend des Laufs (`5ceb9228` Merge `issue32-video-holen`; Lane `comi-w1` aktiv) | Lane `comi-w1` waehrend des Laufs gestartet (`1953-briefing-comi-32-wizard-videos.md`) | **nein** | laufende Lane, nicht mergen |

Gate-Branches laut Auftrag nicht angefasst/ nicht gemergt (`decisions/pending/`
liegen bei Kolja): `sicht29-gate` (`d9db7c3c`), `sicht35-gate` (`3893e1e2`),
`sicht47-gate` (`9f5fe4be`), `sicht60-gate` (`9385b0e1`). Aeltere bereits auf
`main` liegende Branches aus dem 1218e-Bericht wurden nicht erneut gemergt.

Hinweis zum Ablauf: `wizard-teil3-40` und `wizard-teil4-40` waren beim Start
noch nicht auf `main` (Stand `02311e31`). Waehrend dieses Laufs wurden beide
von einem externen Lauf auf `main` gemergt und gepusht (`6ced1764`,
`ee603143`, `origin/main == ee603143`). Der Lane-Branch wurde deshalb per
Fast-Forward auf `ee603143` nachgezogen; es gab keine eigenen Doppel-Merges.

## Betriebspruefungen je Branch

### `wizard-teil3-40` und `wizard-teil4-40` (Stand `ee603143`, beide enthalten)

Python-Tests (Shell-`python3` mit `pyfiglet`), jeweils Exitcode 0:

| Pruefung | Ergebnis | rc |
|---|---|---:|
| `python3 tests/test_setup_wizard_pipeline.py` | 32 Tests OK (inkl. 12 `MusicStepTest`) | 0 |
| `python3 tests/test_setup_config.py` | 21 Tests OK | 0 |
| `python3 tests/test_launcher_contract.py` | 8 Tests OK | 0 |
| `python3 tests/test_setup_wizard_bridge.py` | 16 Tests OK | 0 |
| `python3 tests/test_gui_plan.py` | 16 Tests OK | 0 |
| `python3 tests/test_convert_ost.py` | 12 Tests OK | 0 |
| `python3 setup.py --version` | `COMI Upscaled v0.1.0` | 0 |

Rust-Tests ueber `./launcher/cargo.sh test --test <name>` (gemeinsamer
Target-Cache, `CARGO_BUILD_JOBS=1` unter `build.lock`):

| Pruefung | Ergebnis | rc |
|---|---|---:|
| `pipeline_components` | 6 passed, 0 failed | 0 |
| `repair_button` | 5 passed, 0 failed | 0 |
| `music` | 5 passed, 0 failed | 0 |

`wizard-teil4-40` aendert gegenueber `wizard-teil3-40` nur
`docs/LAUNCHER_PLAN.md` und `reports/konform/issue40/wizard_teil4.md`
(`git diff --stat c8f9ccac..a5f1b77b`: 2 Dateien, +114/-0); `setup_wizard/`
und `tests/` sind bytegleich, die Suite oben gilt daher fuer beide Staende.

`getenv` unveraendert: `scummvm/fork/engines/scumm/gfx.cpp` = 21,
`setup_wizard` = 0, `launcher/src` = 0.

### `issue32-video-doku` (bereits auf `main`)

| Pruefung | Ergebnis | rc |
|---|---|---:|
| `bash -n setup.sh` | keine Ausgabe | 0 |
| `bash scripts/install.sh --help` | enthaelt `--holen`, `--trocken`, `HD-Videos`-Zeile | 0 |
| `grep -n video scripts/assets_manifest.txt` | kein Treffer (kein Manifest-Eintrag) | 1 |

### `issue32-video-holen` (bereits auf `main`)

| Pruefung | Ergebnis | rc |
|---|---|---:|
| `bash -n scripts/install.sh` | keine Ausgabe | 0 |
| `bash scripts/install.sh --help` | enthaelt `HD-Videos: <ziel>/hd/videos/<SAN>.mp4` und `.ia.mp4`-Hinweis | 0 |
| `bash scripts/install.sh --holen --trocken --ziel <frisches Tempo-Ziel>` | plant 4 Pakete + Videos, kein Download, meldet `fehlt: 9` | 1 (erwartet) |
| `grep -n video scripts/assets_manifest.txt` | kein Treffer | 1 |

## Build

Im Lane-Worktree `scummvm/fork/build-x11` (Konfiguration/Objekte aus dem
Haupt-Repo uebernommen, `ccache` nicht im PATH):

```
flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1
```

Ergebnis **rc=0**: 1237 Log-Zeilen, 736 `C++`-Uebersetzungen, am Ende
`AR base/libbase.a`, `RANLIB base/libbase.a`, `LINK scummvm`; neues Binary
`scummvm/fork/build-x11/scummvm` mit 67,956,496 Bytes (2026-12-18 20:02Z).

## Push und `git log`

- `origin/main` war nach dem externen Merge bereits `ee603143`; der
  Lane-Branch wurde auf `ee603143` fast-forwarded.
- Erster Berichts-Commit: `69625269` (`Bericht: Coder-Branches #40/#32
  geprueft, wizard-teil3/4 bereits auf main (1218f)`).
- Push: `git push origin HEAD:main` -> `ee603143..69625269  HEAD -> main`,
  rc=0; `git ls-remote --heads origin main` = `69625269`.
- `git log --oneline origin/main -3` nach diesem Push:

```
69625269 Bericht: Coder-Branches #40/#32 geprueft, wizard-teil3/4 bereits auf main (1218f)
ee603143 Merge branch 'wizard-teil4-40': Issue #40 Bestandsaufnahme Setup-Wizard ohne Videopfad vollstaendig (teil4)
6ced1764 Merge branch 'wizard-teil3-40': Issue #40 Setup-Wizard bindet CD-Musik ein (step_music, Cue-Abdeckung, lokaler OST-Import)
```

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(2026-12-18T19:57:23Z), unveraendert:

```
PSP: matched 5 von 5 Port-Frames gegen 9 Referenzframes, 0 davon leer, 3 verschiedene Bildinhalte
     Zusatz (Metrik v2): SSIM 0.9922, FLIP 0.0536, Kantenanteil 0.0642 bei 7787 Maskenpixeln
COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```

Der erste Stand dieses Berichts ist Commit `69625269` auf `origin/main`;
diese Hash-/Log-Nachtragung folgt als reiner Berichts-Commit auf dem
Lane-Branch und wird ebenfalls auf `origin/main` gepusht.
