# Objektquelle: wie viele der 790 Fehlenden haben ein Bild (IMAG)?

Reine Auswertung der Spieldaten (`COMI.LA0`-OBIM gegen die DOBJ-Liste
und `hd/objects`), kein Engine-Lauf, kein Build, keine Aenderung an
`hd/` oder an `config/object_map.json`. Basis: Branch
`fix/lane-b-objektquelle` von `origin/main` (`76986e13`, im Auftrag
belegt). Nur dieses Verzeichnis (`objektquelle.py`,
`objektquelle.csv`, `OBJEKTQUELLE.md`) gehoert zum Ergebnis.

## Reproduzierbarer Befehl

```
python3 reports/konform/objektquelle/objektquelle.py
```

Das Skript braucht NUTcracker-Abhaengigkeiten (`parse`, `numpy`) aus dem
Repo-venv; fehlen sie im aufgerufenen Python, startet es sich einmal mit
`venv/bin/python` neu (im Haupt-Repo; in dieser Lane:
`/opt/data/local/comi-hd-repo/venv/bin/python`). Genutzte Datei in
diesem Lauf: `/opt/data/local/comi-hd-repo/release/linux/game/COMI.LA0`.
Gesucht wird zuerst `release/linux/game/COMI.LA0`,
dann `game/COMI.LA0` im Checkout (der `paths.GAME_DIR`-Pfad aus
`scripts/paths.py:38`; in dieser Lane ist `game/` nicht angelegt,
deshalb greift die Haupt-Repo-Ablage), dann die bekannten Ablagen
im Haupt-Repo. Optional kann ein Pfad zu `COMI.LA0` als erstes
Argument uebergeben werden.

Ausgabe (Kopfzahlen, genau diese acht Zeilen zuerst):

```
Raeume geprueft: 93
OBIM gesamt (roh wie count_obim.py): 1522
OBIM mit IMAG (roh): 743
OBIM nur IMHD (roh): 779
Fehlend mit Bildquelle (IMAG): 49
Fehlend ohne Bildquelle (nur IMHD): 741
Fehlend mit+ohne: 790
Abweichung zu 790 fehlend aus objektliste.csv: 0
```

Dieselben Zahlen stehen in `objektquelle.csv` (eine Zeile je Raum
1..93): Summe `obim` ist 1522, Summe `obim_imag` ist 743, Summe
`obim_imhd_only` ist 779, Summe `dobj_erwartet` ist 1301, Summe
`hd_vorhanden` ist 511, Summe `hd_fehlend` ist 790, Summe
`fehlend_mit_bild` ist 49, Summe `fehlend_ohne_bild` ist 741.

## Antwort in einem Satz

Von den 790 fehlenden Dateien haben **49** im 8-Bit-Datensatz ein
Bild (`IMAG` im OBIM desselben Raums und desselben Objektnamens) und
**741** haben keines (nur `IMHD`-Kopf): 790 = 49 + 741, Abweichung 0.

## Definitionen

- Gepruefte Raeume sind 1..93.
- `obim`, `obim_imag`, `obim_imhd_only` (CSV) sind die **rohen** OBIM-
  Eintraege, gezahlt mit der Schleife aus `scripts/count_obim.py:28-37`
  (`ROOM`/`RMDA`-Element, `sputm.findall('OBIM', ...)`); `mit IMAG` heisst
  Kind-Tag `IMAG` vorhanden, `nur IMHD` heisst `IMHD` vorhanden und kein
  `IMAG` (Kind-Tags wie in `scripts/obim_liste.py:36`). Roh heisst: doppelte
  Eintraege werden mitgezaehlt (siehe Abschnitt Duplikate).
- DOBJ-Erwartung, `hd_vorhanden` und `hd_fehlend` kommen aus
  `reports/konform/objektliste/objektliste.csv` auf `origin/main`
  (Summen: erwartet 1301, vorhanden 511, fehlend 790) und werden im Skript
  gegen die echte `hd/objects`-Liste (982 Dateien) geprueft:
  0 Abweichungen (jede betroffene Datei einzeln: keine).
- Ein fehlendes Paar heisst `fehlend mit Bild`, wenn es im selben Raum
  einen OBIM mit demselben Namen (aus `read_imhd_v8`,
  `scripts/obim_liste.py:33`) und Kind `IMAG` gibt; `ohne Bild`, wenn es
  nur OBIMs mit `IMHD` ohne `IMAG` gibt; einen dritten Fall `fehlend ohne
  OBIM-Eintrag im Raum` gibt es in dieser Messung 0-mal (jede Zeile unten
  namentlich). Voraussetzung dafuer, dass der Namens-Join ueberhaupt
  traegt, wird unten geprueft: die OBIM-Namen je Raum und die DOBJ-Namen
  je Raum sind in allen 93 Raeumen dieselbe Menge (Abweichung der
  Mengen je Raum: 0 Raeume).

## Gepruefte vorhandene Werkzeuge (liefern diese Zahl nicht)

- `scripts/count_obim.py:30-39` zaehlt rohe OBIM je Raum (und die Summe
  1522), trennt aber nicht `IMAG`/`IMHD` und kennt weder DOBJ noch
  `hd/objects`. Die Roh-Summen oben sind genau seine Zaehling.
- `scripts/obim_liste.py:29-37` listet je Raum Name und Kind-Tags
  (also `IMAG` ja/nein je einzelnem OBIM), aber ohne Summen ueber
  Raeume und ohne DOBJ-/HD-Join; Aufruf mit einem Raum als Argument.
- `scripts/extract_all_raw.py:87-92` extrahiert Objekte ueber
  `read_objects` nach `{raum:04d}_{name}.png` und schreibt Dateien;
  es zaehlt keine OBIM nach `IMAG`/`IMHD` und fuehrt keine fehlenden
  DOBJ-Dateien gegen `hd/objects` ab.
- `scripts/asset_manifest.py:16` (und Zeilen 29-45) vergleicht
  `release/linux/hd` per SHA-256 mit `docs/asset-manifest.txt`, ohne
  Spieldaten, Raeume oder OBIM.

Darum ein neues Skript hier; es importiert die Aufrufe aus
`count_obim.py`/`obim_liste.py` (`open_game_resource`, `get_rooms`,
`sputm.findall('OBIM', ...)`, `read_imhd_v8`) und erfindet keinen
zweiten Parser.

## Kopfzahlen und die 790 (Kriterium 1 und 5)

| | Zahl |
|---|---|
| Raeume geprueft | 93 |
| OBIM gesamt (roh) | 1522 |
| OBIM mit IMAG (roh) | 743 |
| OBIM nur IMHD (roh) | 779 |
| DOBJ erwartet (objektliste.csv) | 1301 |
| davon in hd/objects vorhanden | 511 |
| davon fehlend | 790 |
| fehlend mit Bildquelle (IMAG) | 49 |
| fehlend ohne Bildquelle (nur IMHD) | 741 |
| fehlend ohne OBIM-Eintrag im Raum | 0 |
| Summe mit+ohne (+ohne OBIM) | 790 |
| Abweichung zu den 790 | 0 |

**Die 790 werden nicht ersetzt:** alt 790 fehlend = neu 49 mit
Bildquelle + 741 ohne Bildquelle. Ein Satz Erklaerung: Die 790
bleiben die ehrliche Gesamtzahl der DOBJ-Dateien ohne HD-Datei;
als naechste Batch-Zielzahl (Dateien mit vorhandener 8-Bit-
Bildquelle zum Upscalen) taugen davon aber nur die 49 mit `IMAG`,
weil die uebrigen 741 im selben Raum nur einen `IMHD`-Kopf ohne
Pixel haben. Anders gesagt: 1301 erwartet = 511 vorhanden + 49 mit
Bild + 741 ohne Bild.

Abweichungen je Raum (`hd_fehlend` gegen mit+ohne+ohne-OBIM) -
jede nichtnullige Zeile namentlich, sonst 0 Zeilen:

- (keine)

## Duplikate in der Roh-OBIM-Zaehling (warum roh != distinkt)

Die Schleife wie in `count_obim.py` sieht dieselben LFLFs in
6 Faellen zweimal (die `gid`s 1, 3, 6, 72, 92, 93 kommen je zweimal vor); in den
Raumen 1, 3, 72, 92 ist jeder OBIM genau doppelt vorhanden (insgesamt 221
ueberzaehlige Eintraege: 183 mit `IMAG`, 38 nur `IMHD`), und die
doppelten Eintraege sind paarweise identisch (Name, IMAG-Flag,
Size; 221 identische Gruppen, 0 verschiedene).
Darum gilt: roh 1522 OBIM = 1301 distinkte (Raum,Name)-Objekte + 221
Duplikate; roh 743 mit IMAG = 560 distinkte Namen mit IMAG + 183
Duplikate; roh 779 nur IMHD = 741 distinkte Namen nur IMHD + 38
Duplikate. Die CSV fuhrt beide Ebenen (roh: `obim*`, distinkt:
`obim_*_namen_distinkt`); die Einteilung der 790 laeuft ueber den
Namens-Join der fehlenden Datei, nicht ueber die Rohdifferenz,
und wird von den identischen Duplikaten nicht veraendert
(gemischte Namen mit IMAG- und IMHD-OBIM im selben Raum: 0).
OBIM ausserhalb der Raeume 1..93: 0 (keine).
Lesefehler (`read_imhd_v8` / fehlendes `IMHD`): 0.

Folge fuer Kriterium 3: `OBIM mit IMAG (roh) > vorhanden` ist in
27 Raumen wahr, davon 24 echte Kandidaten (unten) und 3 reine
Duplikat-Artefakte: 1, 3, 92 (dort uebersteigt die rohe IMAG-Zahl die
Zahl der vorhandenen Dateien, aber keine fehlende Datei hat eine
Bildquelle).

## Gegenprobe Raum 69 (Kriterium 2)

Raum 69: 64 OBIM (roh und distinkt), 13 mit IMAG, 51 nur IMHD,
64 DOBJ erwartet, 12 vorhanden, 52 fehlend; davon 1 mit Bild,
51 ohne Bild. Die eine Differenz (13 mit IMAG gegen 12 vorhandene
Dateien) ist namentlich: `0069_stancrypt-gate-shadow_0001.png` - dieser OBIM hat ein `IMAG`, aber
keine HD-Datei. Umgekehrt gibt es 0 vorhandene Dateien ohne
`IMAG` in Raum 69 (jede einzeln: keine), d. h. keine HD-Datei gehoert
zu einem Nur-IMHD-Objekt. Alle 13 IMAG-Objekte des Raums:

| Dateiname | Stand |
|---|---|
| 0069_coffin-nail-4_0000.png | vorhanden |
| 0069_generic-paper-object_0000.png | vorhanden |
| 0069_guybrushs-animation-coffin_0000.png | vorhanden |
| 0069_stancrypt-gate-shadow_0001.png | fehlend (mit Bildquelle) |
| 0069_stans-crypt-animation-coffin_0000.png | vorhanden |
| 0069_stans-crypt-cemetery-door_0000.png | vorhanden |
| 0069_stans-crypt-coffin-nails-1_0000.png | vorhanden |
| 0069_stans-crypt-coffin-nails-2_0000.png | vorhanden |
| 0069_stans-crypt-coffin-nails-3_0000.png | vorhanden |
| 0069_stans-crypt-desk-anim-object_0000.png | vorhanden |
| 0069_stans-crypt-guybrushs-coffin_0000.png | vorhanden |
| 0069_stans-crypt-stans-coffin_0000.png | vorhanden |
| 0069_stans-office_0000.png | vorhanden |

## Kandidaten fuer den naechsten Batch (Kriterium 3)

Raeume, in denen die Zahl der distinkten OBIM-Namen mit `IMAG`
groesser ist als `hd_vorhanden` (aequivalent: `fehlend_mit_bild > 0`):
**24 Raeume** mit zusammen **49 fehlenden Dateinamen** - das ist die
Kandidatenmenge. Die Dateinamen stehen in `objektquelle.csv` je Raum in
`fehlend_mit_bild_dateinamen` (und hier):

| Raum | IMAG-Namen distinkt | vorhanden | fehlend mit Bild | Dateinamen |
|---|---|---|---|---|
| 9 | 4 | 2 | 2 | 0009_cannon-treasure-door_0001.png;0009_ramrod-object_0001.png |
| 14 | 5 | 4 | 1 | 0014_fortbase-elaine-statue_0001.png |
| 15 | 19 | 14 | 5 | 0015_town-bush-plaque_0001.png;0015_town-ipecac-flower_0001.png;0015_town-ipecac-plaque_0001.png;0015_town-nature-trail-sign_0001.png;0015_town-warning-sign_0001.png |
| 16 | 9 | 6 | 3 | 0016_biscuit-cutter-object_0001.png;0016_maggot-biscuit-object_0001.png;0016_pie-pan-object_0001.png |
| 18 | 7 | 6 | 1 | 0018_offstage-wand_0001.png |
| 20 | 24 | 15 | 9 | 0020_spotlight-east-button_0001.png;0020_spotlight-master-lever_0001.png;0020_spotlight-north-button_0001.png;0020_spotlight-northeast-button_0001.png;0020_spotlight-northwest-button_0001.png;0020_spotlight-south-button_0001.png;0020_spotlight-southeast-button_0001.png;0020_spotlight-southwest-button_0001.png;0020_spotlight-west-button_0001.png |
| 21 | 11 | 6 | 5 | 0021_barber-int-chair-handle_0001.png;0021_barber-int-hairstyle-book_0001.png;0021_barber-int-paperweight_0001.png;0021_barber-int-scissors_0001.png;0021_barber-int-scissors-2_0001.png |
| 23 | 12 | 11 | 1 | 0023_clearing-b-keg_0001.png |
| 28 | 7 | 6 | 1 | 0028_brimbeach-gate_0001.png |
| 37 | 7 | 6 | 1 | 0037_lc-plank-rowboat_0001.png |
| 54 | 3 | 2 | 1 | 0054_shipwreck-beach-bottle_0001.png |
| 55 | 3 | 1 | 2 | 0055_mask-auger-object_0001.png;0055_village-measuring-cup_0001.png |
| 58 | 3 | 2 | 1 | 0058_firefly-cursed-ring_0001.png |
| 59 | 3 | 2 | 1 | 0059_ext-windmill-window_0001.png |
| 61 | 13 | 10 | 3 | 0061_hotel-bar-cushion_0001.png;0061_hotel-bar-recipe-book_0001.png;0061_hotel-bar-storeroom-door_0001.png |
| 66 | 2 | 1 | 1 | 0066_closet-portrait-nail_0001.png |
| 68 | 6 | 2 | 4 | 0068_chisel-2_0001.png;0068_chisel-3_0001.png;0068_dog-house-chisel_0001.png;0068_dog-house-mallet_0001.png |
| 69 | 13 | 12 | 1 | 0069_stancrypt-gate-shadow_0001.png |
| 71 | 3 | 2 | 1 | 0071_crakwall-crowbar_0001.png |
| 72 | 3 | 2 | 1 | 0072_morts-lantern_0001.png |
| 75 | 6 | 5 | 1 | 0075_eggbeach-egg_0001.png |
| 82 | 4 | 3 | 1 | 0082_snow-diorama-monkey-arm_0001.png |
| 84 | 3 | 2 | 1 | 0084_hang-diorama-rope_0001.png |
| 86 | 5 | 4 | 1 | 0086_pepper-mill_0001.png |

Zum Vergleich die rohe Lesart `obim_imag (roh) > hd_vorhanden`:
27 Raeume, davon die 3 Duplikat-Faelle oben mit 0 Kandidatendateien.

| Raum | IMAG roh | vorhanden | fehlend mit Bild | Einordnung |
|---|---|---|---|---|
| 1 | 8 | 4 | 0 | Duplikat-OBIM, keine fehlende Datei mit Bildquelle |
| 3 | 340 | 170 | 0 | Duplikat-OBIM, keine fehlende Datei mit Bildquelle |
| 9 | 4 | 2 | 2 | echte Kandidatendateien |
| 14 | 5 | 4 | 1 | echte Kandidatendateien |
| 15 | 19 | 14 | 5 | echte Kandidatendateien |
| 16 | 9 | 6 | 3 | echte Kandidatendateien |
| 18 | 7 | 6 | 1 | echte Kandidatendateien |
| 20 | 24 | 15 | 9 | echte Kandidatendateien |
| 21 | 11 | 6 | 5 | echte Kandidatendateien |
| 23 | 12 | 11 | 1 | echte Kandidatendateien |
| 28 | 7 | 6 | 1 | echte Kandidatendateien |
| 37 | 7 | 6 | 1 | echte Kandidatendateien |
| 54 | 3 | 2 | 1 | echte Kandidatendateien |
| 55 | 3 | 1 | 2 | echte Kandidatendateien |
| 58 | 3 | 2 | 1 | echte Kandidatendateien |
| 59 | 3 | 2 | 1 | echte Kandidatendateien |
| 61 | 13 | 10 | 3 | echte Kandidatendateien |
| 66 | 2 | 1 | 1 | echte Kandidatendateien |
| 68 | 6 | 2 | 4 | echte Kandidatendateien |
| 69 | 13 | 12 | 1 | echte Kandidatendateien |
| 71 | 3 | 2 | 1 | echte Kandidatendateien |
| 72 | 6 | 2 | 1 | echte Kandidatendateien |
| 75 | 6 | 5 | 1 | echte Kandidatendateien |
| 82 | 4 | 3 | 1 | echte Kandidatendateien |
| 84 | 3 | 2 | 1 | echte Kandidatendateien |
| 86 | 5 | 4 | 1 | echte Kandidatendateien |
| 92 | 12 | 6 | 0 | Duplikat-OBIM, keine fehlende Datei mit Bildquelle |

## Namens-Wiederverwendung (Kriterium 4)

Distinkte OBIM-Objektnamen insgesamt: 1301. Davon:

- Namen, die in einem Raum nur `IMHD` haben und in einem **anderen**
  Raum mit `IMAG` vorkommen: **0**.
- Namen, die **nirgends** ein `IMAG` haben: **741**.
- (Zusatz, erklaert die erste Zahl: Namen, die ueberhaupt in mehr als
  einem Raum vorkommen: 0; Namen mit irgendwo `IMAG`: 560.)

Die beiden geforderten Zahlen stehen getrennt da: 0 (nur IMHD hier,
IMAG dort) und 741 (nirgends IMAG). Weil kein Objektname in zwei
Raeumen vorkommt (0 Faelle), kann eine fehlende Datei ihre Quelle
nicht unter demselben Namen aus einem anderen Raum holen.

## Stichproben-Gegenprobe (sechs Raeume aus dem Auftrag)

Erwartet waren die Werte aus dem Auftrag; Abweichung des Skripts:
0 Raeume.

| Raum | OBIM | IMAG | IMHD-only | DOBJ erwartet | vorhanden | fehlend |
|---|---|---|---|---|---|---|
| 11 | 9 | 0 | 9 | 9 | 0 | 9 |
| 15 | 43 | 19 | 24 | 43 | 14 | 29 |
| 22 | 43 | 17 | 26 | 43 | 17 | 26 |
| 24 | 18 | 1 | 17 | 18 | 1 | 17 |
| 31 | 29 | 1 | 28 | 29 | 1 | 28 |
| 69 | 64 | 13 | 51 | 64 | 12 | 52 |

## Vorhandene HD-Dateien ohne IMAG

Alle 511 vorhandenen DOBJ-Dateien gehoeren zu Namen mit `IMAG` im
selben Raum; vorhandene Dateien zu Nur-IMHD-Objekten (oder ohne
OBIM-Eintrag): 0 (jede einzeln: keine).

## Tabelle je Raum

Spalten `obim*` sind roh (Duplikate enthalten, siehe oben);
`fehlend_mit_bild`/`fehlend_ohne_bild` sind die Namens-Join-Ergebnisse
je fehlender DOBJ-Datei aus `objektliste.csv`.

| Raum | OBIM | mit IMAG | nur IMHD | DOBJ erwartet | vorhanden | fehlend | mit Bild | ohne Bild |
|---|---|---|---|---|---|---|---|---|
| 1 | 10 | 8 | 2 | 5 | 4 | 1 | 0 | 1 |
| 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 3 | 340 | 340 | 0 | 170 | 170 | 0 | 0 | 0 |
| 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 9 | 15 | 4 | 11 | 15 | 2 | 13 | 2 | 11 |
| 10 | 43 | 42 | 1 | 43 | 42 | 1 | 0 | 1 |
| 11 | 9 | 0 | 9 | 9 | 0 | 9 | 0 | 9 |
| 12 | 24 | 4 | 20 | 24 | 4 | 20 | 0 | 20 |
| 13 | 9 | 1 | 8 | 9 | 1 | 8 | 0 | 8 |
| 14 | 22 | 5 | 17 | 22 | 4 | 18 | 1 | 17 |
| 15 | 43 | 19 | 24 | 43 | 14 | 29 | 5 | 24 |
| 16 | 29 | 9 | 20 | 29 | 6 | 23 | 3 | 20 |
| 17 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 18 | 23 | 7 | 16 | 23 | 6 | 17 | 1 | 16 |
| 19 | 25 | 9 | 16 | 25 | 9 | 16 | 0 | 16 |
| 20 | 27 | 24 | 3 | 27 | 15 | 12 | 9 | 3 |
| 21 | 38 | 11 | 27 | 38 | 6 | 32 | 5 | 27 |
| 22 | 43 | 17 | 26 | 43 | 17 | 26 | 0 | 26 |
| 23 | 21 | 12 | 9 | 21 | 11 | 10 | 1 | 9 |
| 24 | 18 | 1 | 17 | 18 | 1 | 17 | 0 | 17 |
| 25 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 26 | 15 | 3 | 12 | 15 | 3 | 12 | 0 | 12 |
| 27 | 5 | 0 | 5 | 5 | 0 | 5 | 0 | 5 |
| 28 | 17 | 7 | 10 | 17 | 6 | 11 | 1 | 10 |
| 29 | 5 | 0 | 5 | 5 | 0 | 5 | 0 | 5 |
| 30 | 14 | 5 | 9 | 14 | 5 | 9 | 0 | 9 |
| 31 | 29 | 1 | 28 | 29 | 1 | 28 | 0 | 28 |
| 32 | 18 | 5 | 13 | 18 | 5 | 13 | 0 | 13 |
| 33 | 10 | 3 | 7 | 10 | 3 | 7 | 0 | 7 |
| 34 | 4 | 1 | 3 | 4 | 1 | 3 | 0 | 3 |
| 35 | 10 | 5 | 5 | 10 | 5 | 5 | 0 | 5 |
| 36 | 28 | 3 | 25 | 28 | 3 | 25 | 0 | 25 |
| 37 | 8 | 7 | 1 | 8 | 6 | 2 | 1 | 1 |
| 38 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 39 | 20 | 15 | 5 | 20 | 15 | 5 | 0 | 5 |
| 40 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 41 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 42 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 43 | 1 | 1 | 0 | 1 | 1 | 0 | 0 | 0 |
| 44 | 3 | 0 | 3 | 3 | 0 | 3 | 0 | 3 |
| 45 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 46 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 47 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 48 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 49 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 50 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 51 | 2 | 2 | 0 | 2 | 2 | 0 | 0 | 0 |
| 52 | 20 | 13 | 7 | 20 | 13 | 7 | 0 | 7 |
| 53 | 14 | 4 | 10 | 14 | 4 | 10 | 0 | 10 |
| 54 | 9 | 3 | 6 | 9 | 2 | 7 | 1 | 6 |
| 55 | 18 | 3 | 15 | 18 | 1 | 17 | 2 | 15 |
| 56 | 4 | 1 | 3 | 4 | 1 | 3 | 0 | 3 |
| 57 | 4 | 0 | 4 | 4 | 0 | 4 | 0 | 4 |
| 58 | 8 | 3 | 5 | 8 | 2 | 6 | 1 | 5 |
| 59 | 7 | 3 | 4 | 7 | 2 | 5 | 1 | 4 |
| 60 | 34 | 4 | 30 | 34 | 4 | 30 | 0 | 30 |
| 61 | 37 | 13 | 24 | 37 | 10 | 27 | 3 | 24 |
| 62 | 4 | 1 | 3 | 4 | 1 | 3 | 0 | 3 |
| 63 | 9 | 4 | 5 | 9 | 4 | 5 | 0 | 5 |
| 64 | 16 | 8 | 8 | 16 | 8 | 8 | 0 | 8 |
| 65 | 21 | 7 | 14 | 21 | 7 | 14 | 0 | 14 |
| 66 | 6 | 2 | 4 | 6 | 1 | 5 | 1 | 4 |
| 67 | 16 | 7 | 9 | 16 | 7 | 9 | 0 | 9 |
| 68 | 24 | 6 | 18 | 24 | 2 | 22 | 4 | 18 |
| 69 | 64 | 13 | 51 | 64 | 12 | 52 | 1 | 51 |
| 70 | 10 | 4 | 6 | 10 | 4 | 6 | 0 | 6 |
| 71 | 16 | 3 | 13 | 16 | 2 | 14 | 1 | 13 |
| 72 | 36 | 6 | 30 | 18 | 2 | 16 | 1 | 15 |
| 73 | 2 | 2 | 0 | 2 | 2 | 0 | 0 | 0 |
| 74 | 7 | 4 | 3 | 7 | 4 | 3 | 0 | 3 |
| 75 | 18 | 6 | 12 | 18 | 5 | 13 | 1 | 12 |
| 76 | 11 | 2 | 9 | 11 | 2 | 9 | 0 | 9 |
| 77 | 6 | 3 | 3 | 6 | 3 | 3 | 0 | 3 |
| 78 | 6 | 1 | 5 | 6 | 1 | 5 | 0 | 5 |
| 79 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 80 | 31 | 10 | 21 | 31 | 10 | 21 | 0 | 21 |
| 81 | 3 | 1 | 2 | 3 | 1 | 2 | 0 | 2 |
| 82 | 9 | 4 | 5 | 9 | 3 | 6 | 1 | 5 |
| 83 | 9 | 1 | 8 | 9 | 1 | 8 | 0 | 8 |
| 84 | 11 | 3 | 8 | 11 | 2 | 9 | 1 | 8 |
| 85 | 10 | 3 | 7 | 10 | 3 | 7 | 0 | 7 |
| 86 | 29 | 5 | 24 | 29 | 4 | 25 | 1 | 24 |
| 87 | 4 | 2 | 2 | 4 | 2 | 2 | 0 | 2 |
| 88 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 89 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 90 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 91 | 5 | 5 | 0 | 5 | 5 | 0 | 0 | 0 |
| 92 | 56 | 12 | 44 | 28 | 6 | 22 | 0 | 22 |
| 93 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Offene Frage (nicht geraten)

Ob ein Objekt, das im 8-Bit-Datensatz nur `IMHD` hat (kein `IMAG`),
ueberhaupt eine HD-Datei braucht, ist eine Inhaltsfrage und hier
nicht entschieden: seine Pixel koennen aus einem Kostuem, aus einem
Objekt eines anderen Raums oder aus dem eingebackenen Hintergrund
kommen. Betroffen sind **741 fehlende Dateien (ebenso viele Objekte)
ohne Bildquelle**. Aus dieser Messung allein folgt nur:
im eigenen Raum gibt es dafuer kein `IMAG`, und unter demselben Namen
in einem anderen Raum gibt es auch keines (0 Wiederverwendungen,
siehe oben); Kostuem-/Hintergrund-Quellen unter anderem Namen sind
damit weder belegt noch ausgeschlossen. Diese 741 werden deshalb
nicht still aus der Zielzahl der 790 gestrichen, sondern als eigene,
noch zu entscheidende Menge ausgewiesen.

## Ausgaben

- `objektquelle.py` (dieses Verzeichnis): ein Befehl, keine Parameter noetig.
- `objektquelle.csv`: eine Zeile je Raum 1..93 mit den geforderten
  Spalten `raum,obim,obim_imag,obim_imhd_only,dobj_erwartet,hd_vorhanden,
  hd_fehlend,fehlend_mit_bild,fehlend_ohne_bild` sowie Zusatzspalten
  (distinkte Namen, Dateinamen je Klasse) zur Nachrechnung.
- `OBJEKTQUELLE.md`: dieser Bericht (vom Skript erzeugt).
