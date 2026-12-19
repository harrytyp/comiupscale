# Merge-Bericht Build-Lane 1219s (Sammel 1219s, Schwerpunkt `nur` / #60 DISPLAYMESSUNG)

Stand: 2026-12-19, Lane `build/sammel-1219s`, Arbeitsbaum
`/opt/data/worktrees/comi-build`. `git fetch --prune origin` ausgefuehrt.
Kein Code geaendert, kein neuer `getenv`-Name, keine Assets, nichts geloescht
oder verschoben, kein Tag, kein Release, keine Issues geschlossen, keine
Issue-Kommentare. Fremde Aenderungen am Arbeitsbaum
(`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`, untracked
`opencode.json`, `run/`) blieben unberuehrt und unversioniert. Kein
Build-Lauf noetig, weil kein Code gemergt wurde; `harness/regress.py` rc 0.

## origin/main

- vorher (fetch 12:29): `f18e7dd1` "Bericht: Build-Lane 1219r prueft M4 und
  issue40-Branchs (alle bereits auf origin/main), Build/Regress rc 0"
- nachher: dieser Berichts-Commit auf `origin/main` (Basis `f18e7dd1`,
  0 Branch-Merges noetig; `nur` war bereits Vorfahre).

## Kandidat `nur` (#60 DISPLAYMESSUNG)

- Kopf `11271dfe` (2026-12-19 10:29:37 +0000, ruhig > 2 min).
- `git log --oneline origin/main..nur` leer (0 Commits), `git diff --stat
  origin/main...nur` leer, `git diff --check origin/main...nur` rc 0.
- Bereits in `origin/main` gemergt mit `--no-ff` als `94c6eade` (Build-Lane
  1219l). `git merge --no-ff nur` = "Already up to date." rc 0;
  `git merge-base --is-ancestor nur HEAD` rc 0.
- Inhalt auf `origin/main` gegengeprueft (nicht zurueckgenommen):
  `reports/konform/issue60/DISPLAYMESSUNG.md` (156 Z.), `reports/sicht/60-display/f0068_block.png`
  (452819 B), `f0160_block.png` (474821 B), `vision_gate/ergebnis.json`,
  `vision_gate/montage.png` (387147 B). Kein Revert, kein Revert-des-Reverts
  noetig.
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` auf `origin/main` = **21**
  (unveraendert). Keine Aenderung an `scummvm/`, `config/`, `hd/`, `harness/`,
  `scripts/`, `decisions/`.

## Weitere nicht-sichtbare Branchs (geprueft, nicht gemergt)

Alle folgenden sind offen gegenueber `origin/main` (`git branch --no-merged
origin/main`, 93 Branchs gesamt) und wurden nur gelesen/gelistet. Kein Merge,
weil nicht kriteriumskonform fuer diesen Lauf oder `docs/`/fremde Belege
geschuetzt sind:

- `doku-*` und `launcher-doku-wiring`, `befund-register`: aendern `docs/`
  (laut Auftrag nur lesen / nicht anfassen); zusaetzlich teils ueberlappend
  (`docs/STATUS.md`, `docs/SCRIPT_INVENTORY.md`, `docs/LAUNCHER.md`).
  Namen/Koepfe: `doku-agents-handoff` 89a29045, `doku-assets-zahlen` 5165106a,
  `doku-build-windows` 74f11035, `doku-change-plan` 2546cd6a, `doku-docs-index`
  151ecb5e, `doku-fifo-kommando` fb41eacb, `doku-fork-plan` e77cf851,
  `doku-hd-luecken-zahlen` 937aa1ef, `doku-launcher-nachzug` 1585d373,
  `doku-regel1` 9d2ec568, `doku-release-process` 71423f8f,
  `doku-repo-structure` e4916dc5, `doku-script-inventory` fe792ebe,
  `doku-script-inventur` c0c23a65, `doku-status` 68e38fbf,
  `doku-status-historisch` de3206f1, `doku-texture-pipeline` daacef1a,
  `doku-zaehler-versatz` 25c1096c, `launcher-doku-wiring` 90be277f,
  `befund-register` 18c00c3a.
- Fremde `reports/sicht/`-Belege bzw. Gate-/Sichtbranchs (nicht anfassen):
  `build/sichtbranches-1218h` a371207e, `build/sichtbranches-1219m` b2b15c2d,
  `build/sichtbranches-1219n` 60495439 (Bericht zu Gate-Branch
  `fix60-wartesymbol`), `build/sichtbranches-1219o` 6cf5715f,
  `build/sichtbranches-1219p` 4388b1c9, `build/sichtbranches-1219q` 7d0631be,
  `sicht35-rueck` 156dc64e (Gate Exit 2, Dateien > 1 MB, Root-Datei),
  `sicht47-gate` 9f5fe4be (Sichtbeleg/Gate).
- Code-/Test-Branchs unter `launcher/` bzw. `tests/` (nicht Doku-only):
  `archive-limits-tests` b1b7eba3, `build-restore` 0d5a54bc,
  `build/i18n-modul-pruefung` b5a81539, `build/pruefung-main-snapshots` 24a28d3e,
  `build/snapshots-logs` cbfd2ddd, `build/testbuendel-1220` edf1fcae,
  `engine-crlf` 02afaec1, `express-enginepfad` 4401b005,
  `i18n-hilfe-texte` 922ff454, `install-state` d47704f5,
  `json-robustheit` f5f3533d, `launcher-63b` 08309b28,
  `launcher-archive` 243d77f9, `launcher-components` dbe0d317,
  `logpreview-tests` 9c95b9ba, `music-tests` 5e14f7e7,
  `packcheck-bausteine` 490bfa40, `pipeline-tests` 8f4d2606,
  `pipeline-volltest` f1d19422, `platform-url-tests` ebe8cc6f,
  `settings-kanal` 664087df, `tests-before-after` f1d7b63a,
  `tests-catalog` 4c7892f0, `tests-check-setup` d4fe40e1,
  `tests-crop-pair` efd3c3a2, `tests-engine-versions` a1030cbc,
  `tests-final-sweep` 8b2f9e6f, `tests-logpreview-rs` 9fd1b6fe,
  `tests-music-rs` 25f99a6d, `tests-packcheck` b964e437,
  `tests-pipeline-rs` 592606c4, `tests-room-by-room` 53dcefb7,
  `tests-steps-diff` d98b2b41, `tests-steps-room` 74df969b,
  `theme-helligkeit` 777ce4a6.
- Pfadregel verletzt (`scummvm/`, `config/`, `hd/`, `harness/`, `scripts/`,
  `decisions/` beruehrt) oder sichtbare Wirkung: `fix/lane-c38x` 29865c0d,
  `bildfolge-abdeckung` 63a48dff, `bildfolge-probe` 958cb9f1,
  `comi-hd/t_29580647` 08194278, `regress-harness` de5e529e,
  `scummvm-hd-tab-de` 7eb8c462, `skript-comi-mcp-pfade` 5737051a,
  `engine-files-katalog` 7ad72684, `fix/lane-b-shadow2` c0f3abb1,
  `fix/lane-c9a-o2` f3133138, `feature/alpha-bleed` 28eed280,
  `build/issue36-revert-fix-1219` aa229470, `build/buendel-4` ec17c93c,
  `fix/lane-c-green` 76dc6c21, `fix/lane-c-green2` 33b27c8a,
  `test/upscale-variants` cadc466a.
- Alte Befund-/Report-Branchs ohne aktuellen offenen Issue-Bezug (teils
  Laufskripte, Probe-Rohdaten, Bildbeleg oder fremder Abschlussbericht; nicht
  Teil dieses `nur`-Sweeps): `a69-objekte` 19f1a5af,
  `fix/lane-b53e` 6dd6133e (enthaelt `run_53e.sh`), `fix/lane-c55c` 26752858
  (enthaelt `run_55c.sh`), `fix/lane-ebenen3` 5c8cc10f (Probe-TXT),
  `fix/lane-satztext` 1c0a83c1, `launcher-acceptance-doku` 12d75b45,
  `schliessen24` 7619814a, `schluss-37` bd556c31, `build/suite-2566` 72ba00f1.

## Gate-Branchs (unveraendert, nicht angefasst, nicht gemergt)

- `fix35-cursorblank` (`2abe4cd6`, 3 Commits ueber `origin/main`, 11:08:25):
  Vision-Gate bis 2026-12-21T10:30Z `RATE_LIMITED` (Exit 2).
- `fix60-wartesymbol` (`eabc7a85`, 3 Commits ueber `origin/main`, 11:23:02):
  Vision-Gate Exit 2 unklar, wartet auf Rate-Limit-Ende.
- `fix29-a0schatten` (`2fd0ae41`, 2 Commits ueber `origin/main`, 11:56:49):
  Vision-Gate Exit 2 unklar, wartet auf Rate-Limit-Ende.
- `issue36-brett-text` (`1022ca3b`, 0 Commits ueber `origin/main`): bereits
  Vorfahre von `origin/main`, unveraendert gelistet.
- `alligator59-anker` (`f467a308`, 0 Commits ueber `origin/main`): bereits
  Vorfahre von `origin/main`, unveraendert gelistet.

## Pruefungen

- `git diff --check` rc 0.
- `git merge-base --is-ancestor nur HEAD` rc 0.
- Regress: `/opt/data/local/comi-hd-repo/venv/bin/python3
  /opt/data/projects/comi-hd/harness/regress.py
  /opt/data/projects/comi-hd/harness/baseline.json` im Haupt-Repo-Baum:
  `Faelle: 33 Baseline, 38 jetzt, 5 neu` (`19, 30, 65, 66, 67`),
  `keine Regression`, **REGRESS_RC=0**.
- Build: kein Code-Merge, daher kein `make -j1` noetig.

## Score-Zeile

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(Stand 2026-12-19T12:30:41Z):

```
COMI: 8 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```

`gh issue list --state open` zeigt 8 offene Issues (#29, #34, #35, #36, #40,
#60, #63, #68), unveraendert. Keine Issue-Aktion.

## Ergebnis

- `nur` (#60 DISPLAYMESSUNG) geprueft und bereits als Vorfahre von
  `origin/main` belegt (Merge `94c6eade`), Inhalt auf main vorhanden; 0 neue
  Merges in diesem Lauf.
- 0 sichtbare Branchs gemergt, 5 Gate-Branchs unveraendert gelistet, alle
  uebrigen offenen Branchs begruendet uebersprungen.
- Regress rc 0, Build nicht noetig (kein Code-Merge), 8 offene Issues, 982
  HD-Objekte, 0 fehlende State-Dateien; 1 Bericht
  (`reports/sicht/merge-1219s-report.md`).
