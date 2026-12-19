# MORT Issue #63 – Mort nach Pin-Aufnahme in Raum 30 (HD vs. 8 Bit)

Rolle: coder. Branch `fix63-mort`, Basis `origin/main` (`ba07beca`).
Datum: 2026-12-19. Kein Build, keine Emulation, kein Sichtlauf, keine
Produktionsassets geaendert. Fremde Arbeitsbaum-Aenderungen (`FixFiles.bat`,
`opencode.json`, `run/`) blieben unangetastet. Issue #63 bleibt **OFFEN**.

## 1. Figur / Kostuem im Raum-30-Ablauf

Die Pin-Aufnahme in Raum 30 (`act 7 707`) wechselt in Raum 72; dort wird Mort
als Akteur `i=4` / `number=4` mit **Kostuem 0365** gezeichnet
(`LFLF_0072_AKOS_0365`, 12 Cels 0..11). Belege aus dem 63d-Lauf
(`reports/konform/issue63/run63d/belege.txt`):

```
F=243 ROOM CHANGE: entering room 72, 200 objects:
F=243 ACTORS i=4 num=80 costume=0365 room=72 number=4 visible=1 dup=0
F=243 DRAW kostuem actor=4 costume=0365 cel=5 hd=(1008,972) 8bit=(252,243) blit=576x624 sort=380
F=255 DRAW kostuem actor=4 costume=0365 cel=0 hd=(1008,972) 8bit=(252,243) blit=576x624 sort=380
F=283 ROOM CHANGE: entering room 30, 200 objects:
F=243 JEV INV: count=1 objs=707
F=344 JEV OBJSTATE: obj=707 name=voodoo-pin-object pos=(392,328) sz=(16x40) where=0 untouch=1
```

Raum 30 selbst zeichnet Mort nicht; die Figur erscheint im Folgeraum 72.

## 2. Vorhandene / fehlende HD-Dateien

Produktionspack `/opt/data/local/comi-hd-repo/hd/` (Repo-Pfad
`release/linux/hd/`, `hd/` nur lesend verwendet):

- **Vorhanden (12/12):**
  `costumes/LFLF_0072_AKOS_0365_aframe_0.png` .. `aframe_11.png`,
  je **576x624 RGBA**, Groesse 237.409..239.340 Byte.
  Frame 0: SHA-256 `f5f9ce458526c0ad29f233e6d466d052c6dc67796c650112236e8ccc32baf065`;
  Frame 5: `303df75ab67a453a948c95403e01cd9b1220e05308f3d55faa8c04782c1530ed`
  (stimmt mit `docs/asset-manifest.txt` ueberein).
- **Fehlend:** keine Datei fuer AKOS 0365 (8-Bit-Kostuem hat ebenfalls
  12 Cels; HD deckt alle 12 ab). Auch die uebrigen Mort-HD-Dateien in Raum 72
  sind vorhanden:
  `backgrounds/0072_morts.png`,
  `objects/0072_morts-crack_0000.png`,
  `objects/0072_morts-lantern_0000.png`,
  `objects/0072_morts-light-beam_0000.png`.

Damit liegt weder eine fehlende HD-Datei noch eine fehlende Cel-Abdeckung vor.

## 3. Vergleich mit dem 8-Bit-Original (Groesse, Anker, Maske/Kanal, Farbe)

**8-Bit-Original** `dumps/LECF_0002/LFLF_0072/AKOS_0365`:
AKHD `version=1 flags=0x8002 chore=176 cels=12 codec=1 layers=16`; AKPL
64 Farben (Byle-RLE); alle 12 Cels sind **144x156** (AKCI).

**Groesse und Anker** aus dem DRAW-Log (F=256, Cel 0):

- HD-Anker `(1008,972)` gegen 8-Bit-Anker `(252,243)` = exakt **4,000 x 4,000**.
- HD-Blit `576x624` gegen 8-Bit-Cel `144x156` = exakt **4,000 x 4,000**.
- Skalierungsfaktor ist `_hdScale=4` (Hintergrund 2560x1920 gegen 640x480);
  `sclX/sclY` sind 255. Keine Fehlskalierung, kein Anker-Versatz.

**Maske / Alpha-Kanal** (Frame 0, `measure_mort63.py`):

- 8-Bit-Silhouette (Paletteindex != 0): **9002 px = 40,07 %** des Cels;
  x16 auf HD-Skala = 144.032 px.
- HD `Alpha >= 128`: **144.031 px**; IoU **0,9967**, nur 240 px HD-only und
  241 px 8-Bit-only (Rundungsrand), `Alpha == 255`: 134.807 px.
- Der weisse Block (28.811 px in der Textur) liegt zu **28.811/28.811** innerhalb
  der 8-Bit-Silhouette; kein einziger Weiss-Pixel ausserhalb. Der Alpha-Kanal
  ist also korrekt und nicht die Ursache.

**Farbabweichung (Texturinhalt, kein Kanal-/Maskenfehler):**

Im gerenderten Frame-Paar F=256 (`run63d/scene/h_scene_f256.ppm` /
`r_scene_f256.ppm`) im Mort-Kasten `(504,486,288,312)` bzw.
`(252,243,144,156)`:

- reiner Weissblock: **HD 7105 px** (19,73 % der Silhouette mit 36.008 px in
  h-PPM-Skala) gegen **8 Bit 0 px**.
- mittleres RGB auf der Figur-Silhouette: **HD (101,06; 71,90; 58,50)** gegen
  **8 Bit (125,12; 92,39; 62,43)**.
- Vergleich je 8-Bit-Paletteindex (Median im Cel gegen 4x4-Mittel der
  HD-Textur):

| 8-Bit-Index | Pixel | 8-Bit-RGB | HD-Textur-RGB |
|---:|---:|---|---|
| 2 (dunkelgrau) | 2033 | (79, 67, 59) | **(254, 254, 254)** → Weissblock |
| 3 (Haut) | 1655 | (244, 188, 112) | (44, 17, 1) |
| 4 | 745 | (87, 11, 0) | (155, 49, 0) |
| 6 (hell) | 539 | (232, 212, 176) | (10, 19, 13) |

Das ist keine reine Abdunklung: der Weissblock entspricht der Flaeche des
8-Bit-Index 2 (dunkelgrau), und die uebrigen Figurenfarben sind im HD-PNG
gegen falsche Farben vertauscht. Die Abweichung steckt als RGB-Inhalt in den
12 AKOS-0365-PNGs.

## 4. Codepfad (Datei:Zeile)

- `scummvm/fork/engines/scumm/akos.cpp:309` `AkosRenderer::drawLimb`; merkt
  den gezeichneten Cel `:393` (`_hdCurrentCel`) und die Limb-Position
  `:327-331`/`:415`, `_hdRelX/_hdRelY` `:409-411`.
- `scummvm/fork/engines/scumm/gfx.cpp:4523-4526` Schritt 2.6 (HD-Kostuem-
  Overlay); `loadCostume(a->_costume, cel, ...)` `:4785`; Anker
  `hdCX/hdCY` `:4973-4974`; Blitgroesse `:4996-4997`; Trace `DRAW kostuem`
  `:5023`.
- `scummvm/fork/engines/scumm/hd_costume_manager.cpp:70-74`
  `buildCostumePath` bildet `costumes/LFLF_0072_AKOS_0365_aframe_<cel>.png`;
  `:928` `loadCostume`, Pfad/Laden `:1001-1005`, `hdCelLoadImage` `:117`
  (RGBA-Uebernahme `:150-180`), `removeWhiteFringe` `:268-270`,
  `hdFillAlphaHoles` `:1015`.
- `scummvm/fork/engines/scumm/hd_fringe.h:26-28` (Weissgrenze 190,
  Rand-Alpha 32) und `:40-50`/`:53`: `removeWhiteFringe` entfernt nur
  fast-weisse Pixel mit 4-Nachbarn `alpha < 32`. Messung Frame 0:
  31.615 fast-weisse Pixel, davon **0** mit `alpha < 32`-Nachbar; der Block
  wird also nicht von diesem Filter erzeugt oder entfernt.
- `scummvm/fork/engines/scumm/gfx.cpp:5240-5250`: bei `alpha == 255` wird
  `dstRow[ox] = pix` unveraendert in das HD-Komposit geschrieben; nur
  Teilalpha `:5251-5270` wird geblendet. RGB und der deckende Weissblock
  kommen damit 1:1 aus dem PNG; es gibt keinen Paletten- oder Abdunklungspfad,
  der sie erzeugen koennte.

## 5. Hypothese und Build-Lane-Messung

**Hypothese:** Die 12 AKOS-0365-HD-PNGs sind inhaltlich falsch (falsche
Palette-/Quellenzuordnung beim HD-Erzeugen; Index 2 wurde weiss, uebrige
Farben vertauscht). Groesse, Anker, Maske und Codepfad sind korrekt; der
Laufzeitcode gibt die PNG-Farben unveraendert aus. Eine kleine Laufzeit-
Aenderung ist daher nicht die richtige Loesung; noetig ist ein neu erzeugtes
AKOS-0365-Texturpack (Kandidaten-Assets duerfen nur unter
`reports/konform/issue63/` liegen, nie in `hd/`). In diesem Auftrag wurde kein
Code und kein Asset geaendert; `hd_candidate63/` blieb unangetastet.

**Pruefung in der Build-Lane:** frisches Sichtpaar im Raum-30-Ablauf nach der
Pin-Aufnahme (Boot `--boot-param=30`, `act 7 707`, Raumwechsel nach 72,
Mort/Cel 0..11), Fenster `320,400,640,480`; dann Vision-Gate fuer Issue 63,
Raum 30, Fenster `320,400,640,480`, Frage:
`"Ist Mort im HD-Bild farblich korrekt und ohne weissen Block, waehrend das 8-Bit-Bild dieselbe Figur ohne weissen Block zeigt?"`.
Erwartung vor Asset-Fix: HD-Weissblock 7105 px, 8 Bit 0 px, RGB-Abweichung
wie oben. Erwartung nach Asset-Fix: Weissblock <= 1 px, HD-Figurmittel nahe
8 Bit, Anker-/Groessenfaktor weiter exakt 4x, Maske IoU > 0,99.

## Pruefzeilen fuer die Build-Lane

1. `git diff --stat origin/main...fix63-mort -- scummvm/`
   Erwartung: leer (keine Code-Aenderung, kein neuer `getenv`-Schalter).
2. `grep -c 'getenv' scummvm/fork/engines/scumm/gfx.cpp`
   Erwartung: `21` (unveraendert).
3. `/opt/data/local/comi-hd-repo/venv/bin/python3 reports/konform/issue63/measure_mort63.py`
   Erwartung: `ERGEBNIS: OK` (12/12 Dateien, 576x624, 12 Cels 144x156,
   Anker/Size 4,000, Maske IoU 0,9967, Weiss 28811 in Textur / 7105 im
   Renderbild gegen 0 in 8 Bit, `removeWhiteFringe`-Nachbar 0).
4. `/opt/data/local/comi-hd-repo/venv/bin/python3 reports/konform/issue63/check_texture63.py`
   Erwartung: 24 `PASS`-Zeilen, `ERGEBNIS: OK`, Exit 0.
5. `git diff --check origin/main...fix63-mort`
   Erwartung: Exit 0, keine Leerraumfehler.
6. Nach Asset-Fix (andere Lane, nicht in diesem Auftrag):
   `SICHT_OUT="$PWD/reports/sicht/63" bash /opt/data/projects/comi-hd/autopilot/sicht.sh 63 30`
   und
   `/opt/data/local/comi-hd-repo/venv/bin/python3 harness/vision_gate.py gate --issue 63 --raum 30 --fenster 320,400,640,480 --frage "Ist Mort im HD-Bild farblich korrekt und ohne weissen Block, waehrend das 8-Bit-Bild dieselbe Figur ohne weissen Block zeigt?"`
   Erwartung: Weissblock <= 1 px, Vision-Gate Exit 0 (`bestanden`) oder
   Exit 2 (`unklar`, Kolja vorlegen); kein Exit 3.

## Score

```
# Score, Stand 2026-12-19T16:45:38Z

PSP: matched 5 von 5 Port-Frames gegen 9 Referenzframes, 0 davon leer, 3 verschiedene Bildinhalte
     Ehrlich (Metrik v3): echt gematcht 5 von 5 (Mindestkorrelation 0,7), mittlere beste Korrelation 0.996
     Zusatz (Metrik v2): SSIM 0.9684, FLIP 0.0521, Kantenanteil 0.0927 bei 7787 Maskenpixeln

COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien

Ziel: PSP matched steigt, COMI issues und luecken sinken, hd_objekte steigt.
```
