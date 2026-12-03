# Zeichenregeln der HD-Ebene

Stand 03.12.2026. Hier stehen nur Regeln, die im Code belegt sind, mit Datei und Zeile und
mit dem Issue, aus dem sie stammen. Alles andere aus `docs/HD-LUECKEN.md` ist Untersuchung,
keine Regel.

## Regel 1: Gegenstaende ausserhalb des Raums werden nicht gezeichnet

Ein Gegenstand, den der Spieler aufgenommen hat, bleibt in der Objekttabelle des Spiels stehen,
liegt aber nicht mehr im Raum. Wird er trotzdem gezeichnet, bleibt sein Bild an der alten Stelle
stehen, einmal als 8-Bit-Grafik, einmal als HD-Textur.

Beleg im Code: `scummvm/fork/engines/scumm/gfx.cpp:2214` (Maske) und `:2877` (HD-Textur),
jeweils `mod.fl_object_index == 0 && whereIsObject(mod.obj_nr) != WIO_ROOM`.
Issue: #16.

## Regel 2: Ein Schatten ist eine Abdunklung des HD-Hintergrunds

Ein Schatten ist ein eigener Akteur mit gesetztem Schattenmodus. Er darf keine eigene deckende
Flaeche malen, sondern dunkelt den HD-Hintergrund ab. Wird stattdessen die Kostuem-Palette
verwendet, erscheint unter der Figur eine braune Flaeche.

Beleg im Code: `scummvm/fork/engines/scumm/gfx.cpp:3682` ff., Erkennung ueber `_shadowMode == 1`
ab `:3695`. Eingefuehrt mit `d6f3039b` (#29).
Stand: offen, siehe #8. Der Fehler ist am 03.12. zurueckgekommen.

## Nicht als Regel uebernommen

`docs/HD-LUECKEN.md` schlaegt vor, Vollbild-Objekte wie Hintergruende zu behandeln und die
8-Bit-Fassung nie darueber zu zeichnen. Dafuer gibt es im Code keinen Beleg und keinen Fall,
der es braucht. Der Vorschlag bleibt Untersuchungsnotiz.
