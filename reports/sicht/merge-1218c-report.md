# Merge-Pruefung Sicht-Branches 1218c

- Stand: 2026-12-18
- Lane-Branch: `build/sichtbranches-1218c`
- Basis: `origin/main` beim Start `47a8e5d5a63d437fdafbe26a11030d862475016e` (Kopf nachgezogen; der vorherige Worktree-Kopf `80c70cb3` war bereits Vorgaenger von `origin/main`)
- Arbeitsbaum: `/opt/data/worktrees/comi-build`
- Rolle: build (Pruefung, Merges, Push, Bericht; keine Quelltextfixes, keine neuen Tests, kein Loeschen)

## Arbeitsbaum beim Start

`git status --short` nach dem Nachziehen des Kopfes:

```
 M scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat
?? opencode.json
?? run/
```

Diese fremden Aenderungen wurden unangetastet gelassen und nicht committet. Alte Branches (`sicht29-gate`,
`sicht35-gate`, `sicht47-gate`, `sicht59-gate`, `sicht60-gate`, `sicht15-gate`, `sicht36*`) wurden nicht angefasst.

## Branch-Liste

`git branch -r` liefert wegen der Fetch-Refspec (`+refs/heads/main:refs/remotes/origin/main`) nur
`origin/main`, `origin/master` und `origin/HEAD`; gefiltert auf `sicht63*`, `sicht59*`, `alpha34*`,
`aufraeumen68`, `build/sichtbranches*` ist die Remote-Liste leer. Die passenden lokalen Branch-Refs
(Sharing-Repo, daher die Branches der Lanes) sind:

| Branch | Commit | Datum (Committer) | Subject |
| --- | --- | --- | --- |
| `sicht63-gate` | `8c54a8d91df6dc762efac260efd857920e87c160` | 2026-12-18 18:12:14 +0000 | Sicht #63: frisches Paar nach Pin-Aufnahme mit Mort, Vision-Gate bestanden |
| `sicht59-gate-clean` | `e623b1ddaa754c2eeb5a4f2b311de3b9e1f42d55` | 2026-12-18 18:08:14 +0000 | Sicht #59: frischer Raum-30-Zungenzug F73 mit Gate und Sicht-HTML |
| `sicht59-gate` | `4e0d35d4b61378ecc49ce468b505e933e17c679a` | 2026-12-18 16:06:16 +0000 | sicht(#59): frisches Zug-Paar Raum 30 mit Vision-Gate (bestanden, nein) |
| `sicht59-ebenen` | `baa387fc9a5537d76c54201d00588c5ddb78d0e8` | 2026-12-18 18:37:28 +0000 | Sicht #59: Raum 30 Zungenzug mit HD_EBENEN_FIX=1, Gate bestanden, Sicht-HTML |
| `alpha34-sprinkel` | `b03f8c15ea87adb77c7ad508a429385753168c0b` | 2026-12-18 18:08:58 +0000 | fix(#34): Alpha-Sprenkel in Objekttexturen schliessen, Erzeugung heilen |
| `aufraeumen68` | `0578b579f5b19cd2b7ae7af84ea4c14d4d970168` | 2026-12-18 18:05:49 +0000 | Issue #68: Dateizesahlen im Manifest auf 32663/32664 korrigiert |
| `build/sichtbranches-1218` | `3234f73e55467ef868841507f6be5e2570700097` | 2026-12-18 17:00:37 +0000 | Bericht: Push-Hash 915a2e56 fuer origin/main nachgetragen |
| `build/sichtbranches-1218b` | `30e53015bb0a61f5f9c0d10c7d3e8a18820e0005` | 2026-12-18 18:01:04 +0000 | Bericht: Push-Hash 93ca2c17 fuer origin/main nachgetragen |
| `build/sichtbranches-1218c` | `9566813e0ccd308dd0e50223657ce2cdacdc7f37` | 2026-12-18 18:39:54 +0000 | Merge branch 'alpha34-sprinkel' into build/sichtbranches-1218c (vor diesem Bericht) |

Nicht Auftragsgegenstand und nicht gemergt: die alten Branches `sicht59-gate`, `sicht59-ebenen`,
`build/sichtbranches-1218`, `build/sichtbranches-1218b`.

## Pruefung je Branch

### sicht63-gate (Issue #63, Raum 72, Ausloeser 30)

- Pflichtdateien vollstaendig unter `reports/sicht/63/`: `8bit.png`, `hd.png`, `diff.png`,
  `ausrichtung.txt`, `messung.txt`, `meta.json`, `vision_gate/ergebnis.json`,
  `vision_gate/montage.png`, `index.html` (alle vorhanden).
- `vision_gate/ergebnis.json`: Status `bestanden`, `status_text`: `beide Modelle einig: nein`,
  Issue 63, Raum 72, Fenster `320,400,640,480`; Gate Exit 0.
- Commit `8c54a8d9` aendert 13 Dateien, ausschliesslich unter `reports/sicht/63/`; der Branch ist
  bereits Vorgaenger von `origin/main`, daher ist `git diff origin/main...sicht63-gate` leer und der
  eigene Commit wurde per `git diff-tree`/`git show --stat 8c54a8d9` geprueft.
- Keine Datei ueber 2000 Zeilen: laengste Textdatei `vision_gate/ergebnis.json` mit 66 Zeilen,
  `meta.json` 40, `index.html` 37, `lauf.txt` 31; keine Rohdumps im Commit.

### sicht59-gate-clean (Issue #59, Raum 30, Frame F73)

- Pflichtdateien vollstaendig unter `reports/sicht/59/`: `8bit.png`, `hd.png`, `diff.png`,
  `ausrichtung.txt`, `messung.txt`, `meta.json`, `vision_gate/ergebnis.json`,
  `vision_gate/montage.png`, `index.html` (alle vorhanden).
- `vision_gate/ergebnis.json`: Status `bestanden`, `status_text`: `beide Modelle einig: ja`,
  Issue 59, Raum 30, Fenster `464,176,240,448`; Gate Exit 0.
- `git diff --stat origin/main...sicht59-gate-clean`: 9 Dateien, 87 Einfuegungen, 52 Loeschungen,
  alle ausschliesslich unter `reports/sicht/59/` (7 geaendert, `vision_gate/ergebnis.json` und
  `vision_gate/montage.png` neu); keine Rohlogs/Rohdumps.
- Keine Datei ueber 2000 Zeilen: laengste Textdatei `vision_gate/ergebnis.json` mit 66 Zeilen,
  `index.html` 37, `meta.json` 23; die PNGs sind Binaerbilder.

### alpha34-sprinkel (Issue #34)

- `git diff --stat origin/main...alpha34-sprinkel`: 247 Dateien geaendert, 1408 Einfuegungen,
  3 Loeschungen (239 PNG-Objekte unter `reports/konform/issue34/nachher_objects/`, Mess-CSV,
  Befund, Verifikation, 4 Skripte, 2 Tests).
- Diff-Pfade: nur `scripts/alpha_speckles.py`, `scripts/fill_alpha_speckles.py`,
  `scripts/fix_mask_alpha.py`, `scripts/upscale_esrgan.py`, `tests/test_fill_alpha_speckles.py`,
  `tests/test_fix_mask_alpha.py`, `reports/konform/BEFUND_ALPHA_SPRINKEL.md`,
  `reports/konform/issue34/...`; keine fremden Pfade.
- Tests auf dem Branch-Inhalt (Skripte/Tests aus `alpha34-sprinkel` in temporaerem Pruefverzeichnis):
  `/opt/data/local/comi-hd-repo/venv/bin/python3 -m unittest tests.test_fill_alpha_speckles tests.test_fix_mask_alpha`
  ergibt `Ran 32 tests` / `OK` (16/16 in `test_fill_alpha_speckles.py`, 16/16 in
  `test_fix_mask_alpha.py`). Weitere Tests nennt der Lane-Bericht nicht.

### aufraeumen68 (Issue #68)

- `git diff --diff-filter=D --name-only origin/main...aufraeumen68` ist leer; zusaetzlich ist auch
  `git diff-tree -M --diff-filter=D --no-commit-id --name-only -r b6d876c1` leer (35 `R100`-Renames).
- `archive/aufraeumen68/manifest.md` vorhanden.
- Aenderungen ausschliesslich unter `archive/aufraeumen68/`: 35 verschobene Zwischenstaende
  (`R100`) plus Manifest (`A`), 36 Dateien, 164 Einfuegungen; mit `-M` keine Datei ausserhalb von
  `archive/aufraeumen68/` geaendert; `0578b579` korrigiert nur die Dateizahlen im Manifest
  (32663/32664).

## Merges und Erfolgskriterien

| Branch | Commit | Issue | Raum | Dateizahl | Gate-/Teststatus | gemergt | Merge-Commit |
| --- | --- | --- | --- | ---: | --- | --- | --- |
| `sicht63-gate` | `8c54a8d9` | #63 | 72 (Ausloeser 30) | 13 | Gate Exit 0, `bestanden` (beide Modelle einig `nein`) | ja, bereits in `origin/main` enthalten | `80c70cb3` (Vorgaenger von `origin/main`; `git merge --no-ff` meldet `Already up to date.`) |
| `sicht59-gate-clean` | `e623b1dd` | #59 | 30 (F73) | 9 | Gate Exit 0, `bestanden` (beide Modelle einig `ja`) | ja | `1c1706df` (`--no-ff`) |
| `alpha34-sprinkel` | `b03f8c15` | #34 | — | 247 | Tests 16/16 + 16/16 = 32/32 `OK`; keine fremden Pfade | ja | `9566813e` (`--no-ff`) |
| `aufraeumen68` | `0578b579` | #68 | — | 36 | 0 Loeschungen, Manifest vorhanden, 35 `R100` | ja, bereits in `origin/main` enthalten | `667601f9` (Vorgaenger von `origin/main`; `git merge --no-ff` meldet `Already up to date.`) |

- Kein Branch mit Gate-Status `unklar` (Exit 2) war unter den vier; alle vier sind gemergt.
- `git merge-base --is-ancestor <branch> HEAD` liefert fuer `sicht63-gate`, `sicht59-gate-clean`,
  `alpha34-sprinkel` und `aufraeumen68` jeweils `rc=0`.
- Nach dem Merge `git diff --stat HEAD~1 HEAD` fuer #59: 9 Dateien / 87+/52- (erwartet);
  fuer #34: 247 Dateien / 1408+/3- (erwartet).
- `git diff origin/main..HEAD --name-only` zeigt ausschliesslich die Dateien der Merges
  `sicht59-gate-clean` und `alpha34-sprinkel` sowie diesen Bericht; keine fremden Pfade
  (die unstaged Aenderung `scummvm/.../FixFiles.bat` ist nicht committet).

## Push

`git push origin HEAD:main` (in `origin` als `main`) erfolgreich: `47a8e5d5..8b067083  HEAD -> main`,
`rc=0`. Neuer `origin/main`-Hash nach dem Berichts-Commit:
`8b067083181fc76af8a5e1f7dbc158ec1b780217`. Nach dem Nachtragen dieses Hashes folgt ein
weiterer reiner Berichts-Commit auf demselben Branch.

COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
