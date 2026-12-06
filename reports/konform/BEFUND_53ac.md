# BEFUND Issue #53ac: Raum 22 – Inventar offen, HD-Brett sichtbar?

Lane `comi-b`, Branch `fix/lane-b53ac`, Basis `origin/main` = `5d5f62be`.
Messung mit dem vorhandenen Lane-Build (`HD_TRACE_INVBOARD=1`, `HD_LOAD_SLOT=99`,
`HD_DUMP_SEQ=1`, `HD_DUMP_REF=1`, Xvfb `:99`, ein ScummVM-Prozess).
Kein Umbau des Zeichenwegs; statisch geprueft, dann gemessen.

## Frage

Ist das Inventarbrett in Raum 22 mit dem gemergten Stand (`5d5f62be`) messbar
sichtbar (`vis > need`, `invActive=1`, `INVBOARD overlay deferred=1`) und werden
die Items im Brett gezeichnet? Antwort in Form 1, 2 oder 3 laut Auftrag.

## Statischer Stand (gegengeprueft)

- Heilung nimmt das offene Brett immer aus (`gfx.cpp` um 2144, Gate `invBoardOpen`).
- Deferred Brett nur bei Blast-Treffer `obj114` (`gfx.cpp:3786`, Auswertung `:4980`).
- Items werden nach dem verzoegerten Brett neu gezeichnet (`gfx.cpp:5011ff`).

## Lauf

`reports/konform/issue53/ac/run_ac.sh`: Slot 99 laden, Brett in Raum 14
schliessen, `room 22`, dann `key i` und `rclick 320 2` messen. Belege unter
`reports/konform/issue53/ac/`.

## Messung

_(wird nach dem Lauf ergaenzt)_

## Urteil

_(wird nach dem Lauf ergaenzt)_
