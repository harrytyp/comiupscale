# Abdeckung: HD-Objekte je Raum (erwartet, vorhanden, fehlend)

Reine Bestandsaufnahme am Paket (`config/object_map.json` gegen `hd/objects`),
kein Engine-Lauf, keine Aenderung an `hd/`. Basis: Branch
`fix/lane-b-abdeckung` von `origin/main` (`cba775b0`). Nur dieses Verzeichnis
(`abdeckung.py`, `abdeckung.csv`, `ABDECKUNG.md`) gehoert zum Ergebnis.

## Reproduzierbarer Befehl

```
python3 reports/konform/abdeckung/abdeckung.py
```

Ausgabe (Kopfzahlen, Zaehlebene B unten):

```
Raeume geprueft: 93
Raeume mit 0 HD-Datei: 28
Raeume mit mindestens einer Luecke: 65
Fehlende Dateien insgesamt: 790
```

Dieselben vier Zahlen ergeben sich aus `abdeckung.csv` (eine Zeile je Raum):
93 Zeilen (Raeume 1..93), 28 Zeilen mit `vorhanden=0`,
65 Zeilen mit `fehlend>0`, Summe der Spalte `fehlend` ist
790. Je Zeile gilt `vorhanden + fehlend = erwartet`.

## Definitionen

Gepruefte Raeume sind die Raeume 1..93. Das ist der Nenner der zu pruefenden
ZIEL-Behauptung (29 von 93 Raeumen, rund 400 fehlende Dateien); eine Datei
`ZIEL.md` liegt in diesem Checkout (`cba775b0`) nicht vor, die Zahlen sind
daher als Vorgabe aus dem Auftrag uebernommen und werden unten gegen die
Messung geprueft.

Zaehlebene A (woertliche Definition: Erwartet = Vereinigung der in
`state_files` genannten Dateinamen je Raum, Dubletten innerhalb eines Raums
nur einmal gezaehlt, dann Existenz gegen `hd/objects`): erwartete eindeutige
Dateinamen 982, vorhanden 982,
fehlend 0 in jedem Raum. Diese Null ist kein Messfehler,
sondern Konstruktion: `scripts/build_object_map.py` baut `state_files` aus
dem vorhandenen PNG-Verzeichnis (Dateiliste bei Zeile 97, Zuordnung Zeilen
131-133); DOBJ-Objekte ohne Bilddatei bekommen einen Raum-/Zustandseintrag
mit leerer `state_files`-Liste (Zeilen 160-181). Die 982 Dateien in
`hd/objects` sind exakt die 982 erwarteten Namen, ohne Waisen in beiden
Richtungen. Unter dieser Definition gibt es nichts fuer einen Objekt-Batch
zu schneiden.

Zaehlebene B (Haupttabelle unten; die fuer den Batch benoetigte fehlende
Datei je Objekt und Zustand): Fuer jeden in `object_map.json` gefuehrten
(`obj_nr`, Raum, Zustand) aus `states`, zu dem es im Raum kein `state_file`
gibt, fehlt eine HD-Datei. Ihr Name folgt dem im Repo verwendeten Muster
`{raum4}_{name}_{state4}.png` (`scripts/build_object_map.py` Zeile 5,
Beispiele in `state_files`). `fehlend` je Raum ist die Zahl distinkter
solcher Dateinamen (Duplikat innerhalb eines Raums nur einmal; im Bestand
betrifft das nur Raum 3, wo `0003_tofu-mask-icon_0000/0001.png` von zwei
Objekten geteilt wird: 984 Verweise, 982 eindeutige Namen).
`erwartet = vorhanden + fehlend` mit `vorhanden` wie in Zaehlebene A.
Keiner der konstruierten Namen liegt trotz fehlendem `state_file` auf
Platte (0 Faelle). Die fehlenden Dateinamen je
Raum stehen in `abdeckung.csv`, Spalte `fehlende_dateinamen`.

Vorhandene Werkzeuge wurden geprueft und liefern diese Zahl nicht:
`scripts/asset_manifest.py` (Zeile 16) vergleicht `release/linux/hd` mit
`docs/asset-manifest.txt` per SHA-256, ohne Raeume oder Objekte;
`scripts/check_texture_packs.py` (Zeile 12) vergleicht `release/linux/hd`
mit den Zip-Packs, ebenfalls ohne Raeume; `scripts/build_object_map.py`
erzeugt `object_map.json` selbst (aus `COMI.LA0` und Extraktion), zaehlt
aber keine Abdeckung. Darum das eine neue Skript `abdeckung.py` in diesem
Verzeichnis.

Ausserhalb der geprueften Menge: Raum 0 mit 100 DOBJ-Eintragen,
alle mit leerem Namen (100 Faelle). Fuer
Raum 0 ist kein Dateiname konstruierbar; er ist in keiner der vier Zahlen
enthalten.

## Tabelle je Raum (Zaehlebene B)

| Raum | erwartet | vorhanden | fehlend |
|---|---|---|---|
| 1 | 5 | 4 | 1 |
| 2 | 0 | 0 | 0 |
| 3 | 366 | 366 | 0 |
| 4 | 0 | 0 | 0 |
| 5 | 0 | 0 | 0 |
| 6 | 0 | 0 | 0 |
| 7 | 0 | 0 | 0 |
| 8 | 0 | 0 | 0 |
| 9 | 17 | 4 | 13 |
| 10 | 43 | 42 | 1 |
| 11 | 9 | 0 | 9 |
| 12 | 26 | 6 | 20 |
| 13 | 9 | 1 | 8 |
| 14 | 23 | 5 | 18 |
| 15 | 50 | 21 | 29 |
| 16 | 33 | 10 | 23 |
| 17 | 0 | 0 | 0 |
| 18 | 24 | 7 | 17 |
| 19 | 25 | 9 | 16 |
| 20 | 36 | 24 | 12 |
| 21 | 44 | 12 | 32 |
| 22 | 49 | 23 | 26 |
| 23 | 24 | 14 | 10 |
| 24 | 18 | 1 | 17 |
| 25 | 0 | 0 | 0 |
| 26 | 15 | 3 | 12 |
| 27 | 5 | 0 | 5 |
| 28 | 19 | 8 | 11 |
| 29 | 5 | 0 | 5 |
| 30 | 14 | 5 | 9 |
| 31 | 29 | 1 | 28 |
| 32 | 19 | 6 | 13 |
| 33 | 11 | 4 | 7 |
| 34 | 4 | 1 | 3 |
| 35 | 10 | 5 | 5 |
| 36 | 28 | 3 | 25 |
| 37 | 10 | 8 | 2 |
| 38 | 0 | 0 | 0 |
| 39 | 155 | 150 | 5 |
| 40 | 0 | 0 | 0 |
| 41 | 0 | 0 | 0 |
| 42 | 0 | 0 | 0 |
| 43 | 1 | 1 | 0 |
| 44 | 3 | 0 | 3 |
| 45 | 0 | 0 | 0 |
| 46 | 0 | 0 | 0 |
| 47 | 0 | 0 | 0 |
| 48 | 0 | 0 | 0 |
| 49 | 0 | 0 | 0 |
| 50 | 0 | 0 | 0 |
| 51 | 2 | 2 | 0 |
| 52 | 20 | 13 | 7 |
| 53 | 14 | 4 | 10 |
| 54 | 10 | 3 | 7 |
| 55 | 20 | 3 | 17 |
| 56 | 5 | 2 | 3 |
| 57 | 4 | 0 | 4 |
| 58 | 11 | 5 | 6 |
| 59 | 8 | 3 | 5 |
| 60 | 39 | 9 | 30 |
| 61 | 46 | 19 | 27 |
| 62 | 4 | 1 | 3 |
| 63 | 9 | 4 | 5 |
| 64 | 22 | 14 | 8 |
| 65 | 21 | 7 | 14 |
| 66 | 7 | 2 | 5 |
| 67 | 20 | 11 | 9 |
| 68 | 28 | 6 | 22 |
| 69 | 72 | 20 | 52 |
| 70 | 10 | 4 | 6 |
| 71 | 19 | 5 | 14 |
| 72 | 19 | 3 | 16 |
| 73 | 2 | 2 | 0 |
| 74 | 10 | 7 | 3 |
| 75 | 21 | 8 | 13 |
| 76 | 14 | 5 | 9 |
| 77 | 6 | 3 | 3 |
| 78 | 6 | 1 | 5 |
| 79 | 0 | 0 | 0 |
| 80 | 47 | 26 | 21 |
| 81 | 3 | 1 | 2 |
| 82 | 12 | 6 | 6 |
| 83 | 9 | 1 | 8 |
| 84 | 12 | 3 | 9 |
| 85 | 17 | 10 | 7 |
| 86 | 31 | 6 | 25 |
| 87 | 6 | 4 | 2 |
| 88 | 0 | 0 | 0 |
| 89 | 0 | 0 | 0 |
| 90 | 0 | 0 | 0 |
| 91 | 5 | 5 | 0 |
| 92 | 32 | 10 | 22 |
| 93 | 0 | 0 | 0 |

## Raeume mit 0 HD-Datei und groesste Luecken

Raeume mit 0 HD-Datei (28): 2, 4, 5, 6, 7, 8, 11, 17, 25, 27, 29, 38, 40, 41, 42, 44, 45, 46, 47, 48, 49, 50, 57, 79, 88, 89, 90, 93.
Davon getrennt (offene Frage unten): 23 Raeume ganz ohne
Eintrag in `object_map.json` (2, 4, 5, 6, 7, 8, 17, 25, 38, 40, 41, 42, 45, 46, 47, 48, 49, 50, 79, 88, 89, 90, 93) und
5 Raeume mit Eintrag, aber ohne jede Datei
(11, 27, 29, 44, 57).

Die fuenf Raeume mit den meisten fehlenden Dateien (Zaehlebene B):
- Raum 69: 52 fehlende Dateien
- Raum 21: 32 fehlende Dateien
- Raum 60: 30 fehlende Dateien
- Raum 15: 29 fehlende Dateien
- Raum 31: 28 fehlende Dateien

## Gegenprobe gegen den alten Stand

`docs/fehlende-objekte.txt`, Stand 2026-10-24 (`4cc19588`, nur zitiert,
nicht geaendert), zaehlt MASKE-Zeilen eines Engine-Laufs, nicht Dateien.
Gegenprobe (Alt: MASKE-Zeilen, distinkte `(objekt, zustand)` daraus,
HD-Assets laut Altstand):

| Raum | alt MASKE-Zeilen | alt distinkt (Objekt, Zustand) | alt HD-Assets | Zaehlebene A fehlend | Zaehlebene B fehlend |
|---|---|---|---|---|---|
| 15 | 25 | 25 | 21 | 0 | 29 |
| 33 | 3 | 3 | 4 | 0 | 7 |
| 41 | 393 | 9 | 0 | 0 | 0 |
| 44 | 3 | 3 | 0 | 0 | 3 |
| 86 | 21 | 21 | 6 | 0 | 25 |

- Raum 15: alt 25 MASKE-Zeilen = 25 distinkte (Objekt, Zustand), 21 HD-Assets.
  Zaehlebene A findet dieselben 21 vorhandenen Dateien und 0 fehlende;
  Zaehlebene B meldet 29 fehlende Dateien und damit
  mindestens die geforderten 25: 24 der 25 distinkten Alt-Faelle sind auch
  in B enthalten, dazu kommen 5 Objekte, die der alte Lauf im Schnappschuss
  nicht gezeichnet hat; ein Alt-Fall (Objekt 438, Zustand 1) ist in `states`
  gar nicht gefuehrt und fehlt in B.
- Raum 33: alt 3 distinkte, 4 HD-Assets; B meldet
  7, A wie ueberall 0.
- Raum 41: alt 393 MASKE-Zeilen, aber nur 9 distinkte (Objekt, Zustand):
  105, 115, 116, 188, 189 (Heimatraum 3) und 828, 829, 839, 842
  (Heimatraum 39), alle Zustand 0, mit vorhandenen HD-Dateien unter ihrem
  Heimatraum. Raum 41 hat gar keinen Eintrag in `object_map.json`;
  A und B melden 0. Die geforderte Zahl 393 ist als Dateizahl nicht
  erreichbar: 393 zaehlt Zeichenvorgaenge ueber Frames/Scrollpositionen
  (im Altstand u. a. negative Koordinaten), nicht 393 Dateien oder
  393 Objekte. Abweichung = anderer Zaehlbegriff (Masken vs. Dateien);
  die 9 Objekte selbst sind keine fehlenden Raum-41-Dateien, sondern
  raumuebergreifend gezeichnete Objekte, deren Engine-Suche im Raum 41
  scheitert.
- Raum 44: alt 3 distinkte (188 und 189 aus Raum 3, 849 aus Raum 44);
  B meldet 3 heimische Raum-44-Dateien
  (`0044_armsdlr-kenny_0000.png`, `0044_armsdlr-cannon-pile_0000.png`,
  `0044_armsdlr-your-ship-object_0000.png`).
- Raum 86: alt 21 distinkte, 6 HD-Assets; B meldet
  25, A findet die 6 vorhandenen Dateien.

## Urteil zur ZIEL-Zahl

Die ZIEL-Zahl (29 Raeume / rund 400 Dateien) liegt mit 29 knapp ueber den
gemessenen 28 Raeumen mit 0 HD-Datei, mit rund 400 deutlich
unter den gemessenen 790 fehlenden Dateien
(Zaehlebene B in 65 Raeumen) und ueber den
0 fehlenden Dateien der woertlichen
`state_files`-Definition.

## Offene Frage (nicht geraten)

Ob Raeume ohne jeden Eintrag in `object_map.json` als "ohne HD-Objekt"
zaehlen oder ausgenommen werden, ist eine Definitionsfrage und oben
getrennt ausgewiesen: 23 Raeume ohne Eintrag
(2, 4, 5, 6, 7, 8, 17, 25, 38, 40, 41, 42, 45, 46, 47, 48, 49, 50, 79, 88, 89, 90, 93) gegen 5 Raeume mit
Eintrag aber ohne Datei (11, 27, 29, 44, 57). Erst die
Entscheidung, ob die erste Gruppe mitzaehlt, macht aus den
28 Raeumen mit 0 HD-Datei eine einzige Zahl. Zusaetzlich
bleibt offen, wie raumuebergreifend gezeichnete Objekte (Beispiel Raum 41:
Objekte mit Heimatraum 3/39) gezaehlt werden sollen; `object_map.json`
allein kann daraus keine Raum-41-Datei ableiten.

## Ausgaben

- `abdeckung.py` (dieses Verzeichnis): ein Befehl, keine Parameter noetig.
- `abdeckung.csv`: eine Zeile je Raum 1..93 mit `erwartet`, `vorhanden`,
  `fehlend` (Zaehlebene B), zusaetzlich `erwartet_state_files` und
  `fehlend_state_files` (Zaehlebene A) sowie `fehlende_dateinamen`.
- `ABDECKUNG.md`: dieser Bericht.
