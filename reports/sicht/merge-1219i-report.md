# Merge-Bericht 1219i: offene Lane-Branchs auf origin geprueft, Build rc 0

Stand: 2026-12-19, Lane `build/sammel-1219g`, Arbeitsbaum `/opt/data/worktrees/comi-build`.
`git fetch --prune origin` ausgefuehrt. `origin/main` vorher = `526d644a`
(`Merge branch 'sicht60-raster': Sicht #60 Teil 5 Raster/Streifen 30->29 als Frame-Serie,
Vision-Gate bestanden (Issue #60)`).

Hinweis zur Benennung: `reports/sicht/merge-1219f-report.md` existiert bereits auf
`origin/main` (`812fd86b`, fremder Bericht zu #60 Trailing Whitespace). Dieser fremde
Bericht wurde nicht geaendert; der Laufbericht liegt deshalb als naechster freier Name
unter `reports/sicht/merge-1219i-report.md`.

`git status --short` beim Start: ` M scripts/setup_build_env.sh`, `?? opencode.json`,
`?? run/` (fremd, unberuehrt gelassen; nicht committet). Kein Tag, kein Release, keine
Assets, kein neuer `getenv`-Schalter, nichts geloescht, nichts verschoben, keine Issues
geschlossen, keine Issue-Kommentare, lokales `main` nicht angefasst.

## Branch-Pruefung auf origin

`git for-each-ref --format='%(refname:short) %(committerdate:iso8601) %(objectname:short)' refs/remotes/origin`
und `git rev-list --count origin/main..<branch>`:

| Branch | Stand | Commits ueber `origin/main` | Aktion |
|---|---|---|---|
| `origin/main` | `526d644a` 2026-12-19 07:08:20 +0000 | 0 | Basis |
| `origin/master` | `a969258c` 2026-09-10 21:02:08 +0000 | 0 (zurueck) | keine Aktion |
| `origin/release-pipeline-asset` | `a02bcfd6` 2026-12-17 22:04:41 +0000 | 0 (zurueck) | keine Aktion |

`git ls-remote --heads origin` bestaetigt nur `refs/heads/main` und
`refs/heads/release-pipeline-asset`. Kein Branch auf origin hat Commits ueber
`origin/main`, daher gab es keinen Merge und keinen Merge-Commit; `origin/main` bleibt
inhaltlich unveraendert bis auf diesen Bericht.

Lokale Lane-Branchs zur Gegenprobe:

- `sicht35-rueck`: 1 Commit ueber `origin/main` (`5787d9ce`, 2026-12-19 07:15:24 +0000,
  "Sicht #35 Teil 2: Befehlsfolge fuer Rueckkehr Schiff (Raum 35) nach Raum 9"). Inhalt:
  nur `sicht35-rueck-cmd.txt` mit vier Zeilen (`room 9`, `room 35`, `room 9`,
  `gmove 140 208`), keine Datei unter `reports/sicht/`, kein `meta.json`, kein Gate.
  Nicht auf origin; als laufende/Beleg-lose Lane uebersprungen, nichts angefasst.
- `issue29-schattenquelle`: zeigt auf `526d644a` = `origin/main`, 0 Commits ueber
  `origin/main` (`git merge-base --is-ancestor issue29-schattenquelle origin/main` rc 0).
  Nichts zu mergen.

## Build

Geprueft in `docs/BUILD.md` (Linux: `bash build/build-all.sh linux`); im Repo-Wurzelbaum
gibt es kein `Makefile`, das Lane-Worktree ist sparse ohne `scummvm/`. Gebaut wurde deshalb
mit dem vorhandenen Build-Wrapper im konfigurierten Linux-Buildbaum des Haupt-Repos:

`bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/local/comi-hd-repo/scummvm/fork/build-x11`

Ergebnis: `BUILD_RC=0` (Wrapper: `flock` auf globalem Build-Slot, `make -j1` mit
`CC="ccache gcc" CXX="ccache g++"`, keine Codeaenderung).

## Dateien und Groessen

Dieser Commit fuegt nur `reports/sicht/merge-1219i-report.md` hinzu (< 4 KB). Keine PNGs,
keine HTML/Textdatei > 20 MB, kein `seq/`, kein `run/`, kein Rohdump, keine Code-, `hd/`-
oder `decisions/`-Datei. `git diff --check` rc 0.

## Score-Zeile

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(2026-12-19T09:40:20Z):
`COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`

## Ergebnis

- Keine Lane-Branch mit > 0 Commits auf origin; daher 0 Merges, 0 Merge-Commits.
- `sicht35-rueck` (lokal, 1 Commit, nur Kommandotext) uebersprungen; `issue29-schattenquelle`
  liegt bereits auf `origin/main`.
- Build rc 0; 1 Bericht (`reports/sicht/merge-1219i-report.md`); 0 Issues geschlossen;
  7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien.
