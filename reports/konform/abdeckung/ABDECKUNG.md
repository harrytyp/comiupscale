# Abdeckung: HD-Objekte je Raum (erwartet, vorhanden, fehlend, ohne Bildquelle)

Bestandsaufnahme am Paket (`config/object_map.json` gegen `hd/objects`) plus
frischer 1x-Bildquellen-Decode aus den Spieldaten, kein Engine-Lauf, keine
Aenderung an `hd/`. Basis: Branch `abdeckung-b` von `origin/main` (`54ee387c`).
Nur dieses Verzeichnis (`abdeckung.py`, `abdeckung.csv`, `ABDECKUNG.md`) und
der Befund `reports/konform/BEFUND_ABDECKUNG.md` gehoeren zum Ergebnis.

## Reproduzierbarer Befehl

```
python3 reports/konform/abdeckung/abdeckung.py
```

Ausgabe (Kopfzahlen, Zaehlebene B mit Quellpruefung):

```
Raeume geprueft: 93
Raeume mit 0 HD-Datei: 28
Raeume mit mindestens einer Luecke: 0
Fehlende Dateien insgesamt: 0
Namen ohne Bildquelle: 790
Raeume mit Namen ohne Bildquelle: 65
Bildquellen-Decode: 1365 Frames, 982 eindeutige Stems; nur Spieldaten: 0; nur hd/objects: 0
```

Dieselben Zahlen ergeben sich aus `abdeckung.csv` (eine Zeile je Raum 1..93):
Summe der Spalte `fehlend` (Index 6) ist 0, Summe der
Spalte `ohne_bildquelle` ist 790; Raum 69 hat
52 Namen ohne Bildquelle. Je Zeile gilt
`vorhanden + fehlend = erwartet`.

## Definitionen

Gepruefte Raeume sind 1..93. Raum 0 der `object_map` mit 100
DOBJ-Eintraegen (davon 100 mit leerem Namen) liegt ausserhalb
und ist in keiner Zahl enthalten.

Zaehlebene A (woertliche `state_files`-Definition): erwartete eindeutige
Dateinamen 982, vorhanden 982,
fehlend 0. `scripts/build_object_map.py` baut `state_files`
aus dem vorhandenen PNG-Verzeichnis; die 982 Dateien in
`hd/objects` sind genau diese Namen, ohne Waisen in beiden Richtungen.

Zaehlebene B: Fuer jeden in `object_map.json` gefuehrten (`obj_nr`, Raum,
Zustand) aus `states`, zu dem es im Raum kein `state_file` gibt, wird der
Dateiname `{raum4}_{name}_{state4}.png` konstruiert. `abdeckung.py`
prueft jeden solchen Namen gegen einen frischen Decode der Spieldaten
(`bildquelle_stems()`, gleicher Pfad wie `scripts/extract_all_raw.py:87` und
die raum69-Untersuchung: `tools/nutcracker` `read_room_settings` +
`read_objects(version 8)`, `room_id` aus dem LFLF-Eintrag). Nur Namen MIT
1x-Bildquelle zaehlen als `fehlend`; Namen OHNE Bildquelle stehen getrennt in
`ohne_bildquelle` / `namen_ohne_bildquelle` und werden nicht als fehlend
gezaehlt. Entscheidung: `autopilot/decisions/pending/raum69-objekte.md:8`
("Ja/Nein: bereinigen"). Es wird keine Datei erfunden.

Der Decode liefert 1365 Frames und 982 eindeutige
Stems; Vergleich mit `hd/objects`: 982 gemeinsam,
0 nur Spieldaten, 0 nur `hd/objects`
(0 Abweichungen in beide Richtungen). Keiner der konstruierten Namen liegt
trotz fehlendem `state_file` auf Platte (0 Faelle).

## Tabelle je Raum (Zaehlebene B mit Quellpruefung)

| Raum | erwartet | vorhanden | fehlend | ohne Bildquelle |
|---|---|---|---|---|
| 1 | 4 | 4 | 0 | 1 |
| 2 | 0 | 0 | 0 | 0 |
| 3 | 366 | 366 | 0 | 0 |
| 4 | 0 | 0 | 0 | 0 |
| 5 | 0 | 0 | 0 | 0 |
| 6 | 0 | 0 | 0 | 0 |
| 7 | 0 | 0 | 0 | 0 |
| 8 | 0 | 0 | 0 | 0 |
| 9 | 4 | 4 | 0 | 13 |
| 10 | 42 | 42 | 0 | 1 |
| 11 | 0 | 0 | 0 | 9 |
| 12 | 6 | 6 | 0 | 20 |
| 13 | 1 | 1 | 0 | 8 |
| 14 | 5 | 5 | 0 | 18 |
| 15 | 21 | 21 | 0 | 29 |
| 16 | 10 | 10 | 0 | 23 |
| 17 | 0 | 0 | 0 | 0 |
| 18 | 7 | 7 | 0 | 17 |
| 19 | 9 | 9 | 0 | 16 |
| 20 | 24 | 24 | 0 | 12 |
| 21 | 12 | 12 | 0 | 32 |
| 22 | 23 | 23 | 0 | 26 |
| 23 | 14 | 14 | 0 | 10 |
| 24 | 1 | 1 | 0 | 17 |
| 25 | 0 | 0 | 0 | 0 |
| 26 | 3 | 3 | 0 | 12 |
| 27 | 0 | 0 | 0 | 5 |
| 28 | 8 | 8 | 0 | 11 |
| 29 | 0 | 0 | 0 | 5 |
| 30 | 5 | 5 | 0 | 9 |
| 31 | 1 | 1 | 0 | 28 |
| 32 | 6 | 6 | 0 | 13 |
| 33 | 4 | 4 | 0 | 7 |
| 34 | 1 | 1 | 0 | 3 |
| 35 | 5 | 5 | 0 | 5 |
| 36 | 3 | 3 | 0 | 25 |
| 37 | 8 | 8 | 0 | 2 |
| 38 | 0 | 0 | 0 | 0 |
| 39 | 150 | 150 | 0 | 5 |
| 40 | 0 | 0 | 0 | 0 |
| 41 | 0 | 0 | 0 | 0 |
| 42 | 0 | 0 | 0 | 0 |
| 43 | 1 | 1 | 0 | 0 |
| 44 | 0 | 0 | 0 | 3 |
| 45 | 0 | 0 | 0 | 0 |
| 46 | 0 | 0 | 0 | 0 |
| 47 | 0 | 0 | 0 | 0 |
| 48 | 0 | 0 | 0 | 0 |
| 49 | 0 | 0 | 0 | 0 |
| 50 | 0 | 0 | 0 | 0 |
| 51 | 2 | 2 | 0 | 0 |
| 52 | 13 | 13 | 0 | 7 |
| 53 | 4 | 4 | 0 | 10 |
| 54 | 3 | 3 | 0 | 7 |
| 55 | 3 | 3 | 0 | 17 |
| 56 | 2 | 2 | 0 | 3 |
| 57 | 0 | 0 | 0 | 4 |
| 58 | 5 | 5 | 0 | 6 |
| 59 | 3 | 3 | 0 | 5 |
| 60 | 9 | 9 | 0 | 30 |
| 61 | 19 | 19 | 0 | 27 |
| 62 | 1 | 1 | 0 | 3 |
| 63 | 4 | 4 | 0 | 5 |
| 64 | 14 | 14 | 0 | 8 |
| 65 | 7 | 7 | 0 | 14 |
| 66 | 2 | 2 | 0 | 5 |
| 67 | 11 | 11 | 0 | 9 |
| 68 | 6 | 6 | 0 | 22 |
| 69 | 20 | 20 | 0 | 52 |
| 70 | 4 | 4 | 0 | 6 |
| 71 | 5 | 5 | 0 | 14 |
| 72 | 3 | 3 | 0 | 16 |
| 73 | 2 | 2 | 0 | 0 |
| 74 | 7 | 7 | 0 | 3 |
| 75 | 8 | 8 | 0 | 13 |
| 76 | 5 | 5 | 0 | 9 |
| 77 | 3 | 3 | 0 | 3 |
| 78 | 1 | 1 | 0 | 5 |
| 79 | 0 | 0 | 0 | 0 |
| 80 | 26 | 26 | 0 | 21 |
| 81 | 1 | 1 | 0 | 2 |
| 82 | 6 | 6 | 0 | 6 |
| 83 | 1 | 1 | 0 | 8 |
| 84 | 3 | 3 | 0 | 9 |
| 85 | 10 | 10 | 0 | 7 |
| 86 | 6 | 6 | 0 | 25 |
| 87 | 4 | 4 | 0 | 2 |
| 88 | 0 | 0 | 0 | 0 |
| 89 | 0 | 0 | 0 | 0 |
| 90 | 0 | 0 | 0 | 0 |
| 91 | 5 | 5 | 0 | 0 |
| 92 | 10 | 10 | 0 | 22 |
| 93 | 0 | 0 | 0 | 0 |

## Raeume mit 0 HD-Datei und groesste Gruppen ohne Bildquelle

Raeume mit 0 HD-Datei (28): 2, 4, 5, 6, 7, 8, 11, 17, 25, 27, 29, 38, 40, 41, 42, 44, 45, 46, 47, 48, 49, 50, 57, 79, 88, 89, 90, 93.
Davon getrennt: 23 Raeume ganz ohne Eintrag in
`object_map.json` (2, 4, 5, 6, 7, 8, 17, 25, 38, 40, 41, 42, 45, 46, 47, 48, 49, 50, 79, 88, 89, 90, 93) und 5
Raeume mit Eintrag, aber ohne jede Datei (11, 27, 29, 44, 57).

Die fuenf Raeume mit den meisten Namen ohne Bildquelle:
- Raum 69: 52 Namen ohne Bildquelle
- Raum 21: 32 Namen ohne Bildquelle
- Raum 60: 30 Namen ohne Bildquelle
- Raum 15: 29 Namen ohne Bildquelle
- Raum 31: 28 Namen ohne Bildquelle

## Ausgaben

- `abdeckung.py` (dieses Verzeichnis): ein Befehl, keine Parameter noetig.
- `abdeckung.csv`: eine Zeile je Raum 1..93 mit `erwartet`, `vorhanden`,
  `fehlend` (nur Namen mit 1x-Quelle), zusaetzlich `erwartet_state_files` und
  `fehlend_state_files` (Zaehlebene A), `fehlende_dateinamen`,
  `ohne_bildquelle` (Anzahl) und `namen_ohne_bildquelle` (Namen).
- `ABDECKUNG.md`: dieser Bericht.
- `reports/konform/BEFUND_ABDECKUNG.md`: Umsetzungsbericht mit Vorher/Nachher.
