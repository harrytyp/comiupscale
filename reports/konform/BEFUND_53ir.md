# BEFUND 53ir – Inventarbrett sichtbar, aber ohne Gegenstaende (Raum 14/15)

Status: **Ursache belegt und mit einer Bedingung behoben.** Brett und Items
werden im HD-Komposit getrennt gezeichnet; bei Kamerastart `xstart >= 640`
verfehlt die Object-Pfad-Pruefung das Brett, der Blast-Eintrag 114 belegt aber
den offenen Zustand. Das Item-Gate verwarf dann alle Items, waehrend das Brett
in 2.6c weiter gezeichnet wurde.

## Reproduktion

- Lane `/opt/data/worktrees/comi-b`, Branch `fix/lane-b53ir`, Basis `79e7259e`.
- Spielstand 99 (`HD_LOAD_SLOT=99`), Brett per **Rechtsklick** `rclick 320 2`
  geoeffnet (Melderpfad), Slot 99 hat 4 Inventarobjekte (120/231/118/124).
- Laufskripte: `reports/konform/issue53/ir/run_53ir_spots.sh` (4 Stellen) und
  `run_53ir_spot15.sh before|after` (je eine rechte Stelle pro Raum).
- Die drei Melderstellen sind nicht als eigene Objekte geloggt; der
  gemeinsame, messbare Ausloeser ist die Kameraposition. Die rechte Raumseite
  (Ego weit rechts) liefert `xstart >= 640`, dort fehlen die Items; links/mitte
  (`xstart < 640`) sind sie da.

## Zahlen (dieselbe Messung, `summary.txt` der Laeufe)

`itemBlast` = Zahl der `INV-BLAST ... art=inv`-Item-Blitze (ohne obj114) im
Fenster zwischen Dump vor und nach dem Oeffnen; `overlay` = Frames mit
`INVBOARD overlay deferred=1` (Brett gezeichnet); `d26d` = geloggte
`step2.6d`-Zeilen (Item-Redraw nach dem Brett).

VORHER (Binaerstand `79e7259e`), `run_53ir_spots`:

| Stelle | Ego | xstart | overlay | invActive | itemBlast | d26d |
|---|---|---|---|---|---|---|
| Raum 14 plaque | 520,430 | 199 | 30 | 30 | 120 | 1 |
| Raum 14 mitte | 300,400 | 197 | 26 | 26 | 104 | 1 |
| Raum 15 schild | 860,400 | 548 | 33 | 33 | 132 | 1 |
| Raum 15 ost | 1100,400 | **780** | **74** | **0** | **0** | **0** |

VORHER/NACHHER am selben Ort (`run_53ir_spot15.sh`, je 4 Items):

| Raum | Stelle | xstart | overlay vor/nach | invActive vor/nach | itemBlast vor/nach | d26d vor/nach |
|---|---|---|---|---|---|---|
| 14 | 1000,400 | 673 | 73 / 66 | 0 / 1 | **0 / 264** | **0 / 2** |
| 15 | 1100,400 | 780 | 71 / 59 | 0 / **0** | **0 / 236** | **0 / 2** |

In Raum 15 bleibt `invActive=0` auch nach dem Fix; die Items erscheinen
trotzdem, weil das Gate jetzt den Blast-Beleg nutzt. Genau das trennt Ursache
(Item-Gate) von der weiterhin bestehenden Erkennungsschwaeche.

Pixelbeleg (`spot_before/dumps/h00190.ppm` gegen
`spot_after/dumps/h00182.ppm`, HD-Dump 1280x960, Item-Kaesten
`x=200/380/560/740, y=360, 160x112`):

| Messung | VORHER | NACHHER |
|---|---|---|
| paarweiser Item-Abstand `mean_abs` | 9.19 | 36.34 |
| Item-Kaesten VORHER/NACHHER `>40`: | – | 18807/71680 = **26.2 %** |
| Item gegen Brettstreifen darueber `mean_abs` (4 Kaesten) | 10.7 / 11.5 / 7.4 / 6.8 | 23.1 / 39.6 / 23.6 / 14.6 |

VORHER sind die vier Item-Kaesten untereinander fast gleich (9.19, Leer-Slot-
Niveau): dort steht nur Brettfarbe. NACHHER unterscheiden sie sich klar
(36.34). Raum 14 und 15 liefern dieselben Item-Werte, weil Brett und Items
bildschirmfest sind.

Bild: `reports/konform/issue53/ir/BILD_53ir_vorher_nachher.png`
(NEAREST 2x, Item-Zeile, VORHER/NACHHER beschriftet).

## Codestelle (Lane-Baum)

- Item-Gate: `scummvm/fork/engines/scumm/gfx.cpp:3843`
  `if (inventar && !hdInventoryActiveThisFrame && !hdInvBoardInBlast)`.
  Vorher stand dort nur `!hdInventoryActiveThisFrame`; damit wurden obj114 und
  alle Items in 2.5b per `continue` verworfen (`step25b_skipped`).
- `hdInventoryActiveThisFrame` setzt nur der Object-Pfad bei obj114
  (`gfx.cpp:3398-3401`, `gfx.cpp:3428-3445`) und verlangt
  `visiblePixels > sw*sh/4`.
- `sw`/`visiblePixels`: `gfx.cpp:3352`/`3354-3372`. `visX` ist
  `MIN(visW, MAX(0, vs->w - sdX))` (`gfx.cpp:2368`); in Raum 14/15 ist
  `vs->w = 640` (`hdgeom ... vs=640x480`). Bei `sdX = xstart >= 640` wird
  `visX = 0`, `sw = 0`, `visiblePixels = 0`, `invActive = 0` – obwohl das
  Brett in der Blast-Queue liegt.
- Blast-Beleg: `obj_nr == 114` setzt `hdInvBoardInBlast = true` und
  `hdInvBoardDeferred = true` (`gfx.cpp:3793-3815`). Das Brett wird in
  `2.6c` deckend gezeichnet (`gfx.cpp:5020`), die Items fehlten aber, weil
  `hdInvItemDraws` leer blieb (Merken erst nach dem Gate,
  `gfx.cpp:3932`).
- `hdInvBoardInBlast` ist bereits seit #52f der Beleg fuer "8-Bit-Brett in
  diesem Bild wirklich gezeichnet" (echte Oeffnung, kein Lade-Phantom). Die
  zusaetzliche Erlaubnis im Item-Gate nutzt genau diesen vorhandenen Beleg,
  keine neue Erkennung.

## Fix

Eine Bedingung: `&& !hdInvBoardInBlast` im Item-Gate. Reihenfolge, Brett-Gate
(#52/#52f) und 2.6c/2.6d bleiben unveraendert. Build ueber `build-lane.sh`
rc=0. Keine Assets, kein Produktionspack.

## Grenzen

- `invActive` bleibt bei `xstart >= 640` falsch; das ist eine eigene
  Erkennungsschwaeche (`visX`), die hier bewusst nicht umgebaut wird. Der
  Fix behebt nur die Item-Zeichnung.
- Je Raum eine rechte Stelle vor/nach; die linken/mittleren Kontrollstellen
  stammen aus dem VORHER-Lauf. Dumps/Logs sind nicht committet, nur Text und
  das Vergleichsbild.
