# Issue #29 Teil 6: Alpha-0-Schattenpfad (shadowMode 3)

Datum: 2026-12-19
Branch: `fix29-a0schatten`
Rolle: coder (kein Build, kein Sichtlauf, kein `getenv`-Schalter)

## Ziel und Umsetzung

Im `HD_LAYER_MODEL`-Pfad (`layerModel`, gesetzt aus `actorFlags.layerModel`
ueber `hdLayerModelOn()`, `gfx.cpp:2506-2512`) soll die Alpha-0-Schattenflaeche
einer Figur mit `_shadowMode == 3` den HD-Hintergrund abdunkeln, statt den
8-Bit-Vordergrund stehen zu lassen.

Geaendert: `scummvm/fork/engines/scumm/gfx.cpp:5279-5342`.

- Neue Bedingung `a0Schatten` (`gfx.cpp:5286-5287`):
  `layerModel && a->_shadowMode == 3 && maskY >= shadowMinY && foregroundBelow`.
  `foregroundBelow` ist an dieser Stelle bereits um den eigenen Ring-Rest
  bereinigt (`gfx.cpp:5262-5266`); die Pruefung trifft also nur die
  Alpha-0-Flaeche mit tatsaechlich darunterliegendem 8-Bit-Vordergrund.
- **Vorher:** Der ShadowBlend-Zweig (`gfx.cpp:5288-5331`) lief nur, wenn die
  exakte Schattentabellenstufe gefunden wurde
  (`_shadowPalette[(lvl << 8) + cleanP] == curP`, `shadowLevel >= 0`).
  Bei `shadowLevel < 0` oder `sa == 0` fiel der Punkt in den
  `else if (layerModel)`-Zweig (`gfx.cpp:5342-5361`) bzw. ohne Layer-Modell in
  `spyA0Keep` (`gfx.cpp:5372-5374`) und liess den 8-Bit-Vordergrund stehen.
- **Jetzt:** Bei `a0Schatten` wird der ShadowBlend-Zweig auch ohne exakte
  Tabellenstufe betreten (`gfx.cpp:5298`, Besitzer-Guard `:5290` um
  `a0Schatten` erweitert). Der Abdunklungswert `sa` kommt wie bisher aus dem
  Luma-Verhaeltnis des 8-Bit-Paares `curP`/`cleanP`
  (`gfx.cpp:5299-5304`:
  `sl = 3*sc[0] + 6*sc[1] + sc[2]`, `cl = 3*cc[0] + 6*cc[1] + cc[2]`,
  `sa = (cl - sl) * 255 / cl`). Mit diesem `sa` wird der HD-Hintergrund
  `bgPix * (255 - sa) / 255` geschrieben (`gfx.cpp:5310-5324`), und zwar
  `spyA0Shadow++` sowie `step26_shadow++`.
- **Rueckfall bei `sa == 0`:** `gfx.cpp:5333-5342` stellt fuer `a0Schatten`
  den HD-Hintergrund wieder her (`spyA0Bg++`), statt den 8-Bit-Rest stehen zu
  lassen. `spyA0Keep` wird auf diesem Pfad nicht mehr erreicht.
- **Gate:** `a0Schatten` enthaelt `layerModel`. Ohne `HD_LAYER_MODEL` ist
  `a0Schatten` immer false; die Bedingungserweiterungen am ShadowBlend-Guard
  und am Rueckfall-Zweig greifen dann nicht. Es gibt keinen neuen Schalter und
  keinen neuen `getenv`-Namen (`grep -c getenv scummvm/fork/engines/scumm/gfx.cpp`
  vorher 21, nachher 21).

## Aenderungsumfang

- `scummvm/fork/engines/scumm/gfx.cpp` (nur dieser Codeblock)
- `reports/konform/issue29/A0SCHATTEN.md` (dieser Bericht)

Die bereits vor Beginn vorhandene fremde Aenderung an
`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat` bleibt unberuehrt und ist
nicht Teil dieses Commits. `git diff --check` rc 0.

## Pruefzeilen fuer die Build-Lane

Ausgangswerte aus `reports/konform/issue29/MESSUNG_AB.md` (vor diesem Fix,
Default mit `HD_ALPHA_SPY=1`): `a0keep8=605`, `a0schatten=7375`,
`step26_shadow=7560`, HD-Braunpixel 1337, Luma 154,31; mit
`HD_NO_SHADOWBLEND=1`: `a0keep8=5600`, `a0schatten=0`, `step26_shadow=180`,
HD-Braunpixel 1325, Luma 154,92.

1. Build:
   `make -j1` -> rc 0 (Build-Wrapper der Lane).
2. Regression:
   `harness/regress.py` -> Exit 0.
3. Frischer Sichtlauf Raum 44 mit Alpha-Spy:
   `SICHT_OUT="$PWD/reports/sicht/29-a0schatten" HD_ALPHA_SPY=1 bash /opt/data/projects/comi-hd/autopilot/sicht.sh 29 44 0`
   - optional A/B: zusaetzlich `HD_NO_SHADOWBLEND=1`
   - `ausrichtung.txt` beginnt mit `sicher`
   - `meta.json:room` = 44
   - `HD_ALPHA_SPY`-Zeile: `a0keep8` = 0 (vorher 605; Wert im Bericht nennen)
   - `step26_shadow` je Lauf (Default und optional A/B) im Bericht nennen
   - Braunpixel und Luma im Fenster `520,520,240,180` je Lauf im Bericht nennen
4. Vision-Gate ist bis 2026-12-21 `RATE_LIMITED` (Exit 2), nicht wiederholen;
   Abnahme ueber Zahlen und Sichtpaar. Issue #29 bleibt OFFEN.

Messwerte nach Build/Sichtlauf hier eintragen:

| Lauf | a0schatten | a0keep8 | step26_shadow | HD braun (px) | Luma HD / 8-Bit |
|---|---:|---:|---:|---:|---:|
| `29-a0schatten` Default | offen (Builder) | offen (soll 0) | offen | offen | offen |
| `29-a0schatten` `HD_NO_SHADOWBLEND=1` | offen | offen | offen | offen | offen |

Status: Code und Bericht committet; Build-/Sichtpruefung durch die Build-Lane
steht aus (Rolle coder: kein Build, kein Sichtlauf).
