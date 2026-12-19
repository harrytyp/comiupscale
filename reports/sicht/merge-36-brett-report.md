# Build-/Emulationsbericht Issue #36 (Branch `issue36-brett-text`)

Datum: 2026-12-19. Rolle: build. Basis: `origin/main` 7b542209 (nach Fetch lag `origin/main` bereits bei 8594b509; Diff gegen Merge-Basis 7b542209 zeigt nur `scummvm/fork/engines/scumm/gfx.cpp` und `reports/konform/issue36/ebene.md`).

## Build
- Configure im Lane-Verzeichnis `scummvm/fork/build-x11` mit den Parametern aus dem main-`config.log` (rc 0).
- Erster `make -j1` unter globalem `build.lock` schlug fehl (rc 2): `gfx.cpp:952:48 error: no matching function for call to Scumm::VirtScreen::getPixels()`. Commit `016b01d2`: Aufruf auf `vs->getPixels(0, 0)` korrigiert.
- Zweiter Build rc 0; `ccache` war im PATH nicht vorhanden und wurde aus dem entpackten Debian-Paket unter `/opt/data/cache/scratch/opencode/ccache-deb` mit `CCACHE_DIR=/opt/data/cache/ccache` benutzt (LINK scummvm).
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = 21. `git diff --check` rc 0.

## Messung (Branch-Binary `scummvm/fork/build-x11/scummvm`)
- Der Coder-Fix allein ergab `restored=0`; Ursache: das Inventarbrett 114 setzt in Schritt 2.5b `hdAlphaMask=1` ueber den ganzen Brettkasten, Schritt 2.6g verwarf dadurch alle Textpixel. Commit `d4f6f830`: hdAlphaMask blockiert nicht mehr auf deckenden Brettpixeln (nur dort; Akteur-BBox-Schutz bleibt).
- `run_inventory_open.sh final36_mit 1 hd`: `step2.6g inv-board-blast-text: restored=19984 rect=(0,0)-(2560,1888)`; Textpixel in HD-Box `(400,760)-(880,880)` = **1860** (vorher 0; links durch actorBBoxMask von Guybrush begrenzt, >= 640).
- `run_inventory_open.sh final36_ohne 1 hd_suppress_114` (114 `suppress=true, rooms={}`): Textpixel = **2561** (unveraendert, wie Beleg).
- Vergleich mit Pre-Fix-Lane-Lauf: 4989 abweichende Pixel nur in `(530,812)-(781,847)`, also Textbereich; Brettinhalt ausserhalb der Textpixel unveraendert.
- `python3 /opt/data/projects/comi-hd/harness/regress.py /opt/data/projects/comi-hd/harness/baseline.json` (im Haupt-Repo ausgefuehrt, da Lane keine `reports/sicht/`-Historie hat): Exit 0, `Faelle: 33 Baseline, 38 jetzt, 5 neu`, `keine Regression`.

## Sicht und Gate
- Frischer Lauf mit `SCUMMVM_SAVEPATH=/opt/data/local/comi-hd-repo/reports/konform/issue61/raum9_run/saves`, `SICHT_CMD=$'load 16\n\nroom 9\n\nkey i\n\ngmove 140 208'`, `SICHT_CMD_WARTE=4 SICHT_CMD_DELAY=2 SICHT_FRAMES=30 SICHT_TICKS=120`, `SICHT_OUT=$PWD/reports/sicht/36-brett`.
- `ausrichtung.txt`: `sicher` (Paar `h00003.ppm/r00003.ppm`, Korrelation 0.987); `meta.json:room` = 9, kein `ersatzpaar`; `seq/` entfernt.
- Gate mit `--sicht $PWD/reports/sicht/36-brett`: **Exitcode 3 (abgelehnt)**. Grund: `raum_bild_passt_nicht`: HD-Bild passt besser zu Raum 26 (Abstand 5.2) als zu Raum 9 (54.8); das Sichtskript waehlte ein Raum-26-Paar. Kein bestandener Gate-Nachweis; `ergebnis.json` liegt unter `reports/sicht/36-brett/vision_gate/`.
- `key i`/`inv` im Boot-Param-Lauf oeffnet das Inventar nicht (VAR_INVENTORY_SCRIPT=0 bzw. Boot-Pfad); die obige Save-Load-Folge erreichte zwar Frame mit Brett/Text, aber die Sichtauswahl traf Raum 26. Sicht-HTML-Vorlage `reports/sicht/36-brett/index.html` ist mit dem abgelehnten Gate-Stand marksiert.

## Ergebnis
- Code-Branch bleibt ungemergt, kein Push, kein Tag, kein Issue-Kommentar. Abnahme offen bei Kolja; Gate wurde nicht bestanden.
