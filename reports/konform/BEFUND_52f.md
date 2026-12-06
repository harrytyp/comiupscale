# BEFUND 52f – echtes Inventar-Oeffnen zeichnen, Lade-Phantom bleibt unterdrueckt

Status: **Geruest; Messung laeuft. Urteil wird nach dem Lauf ergaenzt.**

- Lane: `/opt/data/worktrees/comi-b`, Branch `fix/lane-b52f`
- Basis: `origin/main` = `306d00e2`
- Savegame: `reports/konform/issue47/savegame/comi.s14` (Raum 14)
- Laufskript: `reports/konform/issue52f/run_52f.sh`
- Auswertung: `reports/konform/issue52f/analyze_52f.py`

## Kandidaten-Signal

Nicht die Pixelzaehlung, sondern der **echte 8-Bit-Blast-Eintrag 114**:
Beim Lade-Phantom liegt Objekt 114 nur in `_objs` (Pixelzaehlung), aber nicht in
der Blast-Queue; beim echten Oeffnen per Taste `i` liegt 114 in der Blast-Queue
und nicht mehr in `_objs`. Das Signal wird in `gfx.cpp` (Schritt 2.5b) geloggt
als `INVBOARD signal obj114 blastIdx=... surf=... deferred=...`.

## Codestelle

`scummvm/fork/engines/scumm/gfx.cpp`: `hdInvBoardDeferred` wird nicht mehr in
der `_objs`-Pixelzaehlung gesetzt, sondern im Blast-Loop beim Eintrag 114
(HD-Oberflaeche und Position werden dort ebenfalls gesetzt).

## Zahlen

```
python3 reports/konform/issue52f/analyze_52f.py \
  reports/konform/issue52f/run/hd_state.log
```

```
abschnitt, brett_zeilen, davon_mit_blast, davon_ohne_blast
...
```

## Urteil

Wird nach der Messung ausgefuellt.
