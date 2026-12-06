# Auftrag Issue #53 – Inventarbrett sichtbar, aber ohne Gegenstaende (Raeume 14/15)

Lane: `/opt/data/worktrees/comi-b`, Branch `fix/lane-b53ir` (von `origin/main` 79e7259e).

Offen ist: Das Brett erscheint an drei Stellen in Raum 14 und 15, aber ohne
Gegenstaende, obwohl welche im Inventar sind. An allen anderen Stellen sind die
Gegenstaende da. Die drei Stellen laut Melder: das "Welcome to Puerto Pollo"-Schild
in Raum 14, der kleine Pirat in Raum 15, plus eine dritte Stelle in Raum 15 aus dem
Screenshot-Kommentar von 11:55.

Ziel: Belegen, warum an genau diesen Stellen das Brett gezeichnet wird, die
Inventar-Gegenstaende aber nicht, und die Bedingung so korrigieren, dass die
Gegenstaende dort ebenfalls erscheinen.

1. Reproduzieren: Savegame mit Gegenstaenden (Slot 99), Inventar per Rechtsklick
   oeffnen, in Raum 14 zur Schild-Position und in Raum 15 zur Piraten-Position laufen.
2. Pro Frame zaehlen: Anzahl der gezeichneten Inventar-Gegenstands-Blitze (Items,
   nicht Brett) an einer normalen Stelle und an den drei Stellen, plus Pixelbeleg.
3. Codestelle benennen: welche Bedingung die Gegenstands-Zeichnung nach dem
   Brett-Komposit (`gfx.cpp`) an diesen Stellen ausschliesst, mit Datei:Zeile.
   Kandidaten: Clip-/Blast-Rect-Tests und `hdInvBoardInBlast`, pruefen statt annehmen.
4. Minimaler Fix nur mit belegter Ursache, Vorher/Nachher mit derselben Messung und
   beschriftetem NEAREST-Zoom-Bild unter `reports/konform/issue53/ir/`.
5. Befund nach `reports/konform/BEFUND_53ir.md`, Logs/Bilder nach
   `reports/konform/issue53/ir/`.

Randbedingungen: keine Assets tauschen, nichts loeschen, Produktionspack nicht
anfassen; nur ein ScummVM-Prozess gleichzeitig; Zwischendateien nur im
Lane-Verzeichnis.
