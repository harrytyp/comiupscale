# Sichtpfad Issue #29 – brauner Figur-Schatten bei HD-Textur Alpha 0

Stand: Branch `issue29-sichtpfad`, Basis `origin/main` = `781348bb`
(`git status --short` beim Start: `?? opencode.json`, `?? run/` – fremd/untracked, unberuehrt).
Rolle coder: nur gelesen, kein Fix, kein Build, keine Sichtaufnahme, kein Vision-Gate,
kein `sicht.sh`; 0 Code-/Asset-Aenderungen, Issue #29 bleibt OPEN.

## Ursache (ein Satz)

Der braune Schatten kommt nicht aus den deckenden RGB-Werten der HD-Textur (die
Schattenflaeche ist laut `reports/konform/issue29/BEFUND.md` 20768/20768 `alpha == 0`,
RGB `(83,43,43)`), sondern aus dem `alpha == 0`-Zweig von Step 2.6 in
`scummvm/fork/engines/scumm/gfx.cpp:5232-5361`: er schreibt weder die Textur-RGB noch
Palettenindex 4 opak, sondern dunkelt entweder den HD-Hintergrund per ShadowBlend ab
(`gfx.cpp:5279-5318`) oder laesst den in Step 2 komponierten 8-Bit-Schatten stehen
(`gfx.cpp:5343-5355`), waehrend der 8-Bit-Pfad die Indizes `< 8` ueber
`_shadowTable[(pcolor << 8) + *dst]` auf den Hintergrund remappt.

## Belegstellen im Fork (nur gelesen)

- **HD-Textur-Alpha bleibt erhalten:** `scummvm/fork/engines/scumm/hd_costume_manager.cpp:153-181`
  (RGBA wird byteweise uebernommen; die Border-Farben-Heuristik mit `alpha=0` laeuft nur
  fuer PNGs ohne Alpha, `:196-198`). Die `alpha == 0`-Region erreicht Step 2.6 als
  `pix` mit Alpha 0.
- **Der HD-Pfad schreibt bei Alpha 0 keine Texturfarbe:**
  `scummvm/fork/engines/scumm/gfx.cpp:5232-5361` (`else` zu `alpha > 0`). Deckende/teilalpha
  Punkte werden erst ab `gfx.cpp:5201` (`if (alpha == 255)`) bzw. `:5212` (`else if (alpha > 0)`)
  aus `pix` geschrieben; der Alpha-0-Zweig liest nur 8-Bit-/Hintergrundpixel.
- **8-Bit-Schatten ist eine Hintergrund-Abdunklung, kein Index-4-Braun:**
  `scummvm/fork/engines/scumm/base-costume.cpp:348-370`, fuer COMI `pcolor < 8`:
  `pcolor = (pcolor << 8) + *dst; pcolor = _shadowTable[pcolor];` (`:364-370`).
  Die Uebergabe des Schattentabellen-/Modus-Pfads steht in
  `scummvm/fork/engines/scumm/actor.cpp:2653-2655` (`bcr->_shadowMode = _shadowMode;`,
  `bcr->_shadowTable = _vm->_shadowPalette;`) und
  `scummvm/fork/engines/scumm/akos.cpp:535-537` (`_shadowMode = 3` bei `_xmap` und
  `shadowMask & AKC_ExtendWordBit`). Fuer Raum 44/costume 0002 nennt
  `gfx.cpp:4733-4735` selbst `_shadowMode == 3` (`Raum 44: akos=2, die Spielfigur`).
- **Step 2 legt diesen 8-Bit-Schatten in den HD-Komposit:** `gfx.cpp:3203` wertet
  `curPix != cleanRow[sx]` als Vordergrund; `gfx.cpp:3282` schreibt `palFg[curPix]`
  (Palette, nicht HD-Textur) 4x4-erweitert in `_hdComposite`. Genau dieses Pixel bleibt
  im Alpha-0-Zweig stehen, wenn der ShadowBlend nicht greift (`gfx.cpp:5354-5356`,
  `spyA0Keep++`).
- **ShadowBlend im Alpha-0-Zweig:** `gfx.cpp:5279-5288` verlangt
  `havePair && _shadowPalette && maskY >= shadowMinY && curP != cleanP` und findet die
  Stufe nur ueber die exakte Gleichheit `_shadowPalette[(lvl << 8) + cleanP] == curP`.
  Trifft sie, wird der HD-Hintergrund mit dem aus `_currentPalette[curP/cleanP]`
  berechneten Abdunklungsfaktor `sa` multipliziert (`gfx.cpp:5290-5312`;
  `dstRow[ox] = bgPix * (255 - sa) / 255`), nicht der Textur-Braunwert geschrieben.
  `maskY >= shadowMinY` ist bei Raum 44 fuer die Schattenflaeche erfuellt
  (`gfx.cpp:4890-4895`: 16 Achtbitpunkte ueber der Fusslinie, Schatten beginnt 8
  Punkte davor).
- **Welche Bedingung den 8-Bit-Rueckfall stehen laesst und welcher Schalter sie steuert:**
  Greift ShadowBlend nicht (`shadowLevel < 0` oder `sa == 0` oder kein `havePair`) und ist
  `foregroundBelow == true`, laeuft der Zweig in `!layerModel` nach `gfx.cpp:5343-5355`
  (`else { spyA0Keep++; }`); der 8-Bit-Schatten aus Step 2 bleibt sichtbar. Der bestehende
  Schalter dafuer ist `HD_NO_SHADOWBLEND` = Bit 49 `kHdDbgNoShadowBlend`
  (`gfx.cpp:180`, Tabelle `:234`, gelesen in `:2519`), der in `gfx.cpp:5279` den
  ShadowBlend-Zweig komplett ueberspringt. `HD_NO_A0RESTORE` = Bit 46
  (`gfx.cpp:177`, `:231`, `:2516`) ueberspringt sogar den ganzen Alpha-0-Block
  (`gfx.cpp:5237`) und laesst damit ebenfalls 8 Bit stehen. Der Migrationsschalter
  `HD_LAYER_MODEL` = Bit 52 (`gfx.cpp:183`, `:237`, `:2506-2512`) setzt
  `keinShadowBlend=false`, `keinA0Restore=false`, `ringAn=true` und ersetzt die alten
  Alpha-Sonderfaelle durch `hdLayerAlpha`; er schaltet den ShadowBlend also ein, nicht aus.
  `_shadowMode == 1` wird als eigener Schatten (`istSchatten`, `gfx.cpp:4735`) behandelt,
  `_shadowMode == 3` (Raum 44) nicht – daher laeuft fuer die Spielfigur der Alpha-0-Zweig.

## Bewertung: Index 4 opak oder woanders?

- **Nein, der HD-Pfad zeichnet die 8-Bit-Vorlage/Index 4 nicht opak im Alpha-0-Bereich.**
  Bei `alpha == 0` wird `pix` weder in `dstRow` geschrieben noch in RGB zerlegt
  (`gfx.cpp:5232-5361`). Der einzige Index-4-Braunpfad fuer `_shadowMode == 3` ist der
  `alpha == 255`-Brown-Skip (`gfx.cpp:5183-5199`), der nach `BEFUND.md` gerade nicht auf
  der Alpha-0-Schattenflaeche liegt (dort 0 deckende Pixel). Die 8-Bit-Vorlage selbst
  wird im Original an der Schattenflaeche nicht transparent gezeichnet, sondern per
  `_shadowTable` auf den Hintergrund abgebildet (`base-costume.cpp:364-370`).
- **Das Braun kann aus zwei Quellen im Alpha-0-Zweig stammen:** (a) aus dem per
  ShadowBlend abgedunkelten HD-Hintergrund (`gfx.cpp:5290-5312`), wenn der Boden dort
  braun ist; (b) aus dem stehen gelassenen 8-Bit-Schattenpixel (`gfx.cpp:5355`), das
  Step 2 aus der 8-Bit-Palette (`gfx.cpp:3282`) geschrieben hat und das je nach
  Schattenpalette ebenfalls auf einen braunen Palettenindex fallen kann.
- **Fehlende Messung (nicht geraten):** Der vorliegende Raum-44-Lauf
  (`reports/konform/issue29/run_current/hd_state.log`, F=0) meldet nur
  `step2.6 costumes: ... schatten=7560`, aber keine `ALPHASPY`-Zeile, weil
  `HD_ALPHA_SPY` nicht gesetzt war. Ohne Aufteilung in `a0schatten` (ShadowBlend,
  `gfx.cpp:5315`) gegen `a0keep8` (8-Bit-Rest, `gfx.cpp:5355`) und ohne A/B mit
  `HD_NO_SHADOWBLEND=1` laesst sich aus dem Code allein nicht sagen, welcher der beiden
  Anteile die 1337 Braunpixel (gegen 8-Bit 1003, Luma 154,31/154,30) traegt.

## Fixvorschlag (1–3 Zeilen, kein neuer `getenv`)

In `gfx.cpp:5279-5319` den Fall `shadowLevel < 0` (bzw. `sa == 0`) fuer
`a->_shadowMode == 3 && maskY >= shadowMinY && foregroundBelow` nicht in
`spyA0Keep` (`:5355`) laufen lassen, sondern den HD-Hintergrund mit dem aus dem
8-Bit-Paar `curP`/`cleanP` berechneten Luma-Verhaeltnis abdunkeln (oder mindestens den
HD-Hintergrund wiederherstellen); das ersetzt den 8-Bit-Rueckfall an der
Alpha-0-Schattenflaeche. Kein neuer Schalter notwendig – hinter dem bestehenden
`HD_LAYER_MODEL` (Bit 52, `gfx.cpp:2506-2520`) ausrollen bzw. als Ersatz fuer die alten
Alpha-0-Sonderfaelle. Naechster Beleg: Build + frischer Sichtlauf Raum 44 mit
`HD_ALPHA_SPY=1` und `HD_NO_SHADOWBLEND=1` als A/B; zu pruefen sind `a0keep8` (soll
gegen 0 gehen), Braunpixel/Luma im Fenster `520,520,240,180` und `step26_shadow`.

## Score-Zeile

`COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
(`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`,
Lauf 2026-12-19T06:43:29Z).

Rolle coder: 0 Codeaenderungen, 0 Asset-Aenderungen, Issue #29 bleibt OPEN.
