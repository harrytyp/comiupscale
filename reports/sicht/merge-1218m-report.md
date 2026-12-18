# Merge-Pruefung 1218m (Issue #32, Branch `issue32-zuordnung`)

- Stand: 2026-12-18
- Rolle: build; Arbeitsbaum: `/opt/data/worktrees/comi-build`
- Lane-Branch: `build/sichtbranches-1218m`
- Basis: `main`/`origin/main` beim Start `7987f7a8b8a55fab2a091e7ecc3ca2d4b4e093bd`
- Commits als `harrytyp`; kein Tag, kein Release, kein Code, keine Assets,
  kein neuer `getenv`-Schalter, nichts geloescht.

## Gemergter Branch und Merge-Commit

`issue32-zuordnung` per `--no-ff` gemergt, ohne Konflikte:

| Branch | Tip | Merge-Commit |
|---|---|---|
| `issue32-zuordnung` | `8f549596` | `0ba94e04692f54e8dc79c47962e972e59c9a7eea` |

Der Branch enthielt nur `reports/konform/issue32/BEFUND.md` und zwei PNGs;
die drei bereits auf `main` liegenden Dateien unter `reports/konform/issue32/`
wurden nicht ueberschrieben.

## Diff nach dem Merge

`git diff --stat 7987f7a8..0ba94e04`:

```
 reports/konform/issue32/BEFUND.md          | 182 +++++++++++++++++++++++++++++
 reports/konform/issue32/bild1_90ba34e8.png | Bin 0 -> 3783636 bytes
 reports/konform/issue32/bild2_c1e1d9b3.png | Bin 0 -> 3978389 bytes
 3 files changed, 182 insertions(+)
```

Nur Dateien unter `reports/konform/issue32/`, keine Quelltext- oder Asset-Aenderung.

## Pruefzeilen

| Pruefung | Ergebnis | rc |
|---|---|---:|
| `git diff --stat 7987f7a8..HEAD` (vor diesem Bericht) | nur drei Dateien unter `reports/konform/issue32/` | 0 |
| `git diff --check` | keine Ausgabe | 0 |
| `git merge-base --is-ancestor 8f549596 HEAD` | ja | 0 |
| `venv/bin/python3 /opt/data/scripts/score_projects.py` | `COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien` | 0 |

## Push und Ancestor-Pruefung

- Push `HEAD:main` (nur `main`, kein Tag).
- Nach dem Push: `git fetch origin`; `git merge-base --is-ancestor 8f549596 origin/main` -> **rc 0**.
- `git diff --stat 7987f7a8..origin/main` nennt nur `reports/konform/issue32/BEFUND.md`
  und die zwei PNGs sowie diesen Bericht.

## Unangetastet

- Fremde Arbeitsbaum-Aenderungen (`scripts/setup_build_env.sh` als `M`,
  `opencode.json`, `run/`) blieben unberuehrt und uncommittet.
- `autopilot/decisions/pending/comi-sicht-32.md` blieb unberuehrt.
- Kein eigener Worktree, kein Wechsel auf `main` im Haupt-Repo.

## Score-Zeile

`COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
