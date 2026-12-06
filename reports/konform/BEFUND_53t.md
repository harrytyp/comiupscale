# BEFUND 53t – Items im geoeffneten Inventarbrett (Raum 22, Feld 51)

Branch `fix/lane-b53s`, Basis `65e301e7` (kein Build, Binaerstand aktuell).

## Frage

Zeigt das geoeffnete Inventarbrett im HD-Pack die Gegenstaende, die im
8-Bit-Bild zu sehen sind? Messort: Raum 22, Feld 51 (Ego 380,420), Brett per
Rechtsklick `rclick 320 2`.

## Zieldatei

`reports/konform/issue53/run_53t.sh` nach Vorlage `run_53s4.sh`: Spielstand 99,
Brett in Raum 14 mit `key i` schliessen, `room 22`, `walk 380 420`, `dump`,
`rclick 320 2`, warten, `dump`. Nur dieses eine Feld. Dumps unter
`reports/konform/issue53/run_53t/dumps`, `HD_DUMP_SEQ=1 HD_DUMP_REF=1
HD_CAPTURE_STEP=2`.

## Messung

_(Geruest; Zahlen folgen nach dem Lauf.)_

| Paar | Frame | `mean_abs` | `pixels_gt40` |
|---|---|---|---|
| VORHER 8-Bit gegen HD | | | |
| NACHHER 8-Bit gegen HD | | | |

## Urteil

_(folgt nach der Messung.)_

## Einschraenkungen

_(folgt nach der Messung.)_
