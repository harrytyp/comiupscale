# MESSUNG_AB Issue #29 – Alpha-0-Schatten Raum 44: Default gegen HD_NO_SHADOWBLEND

Stand: 2026-12-19, Lane `build/sammel-1219f` von `origin/main` = `b47f0431`.
Rolle build: gebaut/geprueft, zwei frische Sichtlaeufe Raum 44, Messung, Vision-Gate.
Kein Fix in `gfx.cpp`, kein neuer `getenv`-Schalter, keine Asset-Aenderung, nichts geloescht
ausser den eigenen `seq/`-/`run/`-Verzeichnissen der Sichtlaeufe.

## Build

Build ueber den vorhandenen Wrapper:

```
/opt/data/projects/comi-hd/autopilot/build-lane.sh \
  /opt/data/local/comi-hd-repo/scummvm/fork/build-x11
```

Rueckgabe 0 (`make -j1` mit `ccache`, Make hatte fuer den unveraenderten Quellstand nichts
nachzubauen). Das von `sicht.sh` verwendete Produktions-Binary
`/opt/data/local/comi-hd-repo/scummvm/fork/build-x11/scummvm` ist damit auf dem geprueften
Stand.

## Aufnahme (beide frisch)

```
SICHT_OUT="$PWD/reports/sicht/29-ab-default" HD_ALPHA_SPY=1 \
  bash /opt/data/projects/comi-hd/autopilot/sicht.sh 29 44 0
SICHT_OUT="$PWD/reports/sicht/29-ab-noblend" HD_ALPHA_SPY=1 HD_NO_SHADOWBLEND=1 \
  bash /opt/data/projects/comi-hd/autopilot/sicht.sh 29 44 0
```

- Default: `abbruch nach 17 s, rc=0`, `rc=0 h=33 r=33`, Paar `h00018.ppm/r00018.ppm`,
  Korrelation 0.979 -> `sicher`.
- NO_SHADOWBLEND: `abbruch nach 16 s, rc=0`, `rc=0 h=33 r=33`, Paar `h00018.ppm/r00018.ppm`,
  Korrelation 0.979 -> `sicher`.
- `meta.json` in beiden Ordnern: `issue=29`, `room=44`, `stand=2026-12-19`, kein `ersatzpaar`.
- `seq/`, `run/` und `run.log` vor dem Commit aus den Sichtordnern entfernt; die Rohlogs
  liegen nicht im Worktree.

## Log-Zitate (HD_ALPHA_SPY, Spielfigur ai=1 akos=2 cel=22)

Default (`HD_ALPHA_SPY=1`, ShadowBlend an), `F=0`:

```
F=0 ALPHASPY ai=1 akos=2 cel=22 schatten=3 blit=260x671@1156,576 a0=29620 a0bg=21640 a0keep8=605 a0hd=0 a0schatten=7375 opak=80372 halb=11915
F=0 step2.6 costumes: loaded=5 skipped=77 (noCostume=77 noCel=0 noHdCostume=0 loadFail=0) maskiert=70812 saum=21046 randdeckend=0 randhalb=49603 px=839921 rest8=547 schatten=7560
```

`HD_NO_SHADOWBLEND=1` (ShadowBlend aus), `F=0`:

```
F=0 ALPHASPY ai=1 akos=2 cel=22 schatten=3 blit=260x671@1156,576 a0=29620 a0bg=24020 a0keep8=5600 a0hd=0 a0schatten=0 opak=80372 halb=11915
F=0 step2.6 costumes: loaded=5 skipped=77 (noCostume=77 noCel=0 noHdCostume=0 loadFail=0) maskiert=70812 saum=21046 randdeckend=0 randhalb=49603 px=839921 rest8=547 schatten=180
```

Die `ALPHASPY`-Zeile `ai=1 akos=2 cel=22` ist in jedem Lauf in allen 80 geloggten Frames
wertgleich (`a0=29620`, `a0bg=21640/24020`, `a0keep8=605/5600`, `a0schatten=7375/0`).

## Messwerte A/B

Braunpixel wie in `reports/sicht/29` (Branch `sicht29-gate`): deckend braun = `R>G>B` mit
`40<=R<=80`; Messfenster `520,520,240,180` = `x=520..759`, `y=520..699` (43200 Pixel) in
`hd.png` und `8bit.png` des gewaehlten Paares F18 (beide 1188x960).

| Lauf | a0schatten | a0keep8 | step2.6 `schatten` | HD braun (px, %) | 8-Bit braun (px, %) | Luma HD / 8-Bit |
|---|---:|---:|---:|---:|---:|---:|
| Default (`HD_ALPHA_SPY=1`) | 7375 | 605 | 7560 | 1337 / 3,09 % | 795 / 1,84 % | 154,31 / 155,15 |
| `HD_NO_SHADOWBLEND=1` | 0 | 5600 | 180 | 1325 / 3,07 % | 795 / 1,84 % | 154,92 / 155,15 |

Differenz Default -> NO_SHADOWBLEND: `a0schatten` 7375 -> 0, `a0keep8` 605 -> 5600,
`step2.6 schatten` 7560 -> 180; HD-Braunpixel 1337 -> 1325 (nur -12), 8-Bit unveraendert 795.
Der HD-Braunpixel-Ueberschuss gegen 8-Bit bleibt in beiden Laeufen bestehen
(+542 Default, +530 NO_SHADOWBLEND).

## Vision-Gate

Frage jeweils: `Ist unter der Figur im rechten HD-Bild ein brauner Schatten sichtbar, der im
linken 8-Bit-Bild fehlt oder deutlich schwaecher ist?` mit `--issue 29 --raum 44
--fenster 520,520,240,180`.

- Default: Exit 0, `status=bestanden`, beide Modelle einig `ja`; Belege in
  `reports/sicht/29-ab-default/vision_gate/`.
- NO_SHADOWBLEND: Exit 0, `status=bestanden`, beide Modelle einig `ja`; Belege in
  `reports/sicht/29-ab-noblend/vision_gate/`.

## Pruefung und Merge der Berichtsbranches

Geprueft mit `git log --stat`/`git diff --name-status origin/main...<branch>`:

- `issue29-sichtpfad` (`d8db2b1a`): nur `reports/konform/issue29/SICHTPFAD.md`, kein Code,
  keine Assets; war bereits ueber Merge `7be6817f` auf `origin/main`.
- `issue35-cursor-ursache` (`5ada4596`): nur `reports/konform/issue35/URSACHE.md`, kein Code,
  keine Assets; war bereits ueber Merge `b47f0431` auf `origin/main`.
- `issue60-screenshots` (`729672ee`): nur `reports/konform/issue60/SCREENSHOTS.md` und
  `glitch1.jpg`/`glitch2.jpg`, kein Code, keine Assets; per `--no-ff` gemergt:
  `91a91fdc Merge branch 'issue60-screenshots': Screenshots des Melders sichern und abgleichen (Issue #60)`.

## Score-Zeile

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(2026-12-19T06:59:10Z):
`COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`

## Ergebnis

- Produktions-Binary geprueft gebaut, zwei frische Raum-44-Laeufe mit `HD_ALPHA_SPY=1`
  (Default und `HD_NO_SHADOWBLEND=1`) ohne Fehler.
- `a0schatten`/`a0keep8` und Braunpixel beider Laeufe mit Log-Zitat belegt; HD-Braunpixel
  aendern sich durch `HD_NO_SHADOWBLEND` nur um 12 Pixel (1337 -> 1325).
- Alle drei Berichtsbranches geprueft; `issue60-screenshots` gemergt, die anderen beiden
  lagen bereits auf `origin/main`.
- #29 bleibt OPEN; kein Fix, keine Assets, keine Issues geschlossen.
