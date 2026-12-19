# Rohkomposit-Stufen Issue #29 – 8 offene Braunpixel Raum 44

Stand: 2026-12-19, Branch `mess29-dumpstufen`, Basis `df247c31`, Merge
`984a375c` (Branch `997203c0` auf `main`). Rolle build: frischer Rohstufen-Lauf
und Zuordnung der 8 offenen Braunpixel. Kein Quelltextfix, kein neuer Schalter,
keine Assets geaendert; Issue #29 bleibt OFFEN.

## Merge, Build und Regression

- `git diff --stat origin/main...mess29-dumpstufen` vor dem Bericht: nur
  `reports/konform/issue29/DUMPSTUFEN.md` und
  `reports/konform/issue29/analyze_dumpstufen.py`.
- Merge `--no-ff` mit `origin/main` als `984a375c`, Push `HEAD:main`;
  `git merge-base --is-ancestor 997203c0 origin/main` rc 0.
- Build: `cd scummvm/fork/build-x11 && flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1`
  im Haupt-Repo auf `main`, rc 0.
- Regression: `/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/projects/comi-hd/harness/regress.py /opt/data/projects/comi-hd/harness/baseline.json`
  im Haupt-Repo, Exit 0: `Faelle: 33 Baseline, 38 jetzt, 5 neu`, `keine Regression`.

## Frischer Rohstufen-Lauf (Rolle build)

Ausgefuehrt im Lane-Worktree:

```
SICHT_OUT="$PWD/reports/sicht/29-dumpstufen" HD_DUMP_STEPS=1 HD_DUMP_FULL=1 \
  HD_DUMP_DIV=1 HD_ALPHA_SPY=1 bash /opt/data/projects/comi-hd/autopilot/sicht.sh 29 44 0
```

Ergebnis: `abbruch nach 25 s, rc=0`, `rc=0 h=32 r=32`; Paar
`h00018.ppm/r00018.ppm`, Korrelation `0.978`, `ausrichtung.txt` beginnt mit
`sicher` (`gleicher Frame h00018.ppm/r00018.ppm, Korrelation 0.978, mittlere
Differenz 34.36`). `messung.txt`: `basis=h00018.ppm/r00018.ppm`,
`korrelation=0.978`, `abweichung_pixel=1656077`. `seq/` wurde vor dem Commit
geloescht.

Direkt nach dem Lauf (vor einem moeglichen Ueberschreiben durch andere Lanes)
in den nicht versionierten Scratch-Ordner kopiert:

```
mkdir -p /opt/data/cache/scratch/29-dumpstufen/stufen
cp -v /opt/data/projects/comi-hd/work/dumps/hd_step_1_hintergrund.ppm \
      /opt/data/projects/comi-hd/work/dumps/hd_step_2_vordergrund.ppm \
      /opt/data/projects/comi-hd/work/dumps/hd_step_3_objekte.ppm \
      /opt/data/projects/comi-hd/work/dumps/hd_step_4_kostueme.ppm \
      /opt/data/cache/scratch/29-dumpstufen/stufen/
```

Dateiliste in `/opt/data/cache/scratch/29-dumpstufen/stufen/` (nicht committet):

| Datei | Format | Groesse | Groesse Pixel |
|---|---|---:|---|
| `hd_step_1_hintergrund.ppm` | PPM P6 | 14745617 | 2560x1920 |
| `hd_step_2_vordergrund.ppm` | PPM P6 | 14745617 | 2560x1920 |
| `hd_step_3_objekte.ppm` | PPM P6 | 14745617 | 2560x1920 |
| `hd_step_4_kostueme.ppm` | PPM P6 | 14745617 | 2560x1920 |

Logbelege aus dem Lauf (`hd_state.log`): `F=90 costume HIT: actor=1 costume=0002
cel=22 pos=(1156,576) surf=332x856 sort=300 scl=200,200 blit=260x671`;
`F=73 ALPHASPY ai=1 akos=2 cel=22 schatten=3 blit=260x671@1156,576 a0=29620
a0bg=21640 a0keep8=605 a0hd=0 a0schatten=7375 opak=80372 halb=11915`.

## Analysewerkzeug

`reports/konform/issue29/analyze_dumpstufen.py` wurde um die Nachbearbeitung
des Kostuems wie im Engine-Ladepfad ergaenzt (`hdFillAlphaHoles` 3 Durchgaenge,
`removeWhiteFringe` aus `hd_fringe.h`) und ordnet Subpixel exakt nach dem
Komposit-Pfad zu (alpha 255 deckend, 0 < alpha < 255 Halbblend, alpha 0
ShadowBlend auf HD-Hintergrund mit exaktem k, 8-Bit-Vordergrund erhalten,
Hintergrund-Restore, ShadowMode-3-Braunmaske). Vorher erschienen 29 von 32
Subpixeln als `unbekannt`, weil die Roh-PNG-Loecher/Fransen nicht der
geladenen Flaeche entsprachen.

Aufruf (alte Paare lagen als Kopie in `/opt/data/cache/scratch/29-dumpstufen/old/`,
weil `reports/sicht/29-ab-default` im sparse Worktree nicht ausgecheckt ist):

```
/opt/data/local/comi-hd-repo/venv/bin/python3 \
  reports/konform/issue29/analyze_dumpstufen.py \
  --stage-dir /opt/data/cache/scratch/29-dumpstufen/stufen \
  --old-hd /opt/data/cache/scratch/29-dumpstufen/old/hd.png \
  --old-8bit-nativ /opt/data/cache/scratch/29-dumpstufen/old/8bit_nativ.png \
  --assets /opt/data/local/comi-hd-repo/release/linux/hd
```

Vollausgabe: `reports/konform/issue29/rohstufen_analyse.txt`.

## Ergebnis je Pixel (2x2-Mittel der vier Stufen)

Fenster `520,520,240,180`; Zielblöcke im Vollaufloesungs-Komposit 2560x1920
je `(2x,2y)`; `s1` Hintergrund, `s2` Vordergrund, `s3` Objekte, `s4` Kostueme.

| # | alt (x,y) | Vollblock | alt HD RGB | s1 Mittel | s2 Mittel | s3 Mittel | s4 Mittel | Quelle (Subpixel) | Status |
|---:|---|---|---|---|---|---|---|---|---|
| 1 | (610,592) | (1220,1184) | (76,26,4) | (235,180,64) | (11,11,7) | (11,11,7) | (76,26,4) | 4/4 Kostuem deckend a255 | aufgeloest |
| 2 | (607,595) | (1214,1190) | (49,37,18) | (218,152,49) | (167,107,35) | (167,107,35) | (49,37,18) | 3/4 Kostuem deckend a255 + 1/4 ShadowBlend k187 auf HD-Hintergrund | aufgeloest |
| 3 | (665,598) | (1330,1196) | (68,43,19) | (201,148,72) | (201,148,72) | (201,148,72) | (68,43,19) | 3/4 Kostuem deckend a255 + 1/4 HD-Hintergrund unveraendert | aufgeloest |
| 4 | (604,599) | (1208,1198) | (42,41,18) | (233,179,66) | (171,127,43) | (171,127,43) | (42,41,18) | 3/4 Kostuem deckend a255 + 1/4 ShadowBlend k187 auf HD-Hintergrund | aufgeloest |
| 5 | (602,601) | (1204,1202) | (65,33,10) | (236,186,71) | (11,11,7) | (11,11,7) | (65,33,10) | 3/4 Kostuem deckend a255 + 1/4 alpha0: 8-Bit-Vordergrund erhalten | aufgeloest |
| 6 | (595,604) | (1190,1208) | (59,42,36) | (245,204,89) | (11,11,7) | (11,11,7) | (59,42,36) | 4/4 Kostuem deckend a255 | aufgeloest |
| 7 | (595,607) | (1190,1214) | (41,39,25) | (241,197,79) | (167,151,83) | (167,151,83) | (41,39,25) | 3/4 Kostuem deckend a255 + 1/4 Schattenmaske mode3 (Braunwert unveraendert) | aufgeloest |
| 8 | (599,608) | (1198,1216) | (53,48,20) | (233,179,71) | (171,127,43) | (171,127,43) | (53,48,20) | 3/4 Kostuem deckend a255 + 1/4 ShadowBlend k195 auf HD-Hintergrund | aufgeloest |

Alle 8 Bloecke haben `s4`-2x2-Mittel exakt gleich dem alten `hd.png`-Pixel
(8/8 `OK`). Subpixel-Quellen: 27x Kostuem deckend a255, 3x ShadowBlend auf
HD-Hintergrund (k187, k187, k195), 1x HD-Hintergrund unveraendert, 1x
alpha0-8-Bit-Vordergrund erhalten, 1x ShadowMode-3-Braunmaske unveraendert.

**Summe: aufgeloest 8 + offen 0 = 8.** Keine offenen Pixel; keine Quelle
`nicht aufloesbar`.

## Score-Zeile

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`:

`COMI: 8 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`

(Erwartet waren 7 offene Issues; gemessen 8, unveraendert, #29 bleibt OPEN.)

## Pruefung / Randbedingungen

- Kein Quelltextfix, kein neuer `getenv`-Schalter, keine Assets geaendert,
  keine Issue-Kommentare, kein Issue geschlossen, kein Tag, kein Release.
- Keine PPMs und kein `seq/` im Branch; Rohstufen nur unter
  `/opt/data/cache/scratch/29-dumpstufen/stufen/`.
- `reports/sicht/29-dumpstufen/` enthaelt `8bit.png`, `8bit_nativ.png`,
  `diff.png`, `hd.png`, `ausrichtung.txt`, `messung.txt`, `meta.json`.
