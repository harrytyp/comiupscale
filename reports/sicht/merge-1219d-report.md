# COMI Build: Coder-Branch alpha34-sprinkel (#34) geprueft, bereits sauber auf main gemergt

Stand 2026-12-19 (UTC). Rolle build, Issue #34 (bleibt OPEN, kein Kommentar, kein Close).

## Pruefzeilen

- Arbeitsbaum `/opt/data/worktrees/comi-build`, `origin/main` nach `git fetch origin`: `ae240e95`
  ("Bericht: sicht47-blick-rechts (#47 Teil 2) geprueft, bereits sauber auf main gemergt (1219c)").
- Coder-Branch `alpha34-sprinkel` = `b03f8c15ea87adb77c7ad508a429385753168c0b`
  ("fix(#34): Alpha-Sprenkel in Objekttexturen schliessen, Erzeugung heilen"), Basis `68d4b71a`.
- `git merge-base --is-ancestor alpha34-sprinkel origin/main`: rc 0. `git diff --stat origin/main...alpha34-sprinkel`
  ist leer (rc 0), weil der Branch bereits Vorfahr von `origin/main` ist (Merge-Base = Branch-Kopf).
- Merge-Historie: `9566813e0ccd308dd0e50223657ce2cdacdc7f37` ("Merge branch 'alpha34-sprinkel' into
  build/sichtbranches-1218c", Eltern `1c1706df` + `b03f8c15`), danach `8b067083181fc76af8a5e1f7dbc158ec1b780217`
  ("Bericht: Sicht-Branches #63, #59, #34, #68 geprueft und gemergt (1218c)") auf `origin/main`.
  `git merge-base --is-ancestor 9566813e origin/main`: rc 0; fuer `8b067083`: rc 0. Kein Re-Merge noetig.
- Eigener Coder-Commit `git diff --stat b03f8c15^ b03f8c15`: 247 Dateien, +1408/-3.
  Pfade ausschliesslich `scripts/alpha_speckles.py` (neu 161 Z.), `scripts/fill_alpha_speckles.py` (+69/-2),
  `scripts/fix_mask_alpha.py` (+13/-1), `scripts/upscale_esrgan.py` (+9),
  `reports/konform/BEFUND_ALPHA_SPRINKEL.md` (92 Z.),
  `reports/konform/issue34/messung_vorher_nachher.csv` (983 Z.),
  `reports/konform/issue34/verifikation.txt` (6 Z.),
  `reports/konform/issue34/verify_alpha_speckles.py` (75 Z.),
  `reports/konform/issue34/nachher_objects/` (239 PNG-Belege).
- `git diff --name-only b03f8c15^ b03f8c15 | grep '^hd/'`: leer; keine Datei unter `hd/`, `release/`, `scummvm/`.
  Binaereintraege ausschliesslich die 239 Nachher-Beleg-PNGs unter `reports/konform/issue34/nachher_objects/`
  (keine Assets). `git diff --check b03f8c15^ b03f8c15`: rc 0.
- `git show b03f8c15 -- scripts | grep -c '^+.*getenv'`: 0; `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp`: 21
  (unveraendert wie auf main).
- Skripte/Tests auf `origin/main` identisch zum Branch-Inhalt:
  `git diff --stat b03f8c15 origin/main -- scripts/alpha_speckles.py scripts/fill_alpha_speckles.py
  scripts/fix_mask_alpha.py scripts/upscale_esrgan.py tests/test_fill_alpha_speckles.py
  tests/test_fix_mask_alpha.py`: leer (rc 0).
- Tests mit `/opt/data/local/comi-hd-repo/venv/bin/python3 -m unittest tests.test_fill_alpha_speckles tests.test_fix_mask_alpha`:
  `Ran 32 tests` / `OK`; einzeln `tests.test_fill_alpha_speckles` 16/16 ok, `tests.test_fix_mask_alpha` 16/16 ok
  (nur vorhandene Tests ausgefuehrt, nichts neu geschrieben).
- Keine sichtbare Spiel-Code-/Asset-Aenderung im Diff; keine `hd/`-Dateien; kein neuer `getenv`-Schalter.

## Urteil

Gruen: Branch `alpha34-sprinkel` erfuellt die Regelpruefung und liegt bereits sauber ueber
`--no-ff`-Merge `9566813e` auf `origin/main`. Kein weiterer Merge-Commit und keine Aenderung am
Coder-Branch; Branch bleibt unveraendert. Dieser Bericht wird als naechster Commit auf `origin/main`
gepusht. Issue #34 bleibt OPEN (kein Kommentar, kein Close), `decisions/` unberuehrt, kein Tag/Release.

## Score

- `/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
  (Stand 2026-12-19T02:52:42Z): COMI 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien;
  PSP matched 5/5 (0 leer, 3 Bildinhalte), SSIM 0,9922, FLIP 0,0536, Kanten 0,0642.
