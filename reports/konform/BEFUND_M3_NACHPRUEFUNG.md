# Nachpruefung M3: bereits auf origin/main gemergt

Stand 19.12.2026. Lane `m3-layer` wurde beim Start auf `origin/main`
`df247c31` nachgezogen. Etappe 3 ist dort bereits vollstaendig enthalten,
Commit `4bb67572` (`M3: Reihenfolge aus Layer-IDs hinter HD_LAYER_MODEL`),
samt Beleg `reports/konform/BEFUND_M3.md`. Keine Code-Aenderung in diesem
Lauf.

## Geprueft am nachgezogenen Stand `df247c31`

- `HD_LAYER_MODEL` existiert (`gfx.cpp:237`, Bit 52), Default aus.
- Layer-IDs 0 `CLEAN_BG`, 10 `SZENE_8BIT`, 20 `AKTEURE`, 30 `HD_OBJEKTE`,
  40 `UI`, 50 `CURSOR`, 60 `SCHRIFT` als `HdLayerId` vorhanden
  (`gfx.cpp:302`).
- Reihenfolge an einer Stelle aus der Layer-ID abgeleitet:
  `hdLayerUiOverHd()` (`gfx.cpp:320`, UI 40 ueber HD_OBJEKTE 30), auch
  `gfx_gui.cpp` fragt nur diese Ableitung.
- `HD_EBENEN_FIX` und `HD_GUI_OVER_HD` kommen in `scummvm/` nicht mehr
  vor (0 Treffer); nur noch in `docs/` als Papiermodell erwaehnt.
- `getenv`-Zeilen in `gfx.cpp`: 21 (Stand nach M4/M5, nicht 32).
- `HD_LAYER_MODEL` bleibt aus; ohne das Bit gilt der alte Weg.

## Offen fuer den Builder

Keine Sicht- oder Buildlaeufe in diesem Coder-Lauf. Der uncommittete
fremde Stand `scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat` wurde
nicht angefasst; untracked `opencode.json` und `run/` bleiben unversioniert.
