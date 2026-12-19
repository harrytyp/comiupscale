# Merge-Bericht Build-Lane 1219r (Sammel 1219r, Issue #40)

Stand: 2026-12-19, Lane `build/sammel-1219r`, Arbeitsbaum
`/opt/data/worktrees/comi-build`. `git fetch --prune origin` ausgefuehrt.
Kein Code geaendert, kein neuer `getenv`-Name, keine Assets, nichts geloescht
oder verschoben, kein Tag, kein Release, keine Issues geschlossen, keine
Issue-Kommentare. Fremde Aenderungen am Arbeitsbaum
(`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`, untracked
`opencode.json`, `run/`) blieben unberuehrt und unversioniert. Lokaler Build
(`scummvm/fork/build-x11/`, `build.log`) ist untracked und nicht im Commit.

## origin/main

- vorher (fetch 12:13): `b9e22e12` "Bericht: Build-Lane 1219l mergt nur (#60 Teil 8) und m3-layer (M3-Nachpruefung), Build/Regress rc 0"
- nachher: dieser Berichts-Commit auf `origin/main` (kein Branch-Merge noetig,
  alle Kandidaten waren bereits Vorfahren von `origin/main`).

## Branch-Pruefung

Alle Kandidaten sind bereits in `origin/main` enthalten: `git log --oneline
origin/main..<branch>` ist jeweils leer (0 Commits), `git diff --stat
origin/main...<branch>` leer, `git diff --check origin/main...<branch>` rc 0,
`git merge --no-ff <branch>` meldet "Already up to date." rc 0 und
`git merge-base --is-ancestor <branch> HEAD` rc 0. Die Inhalte wurden auf
`origin/main` gegengeprueft (nicht zurueckgenommen).

- `m4-daten` (`d2aef534`, 2026-12-13 17:23:47 +0000): 0 Commits ueber
  `origin/main`; bereits gemergt (M4 als `667cac14`, M5/Ebenen15 ueber
  `6f3c2f08`/`4d2a71db`). Kein Merge in diesem Lauf. Inhalt auf main:
  `reports/konform/BEFUND_M4.md` vorhanden, `config/object_map.json` Objekt
  114 mit `"suppress": false` (Zeile 1576) und `"treffer_min": 35` (Zeile
  1577). Pfadpruefung des Merge-Diffs leer (0 Dateien); die historische
  M4-Aenderung beruehrte `scummvm/fork/engines/scumm/gfx.cpp`,
  `hd_object_manager.cpp/.h`, `config/object_map.json` und
  `reports/konform/BEFUND_M4.md` (keine `hd/`-Assets, keine Rohdumps).
  Kein `akos.cpp` angefasst.
- `issue40-release-link` (`001a3cb9`, 2026-12-18 20:49:39 +0000): 0 Commits
  ueber `origin/main`; bereits gemergt mit `a3020504`. Kein Merge in diesem
  Lauf. Commit-Diff gegen Eltern: nur `docs/RELEASE-LINK.md` und
  `reports/konform/issue40/release_link.md` (Doku/Bericht, keine Assets, kein
  Code unter `scummvm/`, keine Datei > 1 MB). Kein Tag gesetzt, kein Release
  ausgeloest.
- `issue40-readme` (`4441c046`, 2026-12-18 20:38:42 +0000): 0 Commits ueber
  `origin/main`; bereits gemergt mit `f7dd46d7`. Kein Merge in diesem Lauf.
  Commit-Diff: `README.md`, `docs/CD_QUALITY_MUSIC.md`, `docs/FAQ.md`,
  `docs/INSTALL-DETAILS.md`, `docs/LAUNCHER.md`,
  `reports/konform/issue40/readme_vereinfacht.md` (nur Doku/Bericht, keine
  Assets, kein Code unter `scummvm/`, keine Datei > 1 MB).
- `issue40-doku-tabelle` (`c6e6d51d`, 2026-12-19 06:16:33 +0000): 0 Commits
  ueber `origin/main`; bereits gemergt mit `6793cf84`. Kein Merge in diesem
  Lauf. Commit-Diff: `docs/INSTALL-DETAILS.md`,
  `reports/konform/BEFUND_40_ASSETS.md` (nur Doku/Bericht, keine Assets, kein
  Code unter `scummvm/`, keine Datei > 1 MB).

Kein Branch war zu mergen; alle vier haben > 2 Minuten ruhig gelegen (letzte
Commits 13.12./18.12./19.12.) und im Lane-Worktree lagen keine eigenen
uncommitteten Aenderungen. Keine Lane-Worktrees fuer diese Branchs mehr
vorhanden (nur `comi-w8` mit fremdem `tests-steps-room`-Stand).

## Gate-Branchs (nicht gemergt, nicht angefasst, unveraendert)

- `fix35-cursorblank` (`2abe4cd6`, 3 Commits ueber `origin/main`): auf
  Rate-Limit wartend (`Vision-Gate` bis 2026-12-21T10:30Z `RATE_LIMITED`).
- `fix60-wartesymbol` (`eabc7a85`, 3 Commits ueber `origin/main`): auf
  Rate-Limit wartend.
- `fix29-a0schatten` (`2fd0ae41`, 2 Commits ueber `origin/main`): auf
  Rate-Limit wartend.
- `issue36-brett-text` (`1022ca3b`, 0 Commits ueber `origin/main`): bereits
  Vorfahre von `origin/main`, unveraendert gelistet.
- `alligator59-anker` (`f467a308`, 0 Commits ueber `origin/main`): bereits
  Vorfahre von `origin/main`, unveraendert gelistet.

## Pruefungen

- `git diff --check` rc 0; `git diff --check origin/main...HEAD` rc 0.
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = **21** (nicht
  erhoeht, unveraendert auf main).
- Zielschalter in `scummvm/fork/engines/scumm/gfx.cpp` (alle **0** Treffer):
  `HD_66_FIX`, `HD_OBJ_QUEUE`, `HD_OBJ_TREFFER_MIN`, `HD_SUPPRESS_OBJ`,
  `HD_OFF_UNTIL`, `HD_HEAL_SKIP_INV`, `HD_LEGACY_CAMX`, `HD_MOUSE_AT`,
  `HD_MOUSE_AT2`, `HD_SD_CURSOR_ONLY`, `HD_SUPPRESS_CURSOR`, `HD_PF_*`,
  `HD_CURSOR_*`; zusaetzlich `HD_EBENEN_FIX` 0, `HD_GUI_OVER_HD` 0.
  `HD_LAYER_MODEL` weiter vorhanden (5 Vorkommen, Default aus).
- Build im Lane-Verzeichnis `scummvm/fork/build-x11` (frisch mit denselben
  configure-Flags wie `config.log` konfiguriert, `ccache` 4.11.2,
  `flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1` ueber
  `build-lane.sh`): **BUILD_RC=0**, `LINK scummvm`.
- Regress: `/opt/data/local/comi-hd-repo/venv/bin/python3
  /opt/data/projects/comi-hd/harness/regress.py
  /opt/data/projects/comi-hd/harness/baseline.json` im Haupt-Repo-Baum
  (Lane-Worktree ist sparse ohne `reports/sicht`): `Faelle: 33 Baseline, 38
  jetzt, 5 neu` (`19, 30, 65, 66, 67`), `keine Regression`, **REGRESS_RC=0**.

## Default-Sichtpaar Raum 44 (ohne `HD_LAYER_MODEL`)

Zwei frische Laeufe `SICHT_OUT=... bash
/opt/data/projects/comi-hd/autopilot/sicht.sh 29 44 0` (Ausgaben in
`/opt/data/cache/scratch/opencode/sicht1219r/{before,after}`, nicht
versioniert; `hd.png` ist 1677824 B > 1 MB und daher kein Commit):

- vorher/Referenz mit Binary aus `/opt/data/local/comi-hd-repo/scummvm/fork/build-x11/scummvm`:
  `abbruch nach 18 s, rc=0 h=33 r=33`, Paar `h00018.ppm/r00018.ppm`
  Korrelation 0.979 -> sicher, `ausrichtung.txt` = `sicher`,
  `abweichung_pixel=398771`.
- nachher/mit Lane-Binary aus
  `/opt/data/worktrees/comi-build/scummvm/fork/build-x11/scummvm`: `abbruch
  nach 18 s, rc=0 h=33 r=33`, dasselbe Paar, Korrelation 0.979 -> sicher,
  `ausrichtung.txt` = `sicher`, `abweichung_pixel=398771`.
- `hd.png` sha256 beide Laeufe identisch:
  `1d384724a0d99c8890bca84de9d757a1a36c7716d788a4c18e8f36664db05b69`.
  `8bit.png` sha256 beide Laeufe identisch:
  `ccd8cdd48d34badda1d815b30838c8778e2be0c5e800e10f2b0b348633d11f03`.
  `cmp` auf `hd.png` rc 0 (0 Byte Unterschied, `diff_share` 0).

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(Stand 2026-12-19T12:14:58Z):

```
COMI: 8 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```

`gh issue list --state open` zeigt 8 offene Issues (#29, #34, #35, #36, #40,
#60, #63, #68), unveraendert. Keine Issue-Aktion.

## Ergebnis

- 4 nicht-sichtbare Kandidaten geprueft, alle bereits Vorfahren von
  `origin/main` (0 Commits zu mergen); 0 Merges in diesem Lauf, 0
  uebersprungene Fehlschlaege.
- Build rc 0, Regress rc 0, Default-Sichtpaar Raum 44 identisch (sha256
  gleich), getenv 21, Zielschalter 0.
- 5 Gate-Branchs unveraendert gelistet (3 auf Rate-Limit wartend, 2 bereits
  auf main), keine angefasst.
- 1 Bericht (`reports/sicht/merge-1219r-report.md`), 0 Issues geschlossen.
