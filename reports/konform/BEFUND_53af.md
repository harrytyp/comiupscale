# BEFUND 53af – HD-Inventarbrett vor Vordergrundobjekten (Raum 14/15)

Status: **gemessen; kein belegbarer Z-Ordnungs-Fix, Code unveraendert.** Das
8-Bit-Original zeichnet das Brett ebenfalls nach Raumobjekten und Akteuren; eine
Umstellung der HD-Reihenfolge wuerde von der Vorlage abweichen.

- Lane: `/opt/data/worktrees/comi-c`, Branch `fix/lane-c53af`
- Basis: `origin/main` = `8448a512`
- Build: bestehendes `scummvm/fork/build-x11`, nicht neu gebaut (kein Code geaendert)
- Laeufe: `reports/konform/issue53/af/run_before2.sh` (Raum 14) und
  `run_before15.sh` (Raum 15), Slot 99, Inventar per Taste `i`, HD/8-Bit-Paare
  aus demselben Frame (`HD_CAPTURE_INV=1 HD_DUMP_SEQ=1 HD_DUMP_REF=1`)
- Rohzahlen: `reports/konform/issue53/af/analyse_53af.txt`, Bilder/Logs daneben

## Ausgangsstand (Codestellen auf 8448a512)

- `gfx.cpp:5006-5013` – Issue #37: HD-Brett bewusst NACH Raumobjekten,
  Kostuemen und 8-Bit-UI.
- `gfx.cpp:5014` – `if (hdInvBoardDeferred && hdInvBoardSurf && hdInvBoardInBlast)`
  Brett-Komposit, Alpha >= 128 schreibt deckend in `_hdComposite`.
- `gfx.cpp:3441`, `:3793-3821` – #52f-Signal (Blast-Eintrag 114), unangetastet.
- `gfx.cpp:2489-2760` – Schritt 2, `hdFg8Map` bei `:2757` (1 = Vordergrund
  gegen die saubere Vorlage).

## 8-Bit-Zeichenreihenfolge (Code, nicht geraten)

`scumm.cpp:4134-4151`: `scummLoop_handleDrawing()` (redrawBGAreas ->
`drawRoomObjects`) -> `scummLoop_handleActors()` (`processActors`) ->
`drawDirtyScreenParts()`. In `gfx.cpp:650-678` ruft
`ScummEngine_v6::drawDirtyScreenParts()` zuerst `drawBlastObjects()` (dort liegt
das Inventarbrett obj114) und danach `processUpperActors()` und
`drawBlastTexts()`. Also gilt im Original:

```
Raumobjekte < Akteure < Inventarbrett (Blast) < Upper-Actors/Blast-Texte
```

Raumobjekte und normale Akteure liegen damit im 8-Bit-Original **unter** dem
Brett. Nur `_layer < 0` (Upper-Actors) und Blast-Texte liegen darueber.

## Messung Raum 14 (`before`, pre=69/F208, open=84/F253)

Kamera `xstart=262`, 8-Bit-Fenster 378 Spalten. `same` = Pixel mit
Kanalabstand <= 40 zwischen geschlossen und offen, `chg` = > 40.

```
plaque383  (250,376,48x40) same=  6.3% chg= 93.7% mean_abs=83.49
statue376  (  0,264,86x160) same= 51.9% chg= 48.1% mean_abs=27.44
```

`plaque383` (`fortbase-elaine-plaque`, HD-Objekt vorhanden) wird beim Oeffnen
im 8-Bit-Bild zu 93,7 % ersetzt: das Brett liegt auch im Original davor. Der
Rest von `statue376` ist der Anteil ausserhalb der Brettgrafik.

## Messung Raum 15 (`before15`, pre=67/F202, open=83/F250)

Kamera `xstart=264`, 8-Bit-Fenster 376 Spalten.

```
warn430   (832,208) ausserhalb 8-Bit-Fenster
trail431  (848,240) ausserhalb 8-Bit-Fenster
piratA4   (0,224,116x216) same=39.1% chg=60.9% mean_abs=47.47
```

Die beiden Schilder (`town-warning-sign` 430, `town-nature-trail-sign` 431)
liegen bei dieser Kameraposition ausserhalb des 8-Bit-Fensters; sie sind im
HD-Bild sichtbar, im 8-Bit-Referenzfenster nicht. `piratA4` (actor4,
Kostuem 0075, `sort=268`, also `_layer=0`, kein Upper-Actor) wird zu 60,9 %
ersetzt. Das Brett liegt auch hier wie im Original nach dem Akteur.

## Warum kein Fix

- Beide vom Melder genannten Klassen (Raumobjekt-Schild, normaler Akteur) werden
  im 8-Bit-Original **nach** ihnen gezeichnet; `hdFg8Map` fuehrt das Brett
  zwangslaeufig als Vordergrund (die saubere Vorlage wird in `redrawBGAreas`
  vor `drawBlastObjects` aufgenommen, das offene Bild springt von fg=2,1 % auf
  58,1 %). Eine Maske aus `hdFg8Map` wuerde daher das Brett selbst ausblenden,
  nicht nur die Objekte.
- Ein Nachzeichnen aller HD-Raumobjekte/Kostueme ueber dem Brett wuerde in
  jedem Raum die 8-Bit-Reihenfolge umdrehen (#37-Fall) und ist keine enge
  Aenderung. Ein Nachzeichnen nur der `_layer < 0`-Akteure und Blast-Texte
  betrifft die gemeldeten Objekte nicht (piratA4 `_layer=0`, Schilder sind
  Raumobjekte/8BITDRAW).
- Das Schild in Raum 15 ist bei der gemessenen Kameraposition im 8-Bit-Fenster
  gar nicht sichtbar; die Beobachtung bezieht sich auf die HD-Komposition, in
  der es (aus der HD-Hintergrund-/Objektkunst) sichtbar ist. Ein
  Z-Ordnungsfehler gegenueber dem 8-Bit-Original ist damit nicht belegbar.

#37 (Brett deckt Raumhintergrund) und #52f (Ladefall Slot 14 unterdrueckt)
bleiben unberuehrt, weil keine Codezeile geaendert wurde.

## Was gemessen wurde und was nicht

Gemessen: 8-Bit-Vordergrund/Deckung der gemeldeten Objektrechtecke vor/nach dem
Oeffnen, Kameraausschnitt, Zeichenreihenfolge im Code. Nicht gemessen: eine
Situation, in der das 8-Bit-Bild das Schild/Pirat tatsaechlich ueber dem Brett
zeigt (nicht gefunden); HD-interne Deckung der Objekttexturen pixelgenau gegen
das Brett.
