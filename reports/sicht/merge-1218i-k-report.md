# Merge-Pruefung 1218i-k (Issue #40, drei Berichts-Branches)

- Stand: 2026-12-18
- Rolle: build; Arbeitsbaum: `/opt/data/worktrees/comi-build`
- Lane-Branch: `build/sichtbranches-1218l`
- Basis: `main`/`origin/main` beim Start `8bda5bd8b1553a6f143f246dbb683c39ebea6130`
- Commits als `harrytyp`; kein Tag, kein Release, kein Code, keine Assets,
  kein neuer `getenv`-Schalter, nichts geloescht.

## Gemergte Branches und Merge-Commits

Reihenfolge i, j, k, jeweils `--no-ff`, ohne Konflikte:

| Branch | Tip | Merge-Commit |
|---|---|---|
| `build/sichtbranches-1218i` | `18d2b89353205293f26d254b65e93e9d5f413547` | `50c3ada933016ca8967d8a5f22c2823a843aae5f` |
| `build/sichtbranches-1218j` | `cd563620b1171e6febff7a076d3986848b41e107` | `8a55a08499742d63eeaca84a6fba2242419a62f0` |
| `build/sichtbranches-1218k` | `b1325d3ddfd0f3e0662720862e5075fe1ae2f446` | `50244822d0d192d540501bfb6784a862d2c9d29b` |

Die Berichte der drei Branches lagen nur unter `reports/sicht/`; alle Merges
liefen ohne Konflikt durch.

## Diff nach den Merges

`git diff --stat 8bda5bd8..HEAD` (vor diesem Bericht):

```
 reports/sicht/59-fix/8bit.png                  | Bin 0 -> 1566296 bytes
 reports/sicht/59-fix/ausrichtung.txt           |   2 +
 reports/sicht/59-fix/diff.png                  | Bin 0 -> 806582 bytes
 reports/sicht/59-fix/hd.png                    | Bin 0 -> 1372620 bytes
 reports/sicht/59-fix/messung.txt               |   3 +
 reports/sicht/59-fix/meta.json                 |  24 +++++++
 reports/sicht/59-fix/vision_gate/ergebnis.json |  55 +++++++++++++++
 reports/sicht/59-fix/vision_gate/montage.png   | Bin 0 -> 440230 bytes
 reports/sicht/merge-1218i-report.md            |  89 +++++++++++++++++++++++++
 reports/sicht/merge-1218j-report.md            |  77 +++++++++++++++++++++
 reports/sicht/merge-1218k-report.md            |  84 +++++++++++++++++++++++
 11 files changed, 334 insertions(+)
```

Nur Dateien unter `reports/sicht/`, keine Quelltext- oder Asset-Aenderung.
`reports/sicht/merge-1218h`/1218h blieb aussen vor (#32).

## Pruefzeilen

| Pruefung | Ergebnis | rc |
|---|---|---:|
| `git diff --stat 8bda5bd8..HEAD` | nur `reports/sicht/` (11 Dateien) | 0 |
| `git diff --check` | keine Ausgabe | 0 |
| `git show HEAD:scummvm/fork/engines/scumm/gfx.cpp \| grep -c getenv` | `21` (wie `8bda5bd8`: `21`) | 0 |
| `venv/bin/python3 /opt/data/scripts/score_projects.py` | `COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien` | 0 |

## Push und Ancestor-Pruefung

- Push `HEAD:main`: `8bda5bd8..50244822  HEAD -> main` (Merge-Commits i/j/k).
- `git fetch origin`; `git rev-parse origin/main` vor diesem Bericht =
  `50244822d0d192d540501bfb6784a862d2c9d29b`.
- `git merge-base --is-ancestor build/sichtbranches-1218i origin/main` -> **rc 0**
- `git merge-base --is-ancestor build/sichtbranches-1218j origin/main` -> **rc 0**
- `git merge-base --is-ancestor build/sichtbranches-1218k origin/main` -> **rc 0**
- Dieser Bericht wird anschliessend auf `main` nachgeschoben.

## Unangetastet

- Fremde Arbeitsbaum-Aenderungen (`scripts/setup_build_env.sh` als `M`,
  `opencode.json`, `run/`) blieben unberuehrt und uncommittet.
- Kein eigener Worktree, kein Wechsel auf `main` im Haupt-Repo.

## Score-Zeile

`COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
