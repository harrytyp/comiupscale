# Merge-Pruefung Sicht-Branches 1218d

- Stand: 2026-12-18
- Lane-Branch: `build/sichtbranches-1218d`
- Basis: `origin/main` beim Start `25390558428afca16e780c994cf37aaa77dcf55a`
  (der im Auftrag genannte Stand `8b067083` war bereits Vorgaenger; `origin/main` enthielt
  zum Start schon den Merge `25390558` von `sicht59-ebenen` sowie den Nachtrag `f47a60ed`)
- Arbeitsbaum: `/opt/data/worktrees/comi-build`
- Rolle: build (Pruefung, Merges, Push, Bericht; keine Quelltextfixes, keine neuen Tests,
  kein Loeschen)

## Arbeitsbaum beim Start

`git status --short`:

```
 M scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat
?? opencode.json
?? run/
```

Diese fremden Aenderungen wurden unangetastet gelassen und nicht committet. Aktive
Coder-Branches (`fix63-mort`, `wizard-teil2-40`) wurden nicht angefasst.

## Pruefung je Branch

### sicht59-ebenen (Issue #59, Raum 30)

- Commit `baa387fc` (`Sicht #59: Raum 30 Zungenzug mit HD_EBENEN_FIX=1, Gate bestanden, Sicht-HTML`).
- `git diff --stat 8b067083...sicht59-ebenen`: 10 Dateien, 136 Einfuegungen, alle unter
  `reports/sicht/59-ebenen/`: `8bit.png`, `hd.png`, `diff.png`, `ausrichtung.txt`, `messung.txt`,
  `meta.json`, `index.html`, `zug.cmds`, `vision_gate/ergebnis.json`, `vision_gate/montage.png`.
- `git diff --diff-filter=D --name-only origin/main...sicht59-ebenen`: leer (0 Loeschungen).
- `reports/sicht/59-ebenen/vision_gate/ergebnis.json`: Status `bestanden`, beide Modelle einig
  `ja`, Issue 59, Raum 30, Fenster `464,176,240,448`; Gate Exit 0.
- `reports/sicht/59-ebenen/meta.json`: Issue 59, Raum 30, `stand` 2026-12-18, Befund
  `56,20` wie im Clean-Lauf, Ebenen-Reihenfolge nicht die Ursache; Sicht-HTML `index.html`
  vorhanden.
- Keine Datei ueber 2000 Zeilen: `meta.json` 25, `ergebnis.json` 67, `index.html` 38,
  `messung.txt` 3, `ausrichtung.txt` 2, `zug.cmds` 1; PNGs sind Binaerbilder.
- Keine fremden Pfade im Diff.
- Der Branch ist ueber `25390558` bereits in `origin/main` gemergt (beim Start vorhanden).
  `git merge --no-ff` waere `Already up to date.`; `git merge-base --is-ancestor` liefert `rc=0`.

### issue36-text-objekt (Issue #36)

- Commits `b888da35` und `11442ea2` (zwei Commits, nur Bericht und Repro-Werkzeug).
- `git diff --stat origin/main...issue36-text-objekt`: 3 Dateien, 429 Einfuegungen:
  `reports/konform/BEFUND_36.md`, `reports/konform/issue36/repro/measure_issue36_text_cover.py`,
  `reports/konform/issue36/repro/repro_issue36.sh`.
- `git diff --diff-filter=D --name-only origin/main...issue36-text-objekt`: leer (0 Loeschungen).
- Bericht vorhanden: `reports/konform/BEFUND_36.md` (172 Zeilen), Repro-Skripte 139 und 118
  Zeilen; keine Datei ueber 2000 Zeilen, keine Rohdumps, keine fremden Pfade.
- Keine Aenderung unter `scummvm/`, `hd/`, `harness/`, `config/`, `scripts/`, `tests/`, `docs/`.

## Merges und Erfolgskriterien

| Branch | Commit | Issue | Dateizahl | Gate-/Berichtsstand | gemergt | Merge-Commit |
| --- | --- | --- | ---: | --- | --- | --- |
| `sicht59-ebenen` | `baa387fc` | #59 | 10 | Gate Exit 0, `bestanden` (beide Modelle einig `ja`), `meta.json` + `index.html` vorhanden | ja, bereits in `origin/main` enthalten | `25390558` (`--no-ff`, Vorgaenger von `origin/main` beim Start) |
| `issue36-text-objekt` | `b888da35` | #36 | 3 | Bericht `reports/konform/BEFUND_36.md` vorhanden, Repro-Skripte vorhanden | ja | `434d7db6` (`--no-ff`) |

- `git merge-base --is-ancestor sicht59-ebenen HEAD` liefert `rc=0`;
  `git merge-base --is-ancestor issue36-text-objekt HEAD` liefert `rc=0`.
- Beide Branches haben 0 Loeschungen (`--diff-filter=D` leer).
- `git diff --stat origin/main...HEAD` nach dem Merge von #36: 3 Dateien / 429+, keine fremden
  Pfade; die unstaged Aenderung `scummvm/.../FixFiles.bat` ist nicht committet.

## Push

`git push origin HEAD:main` (in `origin` als `main`) erfolgreich:
`25390558..434d7db6  HEAD -> main`, `rc=0`. Neuer `origin/main`-Hash nach dem Merge-Commit:
`434d7db632588db30c27fd7aea0b6a7fadbd0a69`. Nach dem Committen dieses Berichts folgt ein
weiterer Push desselben Branch-Stands auf `main`.
