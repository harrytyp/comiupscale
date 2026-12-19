# Merge-Bericht Build/Emulation Issue #34 (Alpha-Sprenkel)

Stand: 2026-12-19. Lane-Branch `fix34-alpha-sprenkel` (Kopf `0e910f19`,
Basis `ba07beca`), Arbeitsbaum `/opt/data/worktrees/comi-build`.
Geprueft wurde der Coder-Stand aus `0e910f19`; `hd/` blieb unveraendert,
kein neuer `getenv`-Schalter, keine Aenderung an C++/Fork-Code, keine Assets
in `hd/`, kein Push, kein Tag, kein Release, keine Issue-Kommentare.
Issue #34 bleibt **OFFEN**; die Asset-Entscheidung `comi-34-texturen` liegt
weiter bei Kolja.

## Pruefzeilen (alle rc 0)

| Pruefung | Ergebnis |
|---|---|
| `git diff --check` | rc 0 |
| `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` | **21** (unveraendert) |
| `venv/bin/python3 -m unittest tests.test_fill_alpha_speckles` | **16 Tests, OK**, rc 0 |
| `venv/bin/python3 reports/konform/issue34/glaettung_issue34.py --production /opt/data/local/comi-hd-repo/hd/objects` | rc 0 |

Messung aus `glaettung_issue34.py` (982 Objekttexturen in
`/opt/data/local/comi-hd-repo/hd/objects`, nur lesend):

- Vorher (alle): **239 Dateien / 34590** Sprenkelpixel.
- Nachher (alle): **0 Dateien / 0** Sprenkelpixel.
- Meldegrenze >= 32 px/Datei: vorher **112 / 33009**, nachher **0 / 0**.
- Grosse Innenloecher (>= 64 px): vorher **280** / nachher **280**.
- Geaendert: 239 Dateien / 34590 Pixel, davon Zwischenwerte 1..254: **0**.
- Harte 0/255-Uebergaenge gesamt (4er): 1103599 -> **1010865**.
- Harte 0/255-Kanten an kleinen Loechern: 92734 -> **0**.
- Randring ausserhalb der Loecher: mittlere Alpha-Aenderung max **0.0000**.
- Gegenprobe `0019_stage-broken-dishes_0000.png`: grosse Loecher 27->27,
  groesstes 4801->4801 px, Sprenkel 961/2875 -> 0/0 px.
- Gegenprobe `0037_lc-plank-plank_0001.png`: grosse Loecher 20->20,
  groesstes 5254->5254 px, Sprenkel 1101/2283 -> 0/0 px.

## Build und Regression

- Konfiguration im Lane-Verzeichnis `scummvm/fork/build-x11` mit denselben
  Flags wie in der vorigen Build-Lane (`../configure --opengl-mode=none
  --disable-nasm --disable-all-engines --enable-engine=scumm
  --enable-engine=scumm-7-8 --with-sdl-prefix=/opt/data/tmp/sdl-x11
  --with-png-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix
  --with-zlib-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix`),
  `CONFIGURE_RC=0`.
- Build ueber `/opt/data/projects/comi-hd/autopilot/build-lane.sh`
  (`flock` auf `build.lock`, `make -j1`, ccache 4.11.2,
  `CCACHE_DIR=/opt/data/cache/ccache`): **BUILD_RC=0**, `LINK scummvm`.
  Binary `scummvm/fork/build-x11/scummvm`, sha256
  `d9963166d7fe8672053812bd8e75c7d55b62f2ea8a8ac4591f6526a385988602`.
- Regression (`/opt/data/local/comi-hd-repo/venv/bin/python3
  /opt/data/projects/comi-hd/harness/regress.py
  /opt/data/projects/comi-hd/harness/baseline.json` im Haupt-Repo-Baum):
  `Faelle: 33 Baseline, 38 jetzt, 5 neu` (`19, 30, 65, 66, 67`),
  `keine Regression`, **REGRESS_RC=0**.

## hd/ unveraendert

- `git status --porcelain -- hd/` im Haupt-Repo `/opt/data/local/comi-hd-repo`
  vor und nach Messung/Build/Regression **leer**; `hd/objects` wurde nur
  gelesen. Fremde Arbeitsbaum-Aenderungen (`FixFiles.bat`-EOL, `opencode.json`,
  `run/`, sonstige untracked Dateien des Haupt-Repos) blieben unberuehrt.

## Merge und Score

- Ziel-`main` vor Merge: `e8f49b87` (Merge `fix63-mort`, Nur-Bericht).
  Feature-Merge mit `git merge --no-ff fix34-alpha-sprenkel` (Commit als
  `harrytyp`, kein Push).
- Enthaltene Aenderung: `scripts/alpha_speckles.py` (Glaettungsstufe
  `_glaette_inseln`, Median/Mean), `scripts/fill_alpha_speckles.py`
  (`--method`), Belege unter `reports/konform/issue34/`.
- Score (`/opt/data/local/comi-hd-repo/venv/bin/python3
  /opt/data/scripts/score_projects.py`, 2026-12-19T16:51:48Z):
  `COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`.

## Offen

- Issue #34 bleibt OFFEN. Die 239 geglaetteten Texturen sind Kandidaten unter
  `reports/konform/issue34/glaettung/`; die Uebernahme in den Produktionspack
  `hd/` ist die Entscheidung `comi-34-texturen` bei Kolja.
