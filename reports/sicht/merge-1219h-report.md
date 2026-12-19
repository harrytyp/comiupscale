# Pruefbericht Build/Emulation: Merges und Abschluss #36, #59, #47, #15, #32 (1219h)

Stand 2026-12-19, Arbeitsbaum `/opt/data/worktrees/comi-build`, Rolle build.
`origin/main` vor dem Merge: `88d249be`. Kein Tag, kein Release, keine Assets,
kein neuer `getenv`-Schalter, nichts geloescht, nichts verschoben, fremde
Arbeitsbaum-Aenderungen stehen gelassen.

## Ergebnis: gruen

Fix #59 auf main gemergt; Belege fuer #36, #47, #15 und #32 lagen bereits auf
`origin/main`. Alle fuenf Issues #36, #59, #47, #15, #32 sind geschlossen.

Merge-Commit #59: `f184398a` ("Merge branch 'build/alligator59-fix-1218':
Issue #59 HD-Kostuem 0171 AKOS-Codec unskaliert verankern, Sicht 59-fix
bestanden (Issue #59)"), Autor harrytyp, Eltern `88d249be` und `f206ae50`.

## Pruefzeilen

- `git fetch origin`; `git log -1 --oneline origin/main` vor Merge:
  `88d249be harness: room_by_room bricht bei einer Ausnahme je Raum nicht mehr ab`.
- #36: `issue36-brett-text` ist Vorfahr von `origin/main`
  (`git merge-base --is-ancestor 1022ca3b origin/main` rc 0); Fix-Commits
  `ae783782`, `016b01d2`, `d4f6f830` sind Vorfahren; nach Revert `782e396a`
  erneut gemergt in `1022ca3b`. Frischer Beleg
  `reports/sicht/36-hdfontoff/vision_gate/ergebnis.json` auf main:
  `status` `bestanden`, Raum 9, Fenster `[400,760,480,120]`.
- #36: `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` auf main = 21;
  kein neuer `getenv`-Name; `git diff --check` rc 0.
- #59: `alligator59-anker` (`f467a308`, Fix `5d631190`) ist Vorfahr von main,
  wurde aber durch `8bda5bd8` zurueckgenommen. Branch
  `build/alligator59-fix-1218` (`f206ae50`, Fix `b86b24d9`) enthaelt den Fix
  erneut; Merge-Basis `f7dd46d7`; Delta der Branch-Commits nur
  `scummvm/fork/engines/scumm/gfx.cpp` (+22) und
  `reports/konform/BEFUND_59_FIX.md` (+144), `reports/sicht/59-fix/*`
  bytegleich bereits auf main.
- #59: `git diff --check origin/main...build/alligator59-fix-1218` rc 0;
  `grep -c getenv` in gfx.cpp = 21; kein neuer `getenv`-Name;
  `reports/sicht/59-fix/vision_gate/ergebnis.json` Status `bestanden`;
  `reports/sicht/59-fix/ausrichtung.txt` beginnt mit `sicher`
  (Korrelation 0,979); Messung `reports/sicht/59-fix/meta.json`
  mittlere RGB-Differenz 22,84 im Fenster 464,176,240,448, >= 11,4.
- #59: Merge `git -c user.name=harrytyp ... merge --no-ff
  build/alligator59-fix-1218` konfliktfrei rc 0;
  `git diff --name-only HEAD^1 HEAD` nur `scummvm/fork/engines/scumm/gfx.cpp`
  und `reports/konform/BEFUND_59_FIX.md`; `git diff --check HEAD^1 HEAD`
  rc 0; `git merge-base --is-ancestor f206ae50 f184398a` rc 0;
  `git merge-base --is-ancestor b86b24d9 origin/main` rc 0.
- #47: `reports/sicht/47-blick-rechts/vision_gate/ergebnis.json` auf main
  `status` `bestanden`; `reports/sicht/47-blick-rechts/ausrichtung.txt`
  beginnt mit `sicher` (Korrelation 0,958); Merge `c59bf97f` und
  `59bbbff4` sind Vorfahren von `origin/main`.
- #15: `reports/sicht/15/vision_gate/ergebnis.json`,
  `reports/sicht/15-ebenen/vision_gate/ergebnis.json` und
  `reports/sicht/15-closed/vision_gate/ergebnis.json` auf main jeweils
  `status` `bestanden`; Commits `6a907f1e`, `c1a4f498`, `6bfdbbaf`,
  `8594b509` sind Vorfahren von `origin/main`.
- #32: `reports/konform/issue32/BEFUND.md`,
  `reports/konform/issue32/wizard_videos.md` und
  `reports/konform/issue32/ffmpeg_hinweis.md` auf main vorhanden;
  `grep -ni ffmpeg README.md` Treffer (Zeilen 16, 45),
  `grep -ni ffmpeg setup.sh` Treffer (Zeilen 174-176); Commits `8f549596`
  und `4662cd3f` sind Vorfahren von `origin/main`.
- Geschlossene Issues (je ein englischer Kommentar): #36, #59, #47, #15, #32.
- `git diff --check` vor dem Berichts-Commit: rc 0.
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` auf main: 21.
- Score: COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien.
