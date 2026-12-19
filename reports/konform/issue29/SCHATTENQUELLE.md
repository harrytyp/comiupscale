# Schattenquelle Issue #29 – Zuordnung der 1337 braunen Pixel in Raum 44

Stand: 2026-12-19, Branch `issue29-schattenquelle`, HEAD beim Start `526d644a`
(`origin/main` stand zwei reine Build-Berichts-Commits spaeter: `6d7e7e8d`).
Rolle coder: nur gelesen/gemessen, 0 Codeaenderungen, 0 Assetaenderungen,
kein Build, kein neuer `getenv`-Schalter, Issue #29 bleibt OPEN.

## Ergebnis (Zahl)

Von den **1337** braunen Pixeln im Fenster `520,520,240,180` des Paares
`h00018.ppm/r00018.ppm` aus `reports/sicht/29-ab-default` sind:

| Quelle / Draw-Pfad | Pixel | Anteil | Beleg |
|---|---:|---:|---|
| **HD-Hintergrund** `hd/backgrounds/0044_armsdlr.png`, Schritt 1, unveraendert | **933** | **69,78 %** | Pixelwert exakt gleich dem 2x2-gemittelten Hintergrundausschnitt `(184,0)-(2744,1920)`, `gfx.cpp:2895-2928` |
| **HD-Kostuem deckend** (`alpha == 255`, Textur `LFLF_0001_AKOS_0002_aframe_22.png`) | **237** | **17,73 %** | `gfx.cpp:5201-5211` (`dstRow[ox] = pix`), Quellpixel mit `alpha == 255` |
| **HD-Kostuem halbtransparent** (`0 < alpha < 255`, dieselbe Textur) | **124** | **9,27 %** | `gfx.cpp:5212-5231` (Alpha-Blend mit `dst`), Quellpixel mit `0 < alpha < 255` |
| **Alpha-0-Schattenblend** (HD-Hintergrund abgedunkelt) | **35** | **2,62 %** | `gfx.cpp:5279-5319`, `dstRow[ox] = bgPix * k / 255`; `k = 174..200` passt auf ±1 zu `hd = bg * k / 255` |
| **offen (Rand/pixelgemischt)** | **8** | **0,60 %** | Quellpixel `alpha == 0`, 2x2-Mittelung an der Schattenkante; ohne Rohkomposit-Dump nicht weiter aufloesbar |
| **Summe** | **1337** | **100,00 %** | **1329 / 1337 = 99,40 % zugeordnet** |

Damit sind **96,78 % (1294/1337)** allein aus HD-Hintergrund plus deckenden/
halbtransparenten HD-Kostuemtextur-Pixeln belegt, **99,40 % (1329/1337)** mit dem
ShadowBlend-Anteil. Die 90-%-Huerde ist erfuellt.

**Kurzfassung:** Die 1337 braunen Pixel sind ueberwiegend gar keine Schattenpixel:
933 sind unveraenderter brauner Bildinhalt des HD-Hintergrunds, 361 sind
Texturpixel der Figur mit `alpha > 0` ausserhalb der Alpha-0-Schattenflaeche.
Nur 230 der 1337 Braunpixel liegen ueberhaupt auf Quellpixeln mit `alpha == 0`
(43 davon beruehrt, 35 ShadowBlend, 8 offen; 187 unveraenderter Hintergrund).
Die rohe Palettenindex-4-Farbe `(83,43,43)` kommt im Fenster weder im HD-Bild
noch im 8-Bit-Bild vor (0 Pixel in beiden).

## Log-Zitate (aus `reports/konform/issue29/MESSUNG_AB.md`, Paar F18 = `h00018/r00018`)

Default (`HD_ALPHA_SPY=1`, ShadowBlend an), `F=0 ai=1 akos=2 cel=22`:

```
F=0 ALPHASPY ai=1 akos=2 cel=22 schatten=3 blit=260x671@1156,576 a0=29620 a0bg=21640 a0keep8=605 a0hd=0 a0schatten=7375 opak=80372 halb=11915
F=0 step2.6 costumes: loaded=5 skipped=77 (noCostume=77 noCel=0 noHdCostume=0 loadFail=0) maskiert=70812 saum=21046 randdeckend=0 randhalb=49603 px=839921 rest8=547 schatten=7560
```

`HD_NO_SHADOWBLEND=1` (ShadowBlend aus):

```
F=0 ALPHASPY ai=1 akos=2 cel=22 schatten=3 blit=260x671@1156,576 a0=29620 a0bg=24020 a0keep8=5600 a0hd=0 a0schatten=0 opak=80372 halb=11915
F=0 step2.6 costumes: loaded=5 skipped=77 (noCostume=77 noCel=0 noHdCostume=0 loadFail=0) maskiert=70812 saum=21046 randdeckend=0 randhalb=49603 px=839921 rest8=547 schatten=180
```

Braunpixel im Fenster `520,520,240,180` (43200 Pixel, `R>G>B`, `40<=R<=80`):
Default **1337**, `HD_NO_SHADOWBLEND=1` **1325**, 8-Bit **795** (beide Laeufe).

## Zuordnung im Code (nur gelesen, HEAD `526d644a`)

- **Hintergrund, Schritt 1:** `_hdComposite` wird aus `_hdBackgroundSurface`
  ab `srcBgX = camX` kopiert, RGB→RGBA, `gfx.cpp:2895-2928` (memcpy-Pfad
  `:2916-2918`, 24→32-Bit `:2920-2927`). Fuer Raum 44 ist das
  `hd/backgrounds/0044_armsdlr.png` (3808x1920, Log `hdgeom ... bg=3808x1920
  room=952x480 comp=2560x1920 ... camX=184`, `run_alt/hd_state.log`). Die
  HD-Komposition wird mit `HD_DUMP_DIV=2` abgelegt (`gfx.cpp:6492-6499`),
  `hd.png` ist der Ausschnitt `x0=0, Breite 1188` (`sicht.sh`); die
  Uebereinstimmung mit dem 2x2-gemittelten Hintergrundausschnitt ab `(184,0)`
  ist exakt bei **1.053.703 von 1.140.480** Pixeln (92,4 %) — die
  Abweichungen sind die gezeichneten Figur-/Objektpixel.
- **8-Bit-Vordergrund, Schritt 2:** `palFg[curPix]` aus `_currentPalette`
  (`gfx.cpp:3170-3173`) wird fuer jedes Vordergrundpixel (`curPix != cleanRow[sx]`,
  `:3200-3206`) 4x4-erweitert in `_hdComposite` geschrieben (`:3282`,
  `:3316-3318`). `hdFg8Map` merkt die Silhouette (`:3263-3265`).
- **HD-Kostuem, Schritt 2.6, `alpha > 0`:**
  - `alpha == 255`: `dstRow[ox] = pix` und Alpha-Maske setzen, `gfx.cpp:5201-5211`.
  - `0 < alpha < 255`: Blend `src*alpha + dst*(255-alpha) / 255`, `gfx.cpp:5212-5231`.
  - Der Brown-Skip fuer `_shadowMode == 3` greift nur bei `alpha == 255`
    (`gfx.cpp:5183-5199`); die Alpha-0-Schattenflaeche ist davon nicht betroffen
    (`BEFUND.md`: 20768/20768 `alpha == 0`).
- **HD-Kostuem, Schritt 2.6, `alpha == 0`:** `gfx.cpp:5232-5361`.
  - ShadowBlend: `_shadowPalette[(lvl<<8)+cleanP] == curP`, `sa` aus
    `_currentPalette`, `dstRow[ox] = bgPix * (255-sa) / 255`, Zaehler
    `spyA0Shadow`/`step26_shadow`, `gfx.cpp:5279-5319`.
  - 8-Bit-Rest bleibt stehen (`spyA0Keep`), wenn ShadowBlend nicht greift und
    `foregroundBelow` wahr ist, `gfx.cpp:5343-5355` (Log-Zaehler `a0keep8`).
  - Hintergrund-Restore (`spyA0Bg`), `gfx.cpp:5343-5353`.
  - Layer-Modell (`layerModel`) nutzt `hdLayerAlpha`, `gfx.cpp:5324-5342`.
  - Log-Ausgabe: `gfx.cpp:5433-5443` (`ALPHASPY`) und `:5461-5462`
    (`step2.6 costumes`).
- **8-Bit-Schatten ist kein Index-4-Braun:** `base-costume.cpp:348-370`
  remappt `pcolor < 8` ueber `_shadowTable[(pcolor<<8)+*dst]`; `_shadowMode = 3`
  fuer Raum 44 (`akos.cpp:535-537`, `gfx.cpp:4733-4735`). Deshalb ist die
  Palette-4-Farbe `(83,43,43)` im 8-Bit-Bild nicht sichtbar; sichtbar sind die
  schattentabellen-abgedunkelten Hintergrundfarben (z. B. `(95,55,31)`,
  `(123,83,43)`, `(75,59,27)`).

## Geometrie und Klassifikation des Fensters

- `hd.png`/`8bit.png`: 1188x960; `8bit_nativ.png`: 594x480. HD-Pixel `(hx,hy)`
  entspricht Komposit `(2*hx,2*hy)` und 8-Bit-Pixel `(hx/2,hy/2)`.
- Figur `ai=1 akos=2 cel=22`: `blit=260x671@1156,576` im Komposit
  (`scl=200,200`, Textur 332x856). Abbildung ohne Spiegelung:
  `ox = 2*hx - 1156`, `oy = 2*hy - 576`,
  `srcX = floor(ox*255/200)`, `srcY = floor(oy*255/200)`; ohne Spiegelung
  passen 14.980 deckende Texturpixel exakt (±2) aufs HD-Bild, gespiegelt nur
  6.651 (Spiegelung verworfen).
- Fenstergrenzen im Komposit: `x=1040..1518`, `y=1040..1398`; der Kostuembox
  reicht `x=1156..1415`, `y=576..1246`. Die Alpha-0-Schattenflaeche der Textur
  (Quellzeilen `y=756..855`, `BEFUND.md`) liegt im `hd.png` bei etwa
  `y=584..623`.
- Klassifikation der 1337 Braunpixel Default: 933 exakt Hintergrund; 237
  `alpha == 255`; 124 `0 < alpha < 255`; 43 `alpha == 0` beruehrt (davon 35
  ShadowBlend-konform, 8 offen); alle 404 beruehrten Pixel liegen im
  Kostuembox (`hd.png`-Koordinaten `x=594..681`, `y=520..620`). 740 der 1337
  liegen ausserhalb des Kostuemkastens und sind unveraenderter Hintergrund.

## A/B und Sichtbarkeit des 8-Bit-Pfads

`HD_NO_SHADOWBLEND=1` im selben Fenster/Pixelklassifikation:

| Klasse | Default | `HD_NO_SHADOWBLEND=1` |
|---|---:|---:|
| Braunpixel gesamt | 1337 | 1325 |
| HD-Hintergrund unveraendert | 933 | 945 |
| Textur `alpha == 255` | 237 | 236 |
| Textur `0 < alpha < 255` | 124 | 124 |
| Textur `alpha == 0` beruehrt | 43 | 20 |
| davon exakt gleich 8-Bit-Nativpixel | 0 | **11** |

- Im Fenster aendern sich zwischen Default und NO_SHADOWBLEND **1899** Pixel
  (1826 davon Quell-`alpha == 0`, 58 `0 < alpha < 255` Rand, 15 `alpha == 255`
  Rand); die Braunzahl aendert sich nur um **-12** (22 nur Default braun,
  10 nur NO_SHADOWBLEND braun).
- **Ja, der 8-Bit-Costume-Pfad bleibt unter dem HD-Bild sichtbar**, wenn der
  Alpha-0-Zweig ihn nicht ueberschreibt: `a0keep8` steigt von 605 (Default)
  auf 5600 (NO_SHADOWBLEND), und mindestens 11 braune Pixel im Fenster sind
  exakt das 8-Bit-Nativpixel (Palette/Schatten-Tabelle aus Schritt 2,
  `gfx.cpp:3282`). Es ist aber **nicht** die rohe Palettenindex-4-Farbe
  `(83,43,43)` (0 Treffer in HD und 8-Bit im Fenster), sondern das
  schattentabellen-abgedunkelte Hintergrundbraun. Mit ShadowBlend an werden
  diese 8-Bit-Reste im Wesentlichen durch die abgedunkelte HD-Hintergrundfarbe
  ersetzt (35 der 43 beruehrten Alpha-0-Braunpixel); der grosse Rest der 1337
  Braunpixel ist HD-Hintergrund bzw. deckende/semtransparente Kostuemtextur
  und hat mit dem Schatten nichts zu tun.

## Offene Luecke und naechstes Messmittel (nicht geraten)

8 der 1337 Braunpixel (0,60 %) sind `alpha == 0`, beruehrt und passen weder
exakt auf `bg*k/255` noch auf das 8-Bit-Nativpixel; sie liegen an der
Schattenkante `x=595..665, y=589..619` und sind mit hoher Wahrscheinlichkeit
2x2-Mischpixel aus ShadowBlend- und Textur-/Hintergrundanteil. Zur Aufloesung
fehlt der Rohkomposit-Dump vor der 2x2-Mittelung. Naechstes Messmittel mit
**vorhandenen** Schaltern, kein neuer Schalter:

```
SICHT_OUT="$PWD/reports/sicht/29-dumpstufen" HD_DUMP_STEPS=1 HD_DUMP_FULL=1 \
  HD_DUMP_DIV=1 HD_ALPHA_SPY=1 bash /opt/data/projects/comi-hd/autopilot/sicht.sh 29 44 0
```

Damit liegen `1_hintergrund`, `2_vordergrund`, `3_objekte`, `4_kostueme` in
voller Aufloesung (2560x1920) vor; optional zusaetzlich `HD_TINT_8BIT=1`, um
die 8-Bit-Reste direkt als Magenta zu zaehlen. Kein Fix, keine
Kompilierung noetig.

## Pruefung / Randbedingungen

- Keine Datei ausser `reports/konform/issue29/SCHATTENQUELLE.md` angelegt
  oder geaendert; `scripts/setup_build_env.sh` (` M`) und `opencode.json`/`run/`
  (`??`) waren beim Start vorhanden und blieben unberuehrt.
- Keine Assets, kein Build, keine Sichtaufnahme, kein Vision-Gate, kein Push,
  kein Merge, keine Issues geaendert; #29 bleibt OPEN.
- Hilfsberechnungen liefen ausschliesslich auf den vorhandenen Belegen aus
  `git show HEAD:reports/sicht/29-ab-*` und dem HD-Hintergrund/Kostuem-Asset
  (nur gelesen), ohne Dateien im Worktree.
