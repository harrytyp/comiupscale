# Merge-Pruefung Coder-Branches 1218g

- Stand: 2026-12-18
- Lane-Branch: `build/sichtbranches-1218g`
- Basis: `origin/main` beim Start `d97de2ddf307d14d8035f46f995259360788dd2a`
- Arbeitsbaum: `/opt/data/worktrees/comi-build`
- Rolle: build (Pruefung, Merge, Tests, Build, Push, Bericht; keine Quelltextfixes)

## Arbeitsbaum beim Start

`git status --short`:

```
 M scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat
?? opencode.json
?? run/
```

Diese fremden Aenderungen wurden unangetastet gelassen und nicht committet.
Fuer Tests/Build wurden `launcher/` und `reports/sicht/` per Sparse-Checkout
sichtbar gemacht, `scummvm/fork/build-x11/` aus dem Haupt-Repo in den
Lane-Worktree kopiert (unversioniert) und `launcher/target/` durch einen
direkten Cargo-Lauf unversioniert angelegt. Nichts davon wurde committet.

## Offene lokale Branches ab `d97de2dd` (Stand beim Start)

Beim Start waren `origin/main` und `build/sichtbranches-1218f` auf `d97de2dd`.
`git ls-remote --heads origin` zeigte nur `main` und
`release-pipeline-asset` (`a02bcfd6`). Die Coder-Branches liegen als lokale
Refs im Sharing-Repo. Alle lokalen Branches, die beim Start **nicht** Vorfahr
von `d97de2dd` waren (84 Stueck), stehen vollstaendig in der Tabelle im
Anhang (Commits = `rev-list --count d97de2dd..branch`, Dateien =
`git diff --name-only $(git merge-base d97de2dd branch)..branch | wc -l`,
Belege = Bericht/Beleg-Pfad in diesem Diff). `alligator59-ursache2` war beim
Start noch auf `07264e67` (Vorfahr von `d97de2dd`) und ist daher dort separat
aufgefuehrt.

### Aktuelle / auftragsrelevante Branches (Entscheidung)

| Branch | Commit | Issue | Commits / Dateien | Bericht/Belege | Entscheidung | Grund / Merge |
|---|---|---|---|---|---|---|
| `issue32-wizard-videos-32` | `f129995c` | #32 | 3 Commits seit `d97de2dd` (`5ceb9228`, `92c7195c`, `f129995c`), 10 Dateien gegen Merge-Basis; tatsaechlicher Merge-Delta 5 Dateien, +587/-11 | ja: `reports/konform/issue32/wizard_videos.md` (192 Z.), Python-Tests `VideoStepTest` (9), Ausgaben/Trockenlauf/ffmpeg-Pruefung/Score | **merge ja** | vollstaendig, Tests gruen, keine Loeschungen, keine neuen `getenv`, keine fremden Pfade; `--no-ff` Merge `fc1b8334` |
| `alligator59-ursache2` | beim Start `07264e67`, dann `75cfbf40` | #59 | beim Start bereits Vorfahr von `d97de2dd`; waehrend des Laufs von Lane `comi-w2` auf `75cfbf40` vorgerueckt (1 Commit, 4 Dateien, +79/+3 PNG) | `reports/konform/BEFUND_59_URSACHE.md` + 3 PNG | **nein durch diese Lane** (extern bereits auf main) | laufende Lane `comi-w2`; waehrend des Laufs extern als Merge `83dd9dad` (20:24:47Z) auf `origin/main` gemergt, nicht doppelt gemergt; `origin/main` danach in Lane gemergt (`abe6c5e5`) |
| `alligator59-anker` | `d97de2dd` | #59 | 0 eigene Commits (Ref = `d97de2dd`) | nein (noch kein Commit) | **nein** | laufende Lane `comi-w1`, Briefing `20261218-2023-briefing-comi-59-anker-fix.md`; nicht anfassen |
| `issue32-zuordnung` | `8f549596` | #32 | 1 Commit, 3 Dateien (+182 Z., 2 PNG) | `reports/konform/issue32/BEFUND.md` + 2 PNG | **nein** | nur Bericht/Belege, kein behaupteter Fix; bereits 1218e so entschieden, weiterhin nicht auf main |
| `wizard-teil3-40` | `c8f9ccac` | #40 | bereits auf main (`6ced1764`) | `reports/konform/issue40/wizard_teil3.md` | kein Merge noetig | Vorfahr von `d97de2dd`/`origin/main` |
| `wizard-teil4-40` | `a5f1b77b` | #40 | bereits auf main (`ee603143`) | `reports/konform/issue40/wizard_teil4.md` | kein Merge noetig | Vorfahr von `d97de2dd`/`origin/main`, Merge-Basis von `issue32-wizard-videos-32` |
| `issue32-video-doku` | `bebcaeb6` | #32 | bereits auf main (`9dcb4647`) | `BEFUND_VIDEO_DOKU.md` | kein Merge noetig | Vorfahr von `origin/main` |
| `issue32-video-holen` | `66ba5692` | #32 | bereits auf main (`a4008868`) | `BEFUND_VIDEO_HOLEN.md` | kein Merge noetig | Vorfahr von `origin/main`; im `issue32-wizard-videos-32`-Branch enthalten |
| `sicht29-gate` | `d9db7c3c` | #29 | bereits Vorfahr von `origin/main` | Sicht-HTML/`vision_gate` | kein Merge noetig | Gate-Branch laut Auftrag nicht anfassen; liegt bereits in der Historie |
| `sicht35-gate` | `3893e1e2` | #35 | bereits Vorfahr von `origin/main` | Sicht-HTML/`vision_gate` | kein Merge noetig | Gate-Branch laut Auftrag nicht anfassen; liegt bereits in der Historie |
| `sicht60-gate` | `9385b0e1` | #60 | bereits Vorfahr von `origin/main` | Sicht-HTML/`vision_gate` | kein Merge noetig | Gate-Branch laut Auftrag nicht anfassen; liegt bereits in der Historie |
| `sicht47-gate` | `9f5fe4be` | #47 | 2 Commits, 14 Dateien | Sicht-HTML/`vision_gate` | **nein** | Gate offen / Kolja (`decisions/pending/`), laut Auftrag nicht mergen |

Weitere Gate-/Altbranches `sicht15-gate`, `sicht15-ebenen`, `sicht59-gate`,
`sicht59-gate-clean`, `sicht59-ebenen`, `sicht63-gate`, `fix63-mort`,
`issue36-text-objekt`, `wizard-modell40`, `build/pruefen-40` und
`alligator59-ursache` sind Vorfahren von `origin/main`, brauchen also keinen
Merge.

## Pruefung `issue32-wizard-videos-32` gegen `d97de2dd`

- Diff-Umfang des Branches gegen die Merge-Basis: 10 Dateien, +1108/-18;
  davon entfallen `issue32-video-doku`/`issue32-video-holen` bereits auf `main`.
  Der tatsaechliche Merge `fc1b8334` aenderte genau:
  `docs/ASSET_PIPELINE.md`, `docs/LAUNCHER_PLAN.md`,
  `reports/konform/issue32/wizard_videos.md`, `setup_wizard/pipeline.py`,
  `tests/test_setup_wizard_pipeline.py` (5 Dateien, +587/-11).
- Keine Loeschungen, keine fremden Pfade, `git diff --check` rc=0.
- Bericht `wizard_videos.md` vorhanden und vollstaendig: Tabelle Schritt/
  Erkennung/Holen/ffmpeg, Umsetzung, Abweichungen, vier Ausgabelagen,
  Fehlerfaelle, Python-Tests, `getenv`-Zaehlungen, Pruefzeilen, offene Grenze,
  Score.
- Keine neuen `getenv`: `gfx.cpp` 21, `setup_wizard` 0, `launcher/src` 0.
- `step_videos` (Zeile 786 ff.): erkennt `<SAN>.mp4`, ignoriert `.ia.mp4`,
  ruft `scripts/install.sh --holen --ziel` nur bei fehlenden Videos,
  `dry_run` bleibt ohne Subprozess/Netz, prueft `PATH` bzw.
  `[comi] ffmpeg_path` aus `scummvm.ini`. Kein zweiter Download-Weg,
  `hole_videos` in `scripts/install.sh` unveraendert.

## Betriebspruefungen (nach Merge `fc1b8334` / `abe6c5e5`)

| Pruefung | Ergebnis | rc |
|---|---|---:|
| `venv/bin/python3 tests/test_setup_wizard_pipeline.py` | 41 Tests OK (inkl. 9 `VideoStepTest`) | 0 |
| `python3 tests/test_setup_wizard_pipeline.py` (Shell, `pyfiglet`) | 41 Tests OK | 0 |
| `venv/bin/python3 tests/test_setup_config.py` | 21 Tests OK | 0 |
| `python3 tests/test_launcher_contract.py` | 8 Tests OK | 0 |
| `venv/bin/python3 tests/test_setup_wizard_bridge.py` | 16 Tests OK | 0 |
| `venv/bin/python3 tests/test_gui_plan.py` | 16 Tests OK | 0 |
| `venv/bin/python3 tests/test_convert_ost.py` | 12 Tests OK | 0 |
| `python3 setup.py --version` | `COMI Upscaled v0.1.0` | 0 |
| `bash -n scripts/install.sh` | keine Ausgabe | 0 |
| `bash scripts/install.sh --help \| grep -F 'HD-Videos:'` | `HD-Videos: <ziel>/hd/videos/<SAN>.mp4 (Quelle: https://archive.org/details/COMI_4k)` | 0 |
| `bash scripts/install.sh --holen --trocken --ziel <scratch>` | 15 Video(s) geplant, nichts heruntergeladen; 3 Aenderungspakete geplant; `fehlt: 9` (Trockenlauf, kein Download) | 1 (erwartet) |
| `./launcher/cargo.sh test --test videos` | 7 passed, 0 failed | 0 |
| `./launcher/cargo.sh test --test pipeline_components` | 6 passed, 0 failed | 0 |
| `./launcher/cargo.sh test --test repair_button` | 5 passed, 0 failed | 0 |
| `./launcher/cargo.sh test --test music` | 5 passed, 0 failed | 0 |
| `getenv` (`gfx.cpp` / `setup_wizard` / `launcher/src`) | 21 / 0 / 0 | 0 |

`step_videos`-Fehlerfaelle sind durch die 9 `VideoStepTest`-Selbsttests
abgedeckt (vorhanden, Trockenlauf ohne Netz, `.ia.mp4` allein/neben echt,
Holen ueber Skript, Fehlschlag, `ffmpeg` fehlt, `ffmpeg_path` aus INI,
falscher `ffmpeg_path`, fehlendes Skript). Der echte archive.org-Metadaten-
Trockenlauf wurde ohne Video-/Paketdownload ausgefuehrt.

## Merge, Build, Push

- Merge `--no-ff` `issue32-wizard-videos-32` -> `fc1b8334` (Eltern
  `d97de2dd` und `f129995c`).
- Waehrend des Laufs wurde `origin/main` extern von `d97de2dd` auf
  `83dd9dad` (`Merge branch 'alligator59-ursache2'`) vorgeschoben.
  `origin/main` wurde in den Lane-Branch gemergt -> `abe6c5e5`.
- Build im Lane-Worktree `scummvm/fork/build-x11` mit
  `flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1`:
  - erster Lauf nach Merge `fc1b8334`: **rc=0**, 1237 Log-Zeilen,
    736 `C++`-Uebersetzungen, `LINK scummvm`; Binary
    `scummvm/fork/build-x11/scummvm` 67,956,496 Bytes (2026-12-18 20:24Z).
  - erneuter Lauf nach Merge `origin/main` (`abe6c5e5`): **rc=0**,
    keine ausstehenden Uebersetzungen (0 Log-Zeilen).
- Push: `git push origin HEAD:main` -> `83dd9dad..abe6c5e5  HEAD -> main`,
  rc=0; `git ls-remote --heads origin main` = `abe6c5e5d3de5ebf890e9518c8ed1c684b3e03c9`.
- `git merge-base --is-ancestor issue32-wizard-videos-32 origin/main` = rc=0.
- `git merge-base --is-ancestor issue32-zuordnung origin/main` = rc=1
  (bewusst nicht gemergt).
- `git log --oneline origin/main -3` nach dem Push:

```
abe6c5e5 Merge origin/main (83dd9dad alligator59-ursache2) in build/sichtbranches-1218g
83dd9dad Merge branch 'alligator59-ursache2': Issue #59 Befund Ursache doppelter Alligatorkopf (Kostuem 0171, Zuordnung/Platzierung)
75cfbf40 Befund #59: Ursache doppelter Alligatorkopf (Kostuem 0171, Zuordnung/Platzierung)
```

Der `issue32`-Merge `fc1b8334` ist darin enthalten (`git log --oneline
--first-parent origin/main -6` zeigt `abe6c5e5`, `fc1b8334`, `d97de2dd`,
`69625269`, `ee603143`, `6ced1764`).

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(Exitcode 0, Stand 2026-12-18T20:25:00Z):

```
PSP: matched 5 von 5 Port-Frames gegen 9 Referenzframes, 0 davon leer, 3 verschiedene Bildinhalte
     Zusatz (Metrik v2): SSIM 0.9922, FLIP 0.0536, Kantenanteil 0.0642 bei 7787 Maskenpixeln
COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```

Kein Score-Effekt wie erwartet: COMI 12 offene Issues / 982 HD-Objekte /
0 fehlende State-Dateien.

## Anhang: alle 84 beim Start offenen lokalen Branches ab `d97de2dd`

Format: `Branch | Tip | Commits | Dateien | Bericht/Belege | Entscheidung | Grund`.
Alle Zeilen ohne Sondervermerk sind Altbestand ausserhalb dieses Auftrags
(#32/#40); in 1218g nicht gemergt, weil nicht neu beauftragt/keine Lane dafuer
in diesem Lauf aktiv.

| Branch | Tip | Commits | Dateien | Belege | Entscheidung | Grund |
|---|---|---:|---:|---|---|---|
| a69-objekte | 19f1a5af | 1 | 4 | ja | nein | Altbestand/ausserhalb Auftrag |
| archive-limits-tests | b1b7eba3 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| befund-register | 18c00c3a | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| bildfolge-abdeckung | 63a48dff | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| bildfolge-probe | 958cb9f1 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| build-restore | 0d5a54bc | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| build/buendel-4 | ec17c93c | 9 | 13 | ja | nein | Altbestand/ausserhalb Auftrag |
| build/i18n-modul-pruefung | b5a81539 | 2 | 5 | ja | nein | Altbestand/ausserhalb Auftrag |
| build/pruefung-main-snapshots | 24a28d3e | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| build/snapshots-logs | cbfd2ddd | 1 | 3 | ja | nein | Altbestand/ausserhalb Auftrag |
| build/suite-2566 | 72ba00f1 | 1 | 1 | ja | nein | Altbestand/ausserhalb Auftrag |
| build/testbuendel-1220 | edf1fcae | 8 | 7 | ja | nein | Altbestand/ausserhalb Auftrag |
| comi-hd/t_29580647 | 08194278 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-agents-handoff | 89a29045 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-assets-zahlen | 5165106a | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-build-windows | 74f11035 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-change-plan | 2546cd6a | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-docs-index | 151ecb5e | 3 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-fifo-kommando | fb41eacb | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-fork-plan | e77cf851 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-hd-luecken-zahlen | 937aa1ef | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-launcher-nachzug | 1585d373 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-regel1 | 9d2ec568 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-release-process | 71423f8f | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-repo-structure | e4916dc5 | 2 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-script-inventory | fe792ebe | 2 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-script-inventur | c0c23a65 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-status | 68e38fbf | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-status-historisch | de3206f1 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-texture-pipeline | daacef1a | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| doku-zaehler-versatz | 25c1096c | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| engine-crlf | 02afaec1 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| engine-files-katalog | 7ad72684 | 1 | 3 | ja | nein | Altbestand/ausserhalb Auftrag |
| express-enginepfad | 4401b005 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| feature/alpha-bleed | 28eed280 | 1 | 24 | ja | nein | Altbestand/ausserhalb Auftrag |
| feature/alpha-bleed-rebuild | 2ac74128 | 1 | 0 | nein | nein | Altbestand/ausserhalb Auftrag |
| fix/lane-a29 | e156d757 | 1 | 0 | nein | nein | Altbestand/ausserhalb Auftrag |
| fix/lane-b-shadow2 | c0f3abb1 | 1 | 3 | ja | nein | Altbestand/ausserhalb Auftrag |
| fix/lane-b53e | 6dd6133e | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| fix/lane-c-green | 76dc6c21 | 2 | 4 | ja | nein | Altbestand/ausserhalb Auftrag |
| fix/lane-c-green2 | 33b27c8a | 4 | 9 | ja | nein | Altbestand/ausserhalb Auftrag |
| fix/lane-c38x | 29865c0d | 1 | 1 | nein | nein | Altbestand/ausserhalb Auftrag |
| fix/lane-c55c | 26752858 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| fix/lane-c9a-o2 | f3133138 | 1 | 7 | ja | nein | Altbestand/ausserhalb Auftrag |
| fix/lane-ebenen3 | 5c8cc10f | 1 | 6 | ja | nein | Altbestand/ausserhalb Auftrag |
| fix/lane-satztext | 1c0a83c1 | 1 | 1 | ja | nein | Altbestand/ausserhalb Auftrag |
| i18n-hilfe-texte | 922ff454 | 1 | 3 | ja | nein | Altbestand/ausserhalb Auftrag |
| install-state | d47704f5 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| issue32-wizard-videos-32 | f129995c | 3 | 10 | ja | **ja** | vollstaendig, Tests gruen, Merge `fc1b8334` |
| issue32-zuordnung | 8f549596 | 1 | 3 | ja | nein | nur Bericht/Belege, kein Fix (1218e) |
| json-robustheit | f5f3533d | 2 | 3 | ja | nein | Altbestand/ausserhalb Auftrag |
| launcher-63b | 08309b28 | 1 | 8 | ja | nein | Altbestand/ausserhalb Auftrag |
| launcher-acceptance-doku | 12d75b45 | 1 | 1 | ja | nein | Altbestand/ausserhalb Auftrag |
| launcher-archive | 243d77f9 | 1 | 6 | ja | nein | Altbestand/ausserhalb Auftrag |
| launcher-components | dbe0d317 | 1 | 4 | ja | nein | Altbestand/ausserhalb Auftrag |
| launcher-doku-wiring | 90be277f | 1 | 3 | ja | nein | Altbestand/ausserhalb Auftrag |
| logpreview-tests | 9c95b9ba | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| music-tests | 5e14f7e7 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| packcheck-bausteine | 490bfa40 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| pipeline-tests | 8f4d2606 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| pipeline-volltest | f1d19422 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| platform-url-tests | ebe8cc6f | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| regress-harness | de5e529e | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| schliessen24 | 7619814a | 1 | 1 | ja | nein | Altbestand/ausserhalb Auftrag |
| schluss-37 | bd556c31 | 1 | 1 | ja | nein | Altbestand/ausserhalb Auftrag |
| scummvm-hd-tab-de | 7eb8c462 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| settings-kanal | 664087df | 1 | 5 | ja | nein | Altbestand/ausserhalb Auftrag |
| sicht47-gate | 9f5fe4be | 2 | 14 | ja | nein | Gate offen / Kolja (`decisions/pending/`) |
| skript-comi-mcp-pfade | 5737051a | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| test/upscale-variants | cadc466a | 4 | 118 | ja | nein | Altbestand/ausserhalb Auftrag |
| tests-before-after | f1d7b63a | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| tests-catalog | 4c7892f0 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| tests-check-setup | d4fe40e1 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| tests-crop-pair | efd3c3a2 | 2 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| tests-engine-versions | a1030cbc | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| tests-final-sweep | 8b2f9e6f | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| tests-logpreview-rs | 9fd1b6fe | 2 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| tests-music-rs | 25f99a6d | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| tests-packcheck | b964e437 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| tests-pipeline-rs | 592606c4 | 2 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| tests-room-by-room | 53dcefb7 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| tests-steps-diff | d98b2b41 | 2 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| tests-steps-room | 74df969b | 2 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |
| theme-helligkeit | 777ce4a6 | 1 | 2 | ja | nein | Altbestand/ausserhalb Auftrag |

Dieser Bericht wird als Commit auf `build/sichtbranches-1218g` per
Fast-Forward auf `origin/main` gepusht; der Merge-/Build-Stand bleibt `abe6c5e5`.
