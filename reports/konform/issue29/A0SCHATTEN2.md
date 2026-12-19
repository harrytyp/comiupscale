# Issue #29 Teil 7: restliche a0keep8-Pixel unter HD_LAYER_MODEL

Datum: 2026-12-19
Branch: `fix29-a0schatten`
Basis: `85c50961` auf `origin/main` `b9e22e12` (bereits auf `origin/main`, kein Nachziehen noetig)
Rolle: coder (kein Build, kein Sichtlauf, kein `getenv`-Schalter)

## Ziel

Im `HD_LAYER_MODEL`-Pfad (`layerModel`, `HD_LAYER_MODEL=1` bzw. Bit 52) sollen
auch die restlichen 533 Alpha-0-Schattenpixel den HD-Hintergrund abdunkeln
statt als 8-Bit-Vordergrund stehen zu bleiben. Ohne `HD_LAYER_MODEL` darf sich
nichts aendern.

## Ursache (Datei:Zeile)

- Gemessen wurde mit `HD_LAYER_MODEL=1` fuer `ai=1 akos=2 cel=22`:
  `a0schatten=7447`, `a0keep8=533`, `a0bg=21640`; `a0=29620`.
- Die verbleibenden 533 Punkte laufen in den `else if (layerModel)`-Zweig
  (`gfx.cpp:5348-5360`) und dort in `spyA0Keep++` (`gfx.cpp:5352`).
  Dort bleibt der 8-Bit-Vordergrund stehen, weil `maske8 = 255` ist
  (`curP != cleanP`, also `foregroundBelow == true`) und `besitzer != ai`
  (die grobe Akteurskarte kennt dort den Besitzer nicht bzw. einen anderen).
- Warum griff `a0Schatten` dort nicht? Die Bedingung in `gfx.cpp:5286-5287`
  verlangte zusaetzlich `maskY >= shadowMinY`. `shadowMinY` wird aus der
  Fusslinie berechnet (`gfx.cpp:4895`: `(drawY - 16) * hdH / visH`) und deckt
  nur den Bodenschatten unter den Fuessen ab. Bei `ai=1` liegt `drawY=300`,
  `shadowMinY=1136`; die HD-Textur beginnt aber bei `blitY=576`. Die 533
  Punkte liegen oberhalb von `shadowMinY`, erfuellen also `foregroundBelow`
  und `_shadowMode == 3`, aber nicht `maskY >= shadowMinY`. Damit war
  `a0Schatten == false`, der ShadowBlend-Guard (`gfx.cpp:5294-5296`) scheiterte
  zusaetzlich an seinem eigenen `maskY >= shadowMinY`, und der Punkt fiel in
  den Layer-Zweig mit `spyA0Keep`.
- `shadowLevel`, `sa` und `curP/cleanP` sind nicht die Ursache: Sobald der
  Zweig betreten wird, behandelt `shadowLevel < 0 || sa == 0` bereits den
  Rueckfall (`gfx.cpp:5304`, `5339-5347`). Nur die Hoehenbedingung verhinderte
  den Eintritt.

## Aenderung (kleinste Stelle, eine Funktion)

`scummvm/fork/engines/scumm/gfx.cpp:5286-5296`, nur im Block `renderHDComposite`
(Schritt 2.6, Alpha-0-Zweig):

1. `a0Schatten` (`gfx.cpp:5292-5293`) ist jetzt
   `layerModel && a->_shadowMode == 3 && foregroundBelow`, ohne
   `maskY >= shadowMinY`.
2. Der ShadowBlend-Guard (`gfx.cpp:5295`) verwendet
   `(maskY >= shadowMinY || a0Schatten)`, damit die oberhalb der Fusslinie
   liegenden `a0Schatten`-Punkte in denselben Abdunklungs-/Rueckfallpfad
   laufen.

Wirkung: Diese Punkte werden mit dem Luma-Verhaeltnis `curP/cleanP`
abgedunkelt (`spyA0Shadow++`, `shadowApplied`) oder bei `sa == 0` als
HD-Hintergrund wiederhergestellt (`else if (a0Schatten)`, `spyA0Bg++`), statt
in `spyA0Keep++` zu enden. `spyA0Keep` im Layer-Zweig wird fuer
`shadowMode 3` nicht mehr erreicht.

Gate: `a0Schatten` enthaelt weiter `layerModel`; ohne `HD_LAYER_MODEL` ist es
immer false und `maskY >= shadowMinY || a0Schatten` ist identisch zu vorher.
Kein neuer Schalter, kein neuer `getenv`-Name.

## Aenderungsumfang

- `scummvm/fork/engines/scumm/gfx.cpp` (nur dieser Block, +8/-2)
- `reports/konform/issue29/A0SCHATTEN2.md` (dieser Bericht)

Die vorhandene fremde Aenderung an
`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat` bleibt unberuehrt und ist
nicht Teil des Commits. `git diff --check` rc 0;
`grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = 21 (vorher 21).

## Pruefzeilen fuer die Build-Lane

1. Build: `make -j1` (Build-Wrapper der Lane) -> rc 0.
2. Regression: `harness/regress.py` -> Exit 0.
3. Frischer Sichtlauf Raum 44 mit Layer-Modell und Alpha-Spy:
   `SICHT_OUT="$PWD/reports/sicht/29-a0keep8" HD_ALPHA_SPY=1 HD_LAYER_MODEL=1 bash /opt/data/projects/comi-hd/autopilot/sicht.sh 29 44 0`
   - `ausrichtung.txt` beginnt mit `sicher`, `meta.json` nennt Raum 44,
     `seq/` vor dem Commit loeschen, `8bit.png`, `hd.png`, `diff.png`,
     `ausrichtung.txt`, `messung.txt`, `meta.json` committen.
   - `ALPHASPY` `ai=1 akos=2 cel=22`: `a0keep8=0` (vorher 533),
     `a0schatten > 0` (vorher 7447).
4. Default-Lauf ohne `HD_LAYER_MODEL` (`HD_ALPHA_SPY=1`): unveraendert
   `a0keep8=605`, `hd.png` bytegleich zur Ausgangslage.
5. Vision-Gate (bis 2026-12-21T10:30Z `RATE_LIMITED`, Exit 2 ist gueltig und
   keine Abnahme):
   `/opt/data/local/comi-hd-repo/venv/bin/python3 harness/vision_gate.py gate --issue 29 --raum 44 --fenster 520,520,240,180 --frage "Ist unter der Figur im rechten HD-Bild der Schatten als abgedunkelter, durchscheinender HD-Hintergrund sichtbar, ohne den Braunton des 8-Bit-Rests?"`
6. Issue #29 bleibt OFFEN.

Status: Code und Bericht committet; Build-/Sichtpruefung durch die Build-Lane
steht aus (Rolle coder: kein Build, kein Sichtlauf).
