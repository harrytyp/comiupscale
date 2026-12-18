# Merge-Pruefung Sicht-/Coder-Branches 1218e

- Stand: 2026-12-18
- Lane-Branch: `build/sichtbranches-1218e`
- Basis: `origin/main` beim Start `07264e671882dbcba589c89cefb4bdfb7765df0a`
- Arbeitsbaum: `/opt/data/worktrees/comi-build`
- Rolle: build (Pruefung, Merges, Build, Push, Bericht; keine Quelltextfixes, kein Loeschen)

## Arbeitsbaum beim Start

`git status --short`:

```
 M scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat
?? opencode.json
?? run/
```

Diese fremden Aenderungen wurden unangetastet gelassen und nicht committet. Der
Build-Ordner `scummvm/fork/build-x11/` wurde fuer den Build aus dem Haupt-Repo
uebernommen und bleibt unversioniert.

## Offene Branches (Stand beim Start)

`git branch -r` zeigt auf `origin` nur `origin/main` (`07264e67`), `origin/master`
(`a969258c`) und nach dem Fetch auch `origin/release-pipeline-asset` (`a02bcfd6`).
Die Coder-Branches liegen als lokale Refs im gemeinsamen Repo (Sharing-Repo);
geprueft wurden die Briefings aus `used/` 17:55 bis 18:55 und die im Auftrag
genannten Gate-Branches.

| Branch | Commit | Issue | Dateien | Bericht/Belege | Entscheidung | Grund / Merge |
|---|---|---|---:|---|---|---|
| `wizard-teil2-40` | `61165c69` | #40 | 5 | ja: `reports/konform/issue40/wizard_naechster.md` (189 Zeilen), Code/Doku/Tests | **merge ja** | vollstaendig, Tests gruen, keine Loeschungen, keine neuen `getenv`; Merge `45049f19` (`--no-ff`) |
| `issue32-zuordnung` | `8f549596` | #32 | 3 | ja: `reports/konform/issue32/BEFUND.md` (182 Zeilen) + 2 PNG (3,78/3,98 MB) | **nein** | nur Bericht/Belege ohne behaupteten Fix; kein Code geaendert. Hinweis: `issue32-video-doku` auf main zitiert `8f549596` als Ausgangsbefund |
| `wizard-teil3-40` | `c8f9ccac` | #40 | 9 (Diff-Basis) | ja: `wizard_teil3.md`, Code/Doku/Tests | **nein** | laufende Lane `comi-w2` (Worktree aktiv, baut auf `wizard-teil2-40` auf) |
| `issue32-video-holen` | `66ba5692` | #32 | 3 | ja: `BEFUND_VIDEO_HOLEN.md` (165 Zeilen), README/install.sh | **nein durch diese Lane** | beim Start laufende Lane `comi-w1`; `origin/main` wurde waehrend des Laufs extern auf `a4008868` (`Merge branch 'issue32-video-holen'`) vorgeschoben |
| `sicht15-gate` | `6a907f1e` | #15 | 12 | ja: Sicht-HTML, `meta.json`, `vision_gate/ergebnis.json` | kein Merge noetig | Gate Exit 0 `bestanden` (beide Modelle einig `nein`); bereits in `origin/main` via `47a8e5d5` |
| `sicht15-ebenen` | `c1a4f498` | #15 | 12 | ja: Sicht-HTML, `meta.json`, `vision_gate/ergebnis.json` | kein Merge noetig | Gate Exit 0 `bestanden` (beide Modelle einig `nein`); bereits in `origin/main` via `6b8084b9` |
| `alpha34-sprinkel` | `b03f8c15` | #34 | 247 | ja: Befund, 239 PNG, Skripte, Tests | kein Merge noetig | bereits in `origin/main` via `9566813e` |
| `sicht63-gate` | `8c54a8d9` | #63 | 13 | ja: Sicht-HTML, `vision_gate/ergebnis.json` | kein Merge noetig | Gate Exit 0 `bestanden`; bereits in `origin/main` via `80c70cb3` |
| `aufraeumen68` | `0578b579` | #68 | 36 | ja: `archive/aufraeumen68/manifest.md` | kein Merge noetig | bereits in `origin/main` via `667601f9` |
| `issue36-text-objekt` | `b691c07b` | #36 | 11 im Beweis-Commit (+ 3 frueher) | ja: `reports/konform/BEFUND_36_BUILD.md`, Belege, Repro | kein Merge noetig | bereits in `origin/main` via `07264e67` |
| `sicht59-ebenen` | `baa387fc` | #59 | 10 | ja: Sicht-HTML, `vision_gate/ergebnis.json` | kein Merge noetig | Gate Exit 0 `bestanden` (beide Modelle einig `ja`); bereits in `origin/main` via `25390558` |
| `fix63-mort` | `ace81c7b` | #63 | 2 | ja: `reports/konform/issue63/BEFUND.md`, Pruefskript | kein Merge noetig | bereits in `origin/main` via `e1adfbf1` |
| `alligator59-ursache` | `25390558` | #59 | 10 (Merge `sicht59-ebenen`) | ja (ueber `sicht59-ebenen`) | kein Merge noetig | Branch-Ref ist bereits `origin/main`-Vorfahr (`25390558`); Worktree nicht mehr vorhanden |
| `issue32-video-doku` | `bebcaeb6` | #32 | 3 | ja: `BEFUND_VIDEO_DOKU.md` (179 Zeilen), README/setup.sh | kein Merge noetig | bereits in `origin/main` via `9dcb4647` |

Gate-Branches laut Auftrag nicht gemergt (Gate unklar / Kolja in `decisions/pending/`):
`sicht29-gate` (`d9db7c3c`, #29, 11 Dateien, Gate bestanden aber Messung widerspricht),
`sicht35-gate` (`3893e1e2`, #35, 11 Dateien, Gate Exit 2 unklar),
`sicht47-gate` (`9f5fe4be`, #47, 2 Dateien im letzten Commit, Gate unklar),
`sicht60-gate` (`9385b0e1`, #60, 13 Dateien, Gate unklar).
Soweit eine Branch-Ref bereits aus einem aelteren (zurueckgenommenen oder frueheren)
Stand in der Historie liegt, wurde kein neuer Merge angelegt.

## Pruefung `wizard-teil2-40`

- Diff `47a8e5d5...61165c69`: 5 Dateien, 637 Einfuegungen, 4 Loeschungen;
  `docs/LAUNCHER_PLAN.md`, `reports/konform/issue40/wizard_naechster.md`,
  `scripts/pack_manifest.py`, `setup_wizard/pipeline.py`,
  `tests/test_setup_wizard_pipeline.py`; keine Loeschungen, keine fremden Pfade.
- Bericht: Bestandsaufnahme HD-Textur/Musik/Videos/Versionierung, Aenderungen,
  Fehlerfaelle, Nachweise, Score-Zeile vorhanden. Videos als Lane #32 markiert.
- `getenv`: `grep -r getenv setup_wizard` = 0, `launcher/src` = 0 (unveraendert).
- Python-Tests (Exitcodes):
  `tests/test_setup_wizard_pipeline.py` 20 OK (`rc=0`),
  `tests/test_launcher_contract.py` 8 OK (`rc=0`),
  `tests/test_setup_wizard_bridge.py` 16 OK (`rc=0`),
  `tests/test_setup_config.py` 20 OK (`rc=0`),
  `tests/test_gui_plan.py` 16 OK (`rc=0`),
  `tests/test_pack_manifest.py` 5 OK (`rc=0`).
- `launcher/cargo.sh` wurde nicht ausgefuehrt: `launcher/` ist im Sparse-Worktree
  nicht ausgecheckt und der Branch aendert keine Launcher-Datei.

## Merge, Build, Push

- Merge `--no-ff` `wizard-teil2-40` -> `45049f19`.
- Waehrend des Laufs wurde `origin/main` extern von `07264e67` auf `a4008868`
  (`Merge branch 'issue32-video-holen'`) vorgeschoben. `origin/main` wurde danach
  in den Lane-Branch gemergt (`3eb69bcc`) und erneut gebaut.
- Build im Lane-Worktree `scummvm/fork/build-x11` (Build-Konfiguration/Objekte aus
  dem Haupt-Repo uebernommen, `ccache` nicht im PATH) mit
  `flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1`:
  **rc=0** (724 C++-Objekte + `LINK scummvm`; nach dem Sync-Merge erneut rc=0).
- Push: `git push origin HEAD:main` -> `a4008868..3eb69bcc  HEAD -> main`, `rc=0`.
- `git log --oneline origin/main -3` nach dem Merge-Push:

```
3eb69bcc Merge origin/main (a4008868 issue32-video-holen) in build/sichtbranches-1218e
a4008868 Merge branch 'issue32-video-holen': Issue #32 install.sh --holen holt HD-Videos von archive.org nach hd/videos
45049f19 Merge branch 'wizard-teil2-40': Issue #40 Setup-Wizard kennzeichnet HD-Version und Update
```

`git merge-base --is-ancestor wizard-teil2-40 origin/main` = `rc=0`;
`git merge-base --is-ancestor issue32-zuordnung origin/main` = `rc=1` (bewusst nicht
gemergt).

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(2026-12-18T19:48:28Z):

```
PSP: matched 5 von 5 Port-Frames gegen 9 Referenzframes, 0 davon leer, 3 verschiedene Bildinhalte
     Zusatz (Metrik v2): SSIM 0.9922, FLIP 0.0536, Kantenanteil 0.0642 bei 7787 Maskenpixeln
COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```

Nach dem Committen dieses Berichts folgt ein weiterer reiner Berichts-Commit auf
`build/sichtbranches-1218e` und ein Push auf `origin/main`.
