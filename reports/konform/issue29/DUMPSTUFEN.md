# Rohkomposit-Stufen Issue #29 – 8 offene Braunpixel Raum 44

Stand: 2026-12-19, Branch `mess29-dumpstufen`, HEAD beim Start `0b2c0e89`
(`Merge branch 'sicht60-display'`). Rolle coder: kein Fix, kein Build, keine
Kompilierung, kein neuer Schalter, keine Headless-/Emulator- oder schweren
Messlaeufe, keine Sichtaufnahme, kein Vision-Gate, 0 Code-/Asset-Aenderungen;
Issue #29 bleibt OFFEN.

## Status: Rohstufen-Lauf nicht ausgefuehrt (Rolle coder)

Der Auftrag verlangt einen frischen Lauf mit `HD_DUMP_STEPS=1 HD_DUMP_FULL=1
HD_DUMP_DIV=1` ueber `sicht.sh`. `sicht.sh` startet das ScummVM-Binary mit
`DISPLAY=:99`, erzeugt 30 HD-/8-Bit-Frames und ist damit ein Headless-/
Emulator- und schwerer Messlauf. Die Rolle coder schliesst beides aus
("Fuehre KEINE Builds, keine emulierten/Headless-Laeufe und keine schweren
Messlaeufe aus"); deshalb wurde **kein** frischer Lauf gestartet, keine
`reports/sicht/29-dumpstufen`-Aufnahme erzeugt und keine Zahl erfunden. Die
geforderte Tabelle mit den Werten der vier Vollaufloesungsstufen bleibt fuer
den Builder offen; das Analysewerkzeug dafuer liegt bei.

## Aus vorhandenen Belegen reproduziert (nicht frisch gemessen)

Die Klassifikation aus `reports/konform/issue29/SCHATTENQUELLE.md` wurde auf
den vorhandenen committeten Belegen `reports/sicht/29-ab-default/hd.png`
(1188x960), `8bit_nativ.png` (594x480) sowie den gelesenen HD-Assets
`0044_armsdlr.png` und `LFLF_0001_AKOS_0002_aframe_22.png` nachgerechnet:

- Fenster `520,520,240,180`: **1337** braune Pixel (`R>G>B`, `40<=R<=80`).
- 933 exakt 2x2-gemittelter HD-Hintergrund, 237 Kostuem `alpha == 255`,
  124 Kostuem `0 < alpha < 255` (Quellpixel jeweils am Block-Ursprung
  `(2x,2y)`), 43 `alpha == 0`, davon 35 ShadowBlend-konform, **8 offen**.
- Die 8 offenen Koordinaten in `hd.png` (1188x960) sind damit exakt bekannt;
  im Vollaufloesungs-Komposit (2560x1920, `HD_DUMP_DIV=1`/`HD_DUMP_FULL=1`)
  entspricht `(x,y)` dem 2x2-Block `(2x..2x+1, 2y..2y+1)`:

| # | alt `(x,y)` | Vollblock `(2x,2y)` | alt HD RGB | Kostuem-Alpha tl/tr/bl/br | Status |
|---:|---|---|---|---|---|
| 1 | (610,592) | (1220,1184) | (76,26,4) | 0 / 0 / 255 / 255 | offen (Rohstufen fehlen) |
| 2 | (607,595) | (1214,1190) | (49,37,18) | 0 / 0 / 255 / 255 | offen (Rohstufen fehlen) |
| 3 | (665,598) | (1330,1196) | (68,43,19) | 0 / 0 / 0 / 0 | offen (Rohstufen fehlen) |
| 4 | (604,599) | (1208,1198) | (42,41,18) | 0 / 0 / 0 / 0 | offen (Rohstufen fehlen) |
| 5 | (602,601) | (1204,1202) | (65,33,10) | 0 / 0 / 0 / 0 | offen (Rohstufen fehlen) |
| 6 | (595,604) | (1190,1208) | (59,42,36) | 0 / 255 / 0 / 255 | offen (Rohstufen fehlen) |
| 7 | (595,607) | (1190,1214) | (41,39,25) | 0 / 255 / 0 / 255 | offen (Rohstufen fehlen) |
| 8 | (599,608) | (1198,1216) | (53,48,20) | 0 / 0 / 0 / 0 | offen (Rohstufen fehlen) |

Summe zugeordnet: **0 von 8** in diesem Zwischenstand (kein Rohstufenbeleg).

## Was der Builder pruefen muss

1. Frischen Lauf in einer Builder-Lane mit dem geforderten Befehl ausfuehren:

```
SICHT_OUT="$PWD/reports/sicht/29-dumpstufen" HD_DUMP_STEPS=1 HD_DUMP_FULL=1 \
  HD_DUMP_DIV=1 HD_ALPHA_SPY=1 bash /opt/data/projects/comi-hd/autopilot/sicht.sh 29 44 0
```

2. **Stufenpfad beachten:** `hdDumpStep` schreibt die vier Stufen nicht nach
   `SICHT_OUT`, sondern fest nach
   `/opt/data/projects/comi-hd/work/dumps/hd_step_<name>.ppm`
   (`gfx.cpp:2016-2027`). Mit `HD_DUMP_AT=0` ist `hdDumpNow()` in jedem Frame
   wahr, die Dateien werden also je Frame ueberschrieben und sind global
   (andere Lanes koennen sie ueberschreiben). Deshalb direkt nach dem Lauf in
   den nicht versionierten Scratch-Ordner kopieren:

```
mkdir -p /opt/data/cache/scratch/29-dumpstufen/stufen
cp -v /opt/data/projects/comi-hd/work/dumps/hd_step_1_hintergrund.ppm \
      /opt/data/projects/comi-hd/work/dumps/hd_step_2_vordergrund.ppm \
      /opt/data/projects/comi-hd/work/dumps/hd_step_3_objekte.ppm \
      /opt/data/projects/comi-hd/work/dumps/hd_step_4_kostueme.ppm \
      /opt/data/cache/scratch/29-dumpstufen/stufen/
```

   Erwartete Dateiliste: vier PPM P6 `2560x1920` (`~14,7 MB` je Datei, nicht
   committen; sie gehoeren nur in `/opt/data/cache/scratch/29-dumpstufen/`).

3. Die 8 Zielpixel auf den Rohstufen auswerten:

```
/opt/data/local/comi-hd-repo/venv/bin/python3 \
  reports/konform/issue29/analyze_dumpstufen.py \
  --stage-dir /opt/data/cache/scratch/29-dumpstufen/stufen \
  --old-hd reports/sicht/29-ab-default/hd.png \
  --old-8bit-nativ reports/sicht/29-ab-default/8bit_nativ.png \
  --assets /opt/data/local/comi-hd-repo/release/linux/hd
```

   Das Skript prueft je Koordinate, ob das 2x2-Mittel der Stufe 4 dem alten
   `hd.png`-Pixel entspricht, gibt die Werte der vier Stufen fuer alle vier
   Subpixel aus und ordnet jeden Subpixel einer Quelle zu (unveraenderter
   Hintergrund, Step 2/8-Bit, Step 2.5 Objekt, Step 2.6 Kostuem deckend/halb,
   ShadowBlend, 8-Bit-Rest, Hintergrund-Restore oder `unbekannt`). Die Ausgabe
   enthaelt die geforderte Tabelle und die Summe `aufgeloest`/`offen`.

4. Wenn die Stufen bestaetigt sind, hier den Status ersetzen, den frischen
   Lauf (Frames, Paar, Dateiliste, Log-Zitate) und die Tabelle je einem der 8
   Pixel mit Quelle bzw. `nicht aufloesbar` eintragen. Kleine Ausschnitte
   duerfen unter 1 MB in den Branch, die grossen PPMs nicht. `seq/` aus dem
   Sichtordner vor dem Commit entfernen, `meta.json` mit `issue`, `title`,
   `room`, `stand`, `findings`, `questions` anlegen.

## Score-Zeile

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(2026-12-19T10:06:15Z):

`COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`

## Pruefung / Randbedingungen

- Kein Build, keine Kompilierung, kein neuer Schalter, kein Fix, kein
  Emulator-/Headless-Lauf, kein `sicht.sh`, kein Vision-Gate.
- Keine Assets, kein Push, kein Merge, kein Tag, nichts geloescht; #29 bleibt
  OPEN.
- Nur `reports/konform/issue29/DUMPSTUFEN.md` und
  `reports/konform/issue29/analyze_dumpstufen.py` in diesem Commit.
  `scripts/setup_build_env.sh` (` M`) sowie `opencode.json`/`run/` (`??`)
  waren beim Start vorhanden und blieben unberuehrt.
- Die Basisdaten fuer die Reproduktion lagen nur lesend aus
  `reports/sicht/29-ab-default` (per `git show`) und den HD-Assets vor;
  Scratch-Kopien liegen unter `/opt/data/cache/scratch/29-dumpstufen/old/`.
