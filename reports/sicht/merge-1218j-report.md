# Merge-Pruefung 1218j (Issue #40, Branch `issue40-release-link`)

- Stand: 2026-12-18
- Lane-Branch mit Report: `build/sichtbranches-1218j` (Report-Commit; nicht gemergt, nicht gepusht)
- Gepruefter Coder-Branch: `issue40-release-link` (`001a3cb94356322fe42148b67b1a629921826317`)
- Merge auf `main`: `a3020504220806165b62808e07838aa2199d2202` (auf `origin/main` gepusht)
- Arbeitsbaum: `/opt/data/worktrees/comi-build`; Rolle: build (Pruefung, Merge, Push, Bericht)

## Ausgangslage und Abweichung vom Auftragstext

- `git fetch origin`: `origin/main` stand beim Start auf `e34073cb`
  (`Merge branch 'alligator59-anker': Issue #59 ...`, bereits auf `origin/main`),
  nicht auf `f7dd46d7`.
- `issue40-release-link` (`001a3cb9`, ein Doku-Commit) hat den Merge-Base
  `4b6592db` mit `origin/main`; der Branch zweigt also vor dem Merge von
  `issue40-readme` (`f7dd46d7`, Eltern `4b6592db` und `4441c046`) und vor dem
  Merge von `alligator59-anker` (`e34073cb`) ab. Die im Auftrag genannte Basis
  `f7dd46d7` trifft nicht zu.
- Der Branch enthaelt genau einen Commit `001a3cb9`; dessen Delta gegen seinen
  Merge-Base `4b6592db` ist genau die zwei erwarteten Dateien (174 Zeilen,
  kein Code):
  - `docs/RELEASE-LINK.md` (neu, 116 Zeilen)
  - `reports/konform/issue40/release_link.md` (neu, 58 Zeilen)
- Literal `git diff --stat origin/main..issue40-release-link` zeigte beim Start
  (gegen `e34073cb`) 26 Dateien, weil der alte Branch die zwischenzeitlich auf
  `main` gemergten Aenderungen aus `issue40-readme` und `alligator59-anker`
  nicht enthaelt (Ruecknahme-Effekt der Differenz, kein Delta des Branches).
  `git diff --check origin/main..issue40-release-link` war rc 2 wegen
  `README.md:605 new blank line at EOF` aus `main`; das Delta des Branches
  selbst (`4b6592db..issue40-release-link`) hat `git diff --check` rc 0.
- Inhaltliche Stichprobe: `.github/workflows/release.yml` triggert auf
  Tag-Push `v*`, baut im Job `launcher-build` `launcher-windows-x64.exe`,
  laedt es als Artefakt `launcher-windows-x64` und legt im Job `release` bei
  Tag-Push das GitHub-Release an; `launcher/Cargo.toml` hat Version `0.1.0`.
  Kein Tag, kein Release, kein Asset angelegt (nicht Teil dieses Auftrags).

## Merge und Pruefungen danach

- Merge per `--no-ff` auf `origin/main` (`e34073cb`) im Lane-Worktree (detached,
  Haupt-Repo auf `main` unberuehrt), Commit als `harrytyp`:
  - Merge-Commit `a3020504220806165b62808e07838aa2199d2202`
  - Eltern: `e34073cb33bc6cee30efbce602b8fd32db0fee99` und
    `001a3cb94356322fe42148b67b1a629921826317`
  - `git diff --stat origin/main..HEAD` vor dem Push: genau
    `docs/RELEASE-LINK.md` (+116) und `reports/konform/issue40/release_link.md`
    (+58), 2 Dateien, 174 Einfuegungen, keine Loeschungen.
  - `git diff --name-status origin/main..HEAD`: `A docs/RELEASE-LINK.md`,
    `A reports/konform/issue40/release_link.md`.
  - `git diff --check origin/main..HEAD`: rc 0, keine Ausgabe.
  - `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp`: `21` (unveraendert).
- Push `HEAD:main`: `e34073cb..a3020504  HEAD -> main`.
- `git ls-remote origin refs/heads/main` =
  `a3020504220806165b62808e07838aa2199d2202`.
- `git fetch origin`; `git rev-parse origin/main` = `a3020504...`.
- `git merge-base --is-ancestor 001a3cb9 origin/main`: **rc 0**.
- `git merge-base --is-ancestor a3020504 origin/main`: **rc 0**.
- Kein Build und kein Emulator noetig (nur Doku); keine Quelltext-, Test- oder
  Asset-Aenderung.

## Nicht gemergt / unangetastet

- Nicht gemergt: `sicht47-gate`, `issue32-zuordnung`, `alligator59-anker`
  (war bereits vor diesem Auftrag auf `origin/main` in `e34073cb`),
  `sicht59-gate*`, `build/sichtbranches-1218j` (dieser Report-Branch),
  alte `fix/lane-*`- und `doku-*`-Branches.
- Fremde Arbeitsbaum-Aenderungen im Lane-Worktree
  (`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`, `opencode.json`,
  `run/`) und im Haupt-Repo blieben unangetastet und uncommittet.
- Kein Tag, kein Release, keine Assets, kein `hd/`, kein `harness/`, keine
  fremden `reports/sicht/`-Ordner angefasst; nichts geloescht.
- Hinweis: Der bestehende Report `reports/sicht/merge-1218j-report.md` aus dem
  vorherigen Issue-#59-Lauf auf diesem Lane-Branch bleibt in der Branch-Historie
  (`95831ce9`); dieser Commit ersetzt die Datei am Tip mit dem #40-Bericht.

## Score-Zeile

`COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
