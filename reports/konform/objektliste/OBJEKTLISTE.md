# Objektliste je Raum aus dem DOBJ (erwartete Objekt/Zustand-Paare)

Reine Auswertung der Spieldaten (`COMI.LA0`-DOBJ gegen `hd/objects`),
kein Engine-Lauf, kein Build, keine Aenderung an `hd/` oder an
`config/object_map.json`. Basis: Branch `fix/lane-b-objektliste` von
`origin/main` (`5d315a54`). Nur dieses Verzeichnis
(`objektliste.py`, `objektliste.csv`, `OBJEKTLISTE.md`) gehoert zum Ergebnis.

## Reproduzierbarer Befehl

```
python3 reports/konform/objektliste/objektliste.py
```

Das Skript braucht NUTcracker-Abhaengigkeiten (`parse`, `numpy`) aus dem
Repo-venv; fehlen sie im aufgerufenen Python, startet es sich einmal mit
`venv/bin/python` neu (im Haupt-Repo; in dieser Lane:
`/opt/data/local/comi-hd-repo/venv/bin/python`).

Ausgabe (Kopfzahlen, genau diese fuenf Zeilen zuerst):

```
Raeume geprueft: 93
Erwartete Objekt/Zustand-Paare gesamt: 1301
Davon in hd/objects vorhanden: 511
Davon fehlend: 790
Raeume ohne DOBJ-Eintrag: 23
```

Dieselben Zahlen stehen in `objektliste.csv` (eine Zeile je Raum 1..93):
Summe `erwartet_paare_dobj` ist 1301, Summe `vorhanden_dobj` ist 511, Summe
`fehlend_dobj` ist 790, 23 Zeilen haben `erwartet_paare_dobj=0`.
Je Zeile gilt `vorhanden_dobj + fehlend_dobj = erwartet_paare_dobj`.

## Definitionen

Gepruefte Raeume sind 1..93. Erwartet ist die Menge der distinkten
`(name, state)`-Paare je Raum aus dem DOBJ in `COMI.LA0`:
Roh-Eintraege in 1..93 sind 1301,
distinkte Paare sind 1301, doppelte sind 0. Raum 0 (100 Roh-Eintraege, alle
mit leerem Namen) liegt ausserhalb von 1..93 und ist in keiner Zahl
enthalten. Gesamteintraege im DOBJ: 1401.

Der Dateiname eines Paares ist `{raum:04d}_{name}_{state:04d}.png`
(`scripts/build_object_map.py:5`); vorhanden heisst: dieser Name liegt
in `hd/objects` (982 Dateien). Fehlende Dateinamen je Raum stehen in
`objektliste.csv` in `fehlende_dateinamen_dobj`, vorhandene in
`vorhandene_dateinamen_dobj`.

Gelesen wird mit denselben Aufrufen wie in `scripts/build_object_map.py`:
`load_resource` (dort Zeile 29), `read_dobj_v8` aus
`nutcracker.sputm.index` (dort Zeile 30, Aufruf Zeilen 66-82:
`(name, obj_id, state, room, obj_class)`) und
`find_dobj_in_elements` (dort Zeilen 34-49, hier importiert). Keine
zweite Parser-Implementierung. Genutzte Datei in diesem Lauf:
`/opt/data/local/comi-hd-repo/release/linux/game/COMI.LA0` (Version 8, DOBJ 64450 Bytes).
Gesucht wird zuerst `release/linux/game/COMI.LA0` im Checkout, dann
`/opt/data/local/comi-hd-repo/release/linux/game/COMI.LA0`, dann
`/opt/data/local/comi-hd-final/COMI.LA0` (im Lane-Checkout ist
`release/linux/` nicht angelegt, deshalb greift hier die
Haupt-Repo-Ablage; die Ausgabe oben nennt die genutzte Datei).

Vorhandene Werkzeuge wurden geprueft und liefern diese Zahl nicht:
`scripts/asset_manifest.py:16` vergleicht `release/linux/hd` mit
`docs/asset-manifest.txt` per SHA-256, ohne Raeume oder DOBJ;
`scripts/check_texture_packs.py:12` vergleicht `release/linux/hd` mit
den Zip-Packs, ebenfalls ohne Raeume; `scripts/build_object_map.py`
baut `config/object_map.json` aus Extraktion plus DOBJ (Zeilen 58,
97-133 bzw. 160-181), zaehlt aber keine erwarteten Paare gegen
`hd/objects`. Darum ein neues Skript hier; `abdeckung.py` zaehlt nur
die `object_map.json`-Sicht (Zaehlebene B unten).

## Gegenueberstellung zur Abdeckung (790)

| Zaehlebene | erwartet | vorhanden | fehlend |
|---|---|---|---|
| DOBJ-Paare je Raum (diese Liste) | 1301 | 511 | 790 |
| Paket, Zaehlebene B aus `abdeckung.csv` (Dateinamen) | 1772 | 982 | 790 |
| Paket, `(raum, name, state)`-Paare aus `object_map.json` | 1774 | 982 | 792 |

Die Gesamtzahl `davon fehlend` dieser Liste ist **790**; `abdeckung.csv`
(Zaehlebene B, im Skript nachgerechnet, Abweichung gegen die Datei:
0 in 0 Zeilen) nennt ebenfalls 790. Erklaerung in einem Satz: Das
DOBJ sieht **keinen** zusaetzlichen fehlenden Zustand (0 Paare nur im
DOBJ, 0 fehlende Dateinamen nur im DOBJ gegen Zaehlebene B), sondern
das Paket kennt 473 Paare mehr als das DOBJ, von denen 471 eine eigene
Datei haben und 2 paarweise ohne eigene Datei sind:
0003_tofu-mask_0000.png, 0003_tofu-mask_0001.png; fuer diese zwei gibt es im Paket eine `state_file`
unter dem Icon-Namen,
Zaehlebene B zaehlt sie deshalb nicht als fehlend). Keine der beiden
790-Zahlen ersetzt die andere: 790 (DOBJ) und 790 (B) sind hier
dieselbe fehlende Dateimenge (Schnitt 790), waehrend sich erwartet und
vorhanden auf der Paket-Seite um die 473 zusaetzlichen Paare
unterscheiden (982 eigene vorhandene Dateien statt 511 beim DOBJ).

## Gegenprobe Raum 30

`abdeckung.csv` nennt fuer Raum 30 erwartet 14, vorhanden 5, fehlend 9.
Alle 14 DOBJ-Paare des Raums 30 aus dieser Liste:

| Dateiname | Objektname (DOBJ) | Zustand | Stand |
|---|---|---|---|
| 0030_bubblegum-object_0000.png | bubblegum-object | 0 | vorhanden |
| 0030_lefty-scissors_0000.png | lefty-scissors | 0 | fehlend |
| 0030_paper-voodoo-doll_0000.png | paper-voodoo-doll | 0 | fehlend |
| 0030_voodoo-alligator-object_0000.png | voodoo-alligator-object | 0 | fehlend |
| 0030_voodoo-alligator-tongue_0000.png | voodoo-alligator-tongue | 0 | vorhanden |
| 0030_voodoo-books_0000.png | voodoo-books | 0 | fehlend |
| 0030_voodoo-bowl_0000.png | voodoo-bowl | 0 | fehlend |
| 0030_voodoo-fish_0000.png | voodoo-fish | 0 | fehlend |
| 0030_voodoo-i-chair_0000.png | voodoo-i-chair | 0 | fehlend |
| 0030_voodoo-i-voodoo-e-door_0000.png | voodoo-i-voodoo-e-door | 0 | fehlend |
| 0030_voodoo-int-bubblegum-machine_0000.png | voodoo-int-bubblegum-machine | 0 | fehlend |
| 0030_voodoo-int-bubblegum-slot_0000.png | voodoo-int-bubblegum-slot | 0 | vorhanden |
| 0030_voodoo-paste-object_0000.png | voodoo-paste-object | 0 | vorhanden |
| 0030_voodoo-pin-object_0000.png | voodoo-pin-object | 0 | vorhanden |

Jeder dieser 14 Dateinamen ist aus einem DOBJ-Eintrag `(name, state)`
des Raums 30 abgeleitet; Abweichung zu `abdeckung.csv` bei
erwartet/vorhanden/fehlend: 0. Die fehlenden 9 Namen sind exakt die
in `abdeckung.csv` Spalte `fehlende_dateinamen` (Abweichung 0).
Das DOBJ bringt fuer Raum 30 **keinen** Zustand mehr als das Paket:
0 Paare nur im DOBJ, 0 nur im Paket. Die 14 werden also nicht um
DOBJ-Extra-Zustaende ergaenzt; eine getrennte Extra-Zahl ist hier 0.

## Die 23 Raeume ohne Map-Eintrag

Diese Raeume haben keinen Eintrag in `config/object_map.json`
(ABDECKUNG.md) und aus dem DOBJ:

- Raum 2: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 4: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 5: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 6: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 7: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 8: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 17: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 25: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 38: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 40: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 41: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 42: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 45: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 46: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 47: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 48: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 49: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 50: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 79: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 88: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 89: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 90: DOBJ hat fuer diesen Raum keinen Eintrag
- Raum 93: DOBJ hat fuer diesen Raum keinen Eintrag

Summe der 23 Raeume ohne Map-Eintrag (eigene Zeile):
**0 DOBJ-Paare erwartet, 0 fehlend.**
Fuer jeden einzelnen steht oben entweder eine Zahl > 0 oder der Satz
`DOBJ hat fuer diesen Raum keinen Eintrag` (hier: alle 23).
Alle Raeume ohne DOBJ-Eintrag in 1..93 sind dieselben 23 Raeume:
2, 4, 5, 6, 7, 8, 17, 25, 38, 40, 41, 42, 45, 46, 47, 48, 49, 50, 79, 88, 89, 90, 93.

## Tabelle je Raum

Spalten `Paket B` sind Zaehlebene B aus der `object_map.json`
(`abdeckung.csv`-Definition, im Skript nachgerechnet).

| Raum | DOBJ erwartet | vorhanden | fehlend | Paket B erwartet | vorhanden | fehlend | Status |
|---|---|---|---|---|---|---|---|
| 1 | 5 | 4 | 1 | 5 | 4 | 1 | DOBJ-Eintrag vorhanden |
| 2 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 3 | 170 | 170 | 0 | 366 | 366 | 0 | DOBJ-Eintrag vorhanden |
| 4 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 5 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 6 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 7 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 8 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 9 | 15 | 2 | 13 | 17 | 4 | 13 | DOBJ-Eintrag vorhanden |
| 10 | 43 | 42 | 1 | 43 | 42 | 1 | DOBJ-Eintrag vorhanden |
| 11 | 9 | 0 | 9 | 9 | 0 | 9 | DOBJ-Eintrag vorhanden |
| 12 | 24 | 4 | 20 | 26 | 6 | 20 | DOBJ-Eintrag vorhanden |
| 13 | 9 | 1 | 8 | 9 | 1 | 8 | DOBJ-Eintrag vorhanden |
| 14 | 22 | 4 | 18 | 23 | 5 | 18 | DOBJ-Eintrag vorhanden |
| 15 | 43 | 14 | 29 | 50 | 21 | 29 | DOBJ-Eintrag vorhanden |
| 16 | 29 | 6 | 23 | 33 | 10 | 23 | DOBJ-Eintrag vorhanden |
| 17 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 18 | 23 | 6 | 17 | 24 | 7 | 17 | DOBJ-Eintrag vorhanden |
| 19 | 25 | 9 | 16 | 25 | 9 | 16 | DOBJ-Eintrag vorhanden |
| 20 | 27 | 15 | 12 | 36 | 24 | 12 | DOBJ-Eintrag vorhanden |
| 21 | 38 | 6 | 32 | 44 | 12 | 32 | DOBJ-Eintrag vorhanden |
| 22 | 43 | 17 | 26 | 49 | 23 | 26 | DOBJ-Eintrag vorhanden |
| 23 | 21 | 11 | 10 | 24 | 14 | 10 | DOBJ-Eintrag vorhanden |
| 24 | 18 | 1 | 17 | 18 | 1 | 17 | DOBJ-Eintrag vorhanden |
| 25 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 26 | 15 | 3 | 12 | 15 | 3 | 12 | DOBJ-Eintrag vorhanden |
| 27 | 5 | 0 | 5 | 5 | 0 | 5 | DOBJ-Eintrag vorhanden |
| 28 | 17 | 6 | 11 | 19 | 8 | 11 | DOBJ-Eintrag vorhanden |
| 29 | 5 | 0 | 5 | 5 | 0 | 5 | DOBJ-Eintrag vorhanden |
| 30 | 14 | 5 | 9 | 14 | 5 | 9 | DOBJ-Eintrag vorhanden |
| 31 | 29 | 1 | 28 | 29 | 1 | 28 | DOBJ-Eintrag vorhanden |
| 32 | 18 | 5 | 13 | 19 | 6 | 13 | DOBJ-Eintrag vorhanden |
| 33 | 10 | 3 | 7 | 11 | 4 | 7 | DOBJ-Eintrag vorhanden |
| 34 | 4 | 1 | 3 | 4 | 1 | 3 | DOBJ-Eintrag vorhanden |
| 35 | 10 | 5 | 5 | 10 | 5 | 5 | DOBJ-Eintrag vorhanden |
| 36 | 28 | 3 | 25 | 28 | 3 | 25 | DOBJ-Eintrag vorhanden |
| 37 | 8 | 6 | 2 | 10 | 8 | 2 | DOBJ-Eintrag vorhanden |
| 38 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 39 | 20 | 15 | 5 | 155 | 150 | 5 | DOBJ-Eintrag vorhanden |
| 40 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 41 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 42 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 43 | 1 | 1 | 0 | 1 | 1 | 0 | DOBJ-Eintrag vorhanden |
| 44 | 3 | 0 | 3 | 3 | 0 | 3 | DOBJ-Eintrag vorhanden |
| 45 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 46 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 47 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 48 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 49 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 50 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 51 | 2 | 2 | 0 | 2 | 2 | 0 | DOBJ-Eintrag vorhanden |
| 52 | 20 | 13 | 7 | 20 | 13 | 7 | DOBJ-Eintrag vorhanden |
| 53 | 14 | 4 | 10 | 14 | 4 | 10 | DOBJ-Eintrag vorhanden |
| 54 | 9 | 2 | 7 | 10 | 3 | 7 | DOBJ-Eintrag vorhanden |
| 55 | 18 | 1 | 17 | 20 | 3 | 17 | DOBJ-Eintrag vorhanden |
| 56 | 4 | 1 | 3 | 5 | 2 | 3 | DOBJ-Eintrag vorhanden |
| 57 | 4 | 0 | 4 | 4 | 0 | 4 | DOBJ-Eintrag vorhanden |
| 58 | 8 | 2 | 6 | 11 | 5 | 6 | DOBJ-Eintrag vorhanden |
| 59 | 7 | 2 | 5 | 8 | 3 | 5 | DOBJ-Eintrag vorhanden |
| 60 | 34 | 4 | 30 | 39 | 9 | 30 | DOBJ-Eintrag vorhanden |
| 61 | 37 | 10 | 27 | 46 | 19 | 27 | DOBJ-Eintrag vorhanden |
| 62 | 4 | 1 | 3 | 4 | 1 | 3 | DOBJ-Eintrag vorhanden |
| 63 | 9 | 4 | 5 | 9 | 4 | 5 | DOBJ-Eintrag vorhanden |
| 64 | 16 | 8 | 8 | 22 | 14 | 8 | DOBJ-Eintrag vorhanden |
| 65 | 21 | 7 | 14 | 21 | 7 | 14 | DOBJ-Eintrag vorhanden |
| 66 | 6 | 1 | 5 | 7 | 2 | 5 | DOBJ-Eintrag vorhanden |
| 67 | 16 | 7 | 9 | 20 | 11 | 9 | DOBJ-Eintrag vorhanden |
| 68 | 24 | 2 | 22 | 28 | 6 | 22 | DOBJ-Eintrag vorhanden |
| 69 | 64 | 12 | 52 | 72 | 20 | 52 | DOBJ-Eintrag vorhanden |
| 70 | 10 | 4 | 6 | 10 | 4 | 6 | DOBJ-Eintrag vorhanden |
| 71 | 16 | 2 | 14 | 19 | 5 | 14 | DOBJ-Eintrag vorhanden |
| 72 | 18 | 2 | 16 | 19 | 3 | 16 | DOBJ-Eintrag vorhanden |
| 73 | 2 | 2 | 0 | 2 | 2 | 0 | DOBJ-Eintrag vorhanden |
| 74 | 7 | 4 | 3 | 10 | 7 | 3 | DOBJ-Eintrag vorhanden |
| 75 | 18 | 5 | 13 | 21 | 8 | 13 | DOBJ-Eintrag vorhanden |
| 76 | 11 | 2 | 9 | 14 | 5 | 9 | DOBJ-Eintrag vorhanden |
| 77 | 6 | 3 | 3 | 6 | 3 | 3 | DOBJ-Eintrag vorhanden |
| 78 | 6 | 1 | 5 | 6 | 1 | 5 | DOBJ-Eintrag vorhanden |
| 79 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 80 | 31 | 10 | 21 | 47 | 26 | 21 | DOBJ-Eintrag vorhanden |
| 81 | 3 | 1 | 2 | 3 | 1 | 2 | DOBJ-Eintrag vorhanden |
| 82 | 9 | 3 | 6 | 12 | 6 | 6 | DOBJ-Eintrag vorhanden |
| 83 | 9 | 1 | 8 | 9 | 1 | 8 | DOBJ-Eintrag vorhanden |
| 84 | 11 | 2 | 9 | 12 | 3 | 9 | DOBJ-Eintrag vorhanden |
| 85 | 10 | 3 | 7 | 17 | 10 | 7 | DOBJ-Eintrag vorhanden |
| 86 | 29 | 4 | 25 | 31 | 6 | 25 | DOBJ-Eintrag vorhanden |
| 87 | 4 | 2 | 2 | 6 | 4 | 2 | DOBJ-Eintrag vorhanden |
| 88 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 89 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 90 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |
| 91 | 5 | 5 | 0 | 5 | 5 | 0 | DOBJ-Eintrag vorhanden |
| 92 | 28 | 6 | 22 | 32 | 10 | 22 | DOBJ-Eintrag vorhanden |
| 93 | 0 | 0 | 0 | 0 | 0 | 0 | DOBJ hat fuer diesen Raum keinen Eintrag |

## Offene Frage (nicht geraten)

DOBJ-Zustaende gelten je Objekt, nicht je Raum. Ob ein Zustand, den
das Spiel in diesem Raum nie anzeigt, als "erwartete Datei" zaehlt,
ist eine Definitionsfrage. Beide Zahlen stehen getrennt da:
alle DOBJ-Zustaende: 1301 Paare (511 vorhanden, 790 fehlend); die im
Paket benutzten Zustaende aus `object_map.json`: 1774 Paare (982 mit
eigener Datei, 792 paarweise ohne) und in Zaehlebene B 790 fehlende
Dateinamen. Welche Definition der Objekt-Batch als "erwartet" nimmt,
wird hier nicht entschieden; erst diese Entscheidung macht aus den
beiden 790 eine einzige Batch-Zahl (die fehlende Dateimenge ist in
beiden Zaehlungen identisch, die erwartete Gesamtmenge nicht).

## Ausgaben

- `objektliste.py` (dieses Verzeichnis): ein Befehl, keine Parameter noetig.
- `objektliste.csv`: eine Zeile je Raum 1..93 mit den DOBJ-Zahlen, den
  Paket-B-Zahlen zum Vergleich und `status_dobj`.
- `OBJEKTLISTE.md`: dieser Bericht (vom Skript erzeugt).
