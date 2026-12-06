# BEFUND 53u – Zeichenreihenfolge Brett/Items im geoeffneten HD-Inventar

Branch `fix/lane-b53u`, Basis `origin/main` = `83052855`. Ziel: Items im
geoeffneten HD-Brett sichtbar machen, ohne die #37-Eigenschaft (Brett ueber
Raumobjekten) und die #52-Eigenschaft (geschlossen bleibt geschlossen) zu
verletzen.

Status: Geruest. Zahlen folgen nach Build und Lauf.

## Frage

Zeigt das geoeffnete HD-Inventarbrett die vier Gegenstaende, so wie das
8-Bit-Bild sie zeigt? Messort: Raum 22, Feld 51 (Ego 380,420), Brett per
Rechtsklick `rclick 320 2`.

## Vorgehen

`reports/konform/issue53/run_53u.sh` (Vorlage `run_53t.sh`): Spielstand 99
laden, Brett in Raum 14 mit `key i` schliessen, `room 22`, `walk 380 420`,
`dump`, dann `rclick 320 2`, warten, `dump`. Dumps unter
`reports/konform/issue53/run_53u/dumps`, `HD_DUMP_SEQ=1 HD_DUMP_REF=1
HD_CAPTURE_STEP=2`. `run_53u.sh closed` ist der Kontrolllauf ohne
`rclick`/`i` (nur Laden plus `room 22`).

## Fixstelle

Ausstehend (Datei:Zeile wird nach dem Fix eingetragen).

## Vorher/Nachher

Ausstehend.

## Kontrollen

Ausstehend.

## Grenzen

Ausstehend.
