# Build-Lane M4 Etappe 4: Branch `m4-daten` (`63dcf350d`) geprueft und gemergt

Stand 21.12.2026, Lane `/opt/data/worktrees/comi-build`, Rolle build.
Keine Code-, Daten- oder Asset-Aenderung; kein neuer `getenv`-Schalter.

## Pruefzeilen (alle rc 0)

| Pruefung | Messwert | rc |
|---|---|---:|
| `git diff --check` | leer | 0 |
| `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` | **21** (wie im Bericht `BEFUND_M4_NACHPRUEFUNG.md`) | 0 |
| `grep -nE 'HD_66_FIX\|HD_OBJ_QUEUE\|HD_OBJ_TREFFER_MIN\|HD_SUPPRESS_OBJ\|HD_OFF_UNTIL\|HD_HEAL_SKIP_INV\|HD_LEGACY_CAMX\|HD_PF_\|HD_CURSOR_\|HD_MOUSE_AT\|HD_SD_CURSOR_ONLY\|HD_SUPPRESS_CURSOR' scummvm/fork/engines/scumm/gfx.cpp` | **0 Treffer** (grep rc 1, wie im Bericht belegt) | 0 |
| `git status --porcelain hd/` vor/nach | leer/leer, unveraendert | 0 |

## Build und Regress

- `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh scummvm/fork/build-x11`
  (ccache aus `/tmp/ccache40-bin`, `CCACHE_DIR=/opt/data/cache/ccache`,
  `flock build.lock make -j1`): **rc=0** (`LINK scummvm`,
  nur vorbestehende Warnungen). Lane-Binary
  `scummvm/fork/build-x11/scummvm` sha256
  `4cfd3d75fffd60d1360db585cae8066893cbe00b808b2d185013d9b3c268aa4b`.
- `harness/regress.py` aus `/opt/data/local/comi-hd-repo`
  (`/opt/data/projects/comi-hd/harness/regress.py`,
  Baseline `/opt/data/projects/comi-hd/harness/baseline.json`):
  **rc=0**, Ausgabe `Faelle: 33 Baseline, 38 jetzt, 5 neu`,
  `neu: 19, 30, 65, 66, 67`, `keine Regression`.
- `score_projects.py`:
  `COMI: 1 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
  (Warnung: neuester Messlauf r201-probe hat 0 Bilder, Score aus aelterem Lauf).

## Fremde uncommittete Aenderungen (stehen gelassen, nicht versioniert)

- `scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat` (`M` im Sperrbereich)
- `run/` (`??`, untracked)

## Merge

Branch `m4-daten` (Kopf `63dcf350d`) auf `main` (`08178822`) per
`--no-ff` gemergt, kein Push, kein Tag, kein Release.

## Merge nachgezogen (21.12.2026 10:49 UTC, Lane `/opt/data/worktrees/comi-build`)

Der fruehere Merge `4233e93c` war auf main nicht mehr enthalten
(`git merge-base --is-ancestor fed81744 main` war falsch). Erneuter Merge:

- Merge-Commit auf `main`: `0c897827` (`--no-ff m4-daten`, Eltern `08178822` und `fed81744`)
- `git merge-base --is-ancestor fed81744 main` -> rc 0
- `git merge-base --is-ancestor 63dcf350 main` -> rc 0
- `git ls-tree main -- reports/konform/BEFUND_M4_BUILD.md` -> Blob `575e0394`
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` -> 21
- `git status --porcelain hd/` -> leer
- kein Push, kein Tag, kein Release
