# BEFUND 53af – HD-Inventarbrett vor Vordergrundobjekten (Raum 14/15)

Status: **in Arbeit** (Ausgangsstand, noch keine Messung).

- Lane: `/opt/data/worktrees/comi-c`, Branch `fix/lane-c53af`
- Basis: `origin/main` = `8448a512`
- Ziel: HD-Brett soll Vordergrundobjekte (Schild Raum 14, Pirat Raum 15) nicht
  mehr zudecken, ohne #37 (Brett deckt Raumhintergrund) und #52f (Ladefall Slot
  14 unterdrueckt) zu brechen.

## Ausgangsstand (Codestellen auf 8448a512)

- `scummvm/fork/engines/scumm/gfx.cpp:5006-5013` – Kommentar Issue #37: das
  HD-Brett wird bewusst NACH Raumobjekten, Kostuemen und 8-Bit-UI gezeichnet.
- `gfx.cpp:5014` – `if (hdInvBoardDeferred && hdInvBoardSurf && hdInvBoardInBlast)`
  Brett-Komposit, Alpha >= 128 schreibt deckend in `_hdComposite`.
- `gfx.cpp:3441`, `:3793-3821` – #52f-Signal (Blast-Eintrag 114), unangetastet.
- `gfx.cpp:2489-2760` – Schritt 2, `hdFg8Map[...]` bei `:2757` gesetzt
  (1 = Vordergrund gegen saubere Vorlage); danach im Brett-Block noch verfuegbar.

## Messung

Folgt.
