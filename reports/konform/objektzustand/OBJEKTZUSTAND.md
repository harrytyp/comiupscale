# Objektzustand: eigenes Frame oder nur Frame 0 fuer die 49 fehlenden `_0001`-Dateien?

Reine Auswertung der Spieldaten (`COMI.LA0`-OBIM/IMAG/WRAP/OFFS
gegen die 49 Kandidaten aus `objektquelle.csv`), kein Engine-Lauf,
kein Build, keine Aenderung an `hd/` oder an
`config/object_map.json`. Basis: Branch
`fix/lane-b-objektzustand` von `origin/main` (`51152a0a`). Nur
dieses Verzeichnis (`objektzustand.py`, `objektzustand.csv`,
`OBJEKTZUSTAND.md`, `index.html`, `pack/`) gehoert zum Ergebnis.

## Reproduzierbarer Befehl

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/objektzustand/objektzustand.py
```

Genutzte Datei in diesem Lauf: `/opt/data/local/comi-hd-repo/release/linux/game/COMI.LA0`. Das Skript liest die 49
Kandidaten (Raum, Name) aus
`reports/konform/objektquelle/objektquelle.csv`, Spalte
`fehlend_mit_bild_dateinamen`, und schreibt `objektzustand.csv`
(genau eine Zeile je Kandidat), diese Datei, `index.html` und
`pack/` (nur Klasse `eigenes_frame`).

Ausgabe (Kopfzahlen, genau diese Zeilen zuerst):

```
Kandidaten gelesen (objektquelle.csv): 49
eigenes_frame (OFFS >= 2): 0
nur_frame0 (OFFS == 1): 49
sonstige Klassen: 0
Summe eigenes_frame + nur_frame0: 49 (Abweichung zu 49 Kandidaten: 0)
_0000.png vorhanden: 49; _0000.png fehlt auch: 0
Kandidaten-PNGs in pack/: 0
hd/objects: 982 Dateien, md5(sortierte Liste) 51b63ba105d9e34841e07b3e0d139cdb -> 51b63ba105d9e34841e07b3e0d139cdb
ROOM OBJ: mit state>=2: 0
```

## Antwort in einem Satz

Von den 49 Kandidaten hat die Klasse `eigenes_frame` (OFFS >= 2) **0** und die Klasse `nur_frame0` (OFFS == 1) **49**: 49 = 0 + 49, Abweichung 0.

## Tabelle (Kriterium 1)

Spalten: Raum, Name, IMAG-Anzahl (`sputm.findall('IMAG', obim)`),
OFFS-Eintraege (Laenge der OFFS-Daten im WRAP des ersten IMAG,
geteilt durch 4; das ist die Frame-Zahl, die `getObjectImage`,
`scummvm/fork/engines/scumm/object.cpp:1470-1494`, mit
`READ_LE_UINT32(ptr + 4 + 4*state)` ohne Bereichspruefung
adressieren kann), Klasse. Namen und Raeume kommen aus
`objektquelle.csv`, Zeile fuer Zeile:

| Raum | Name | IMAG-Anzahl | OFFS-Eintraege | Klasse |
|---|---|---|---|---|
| 9 | cannon-treasure-door | 1 | 1 | nur_frame0 |
| 9 | ramrod-object | 1 | 1 | nur_frame0 |
| 14 | fortbase-elaine-statue | 1 | 1 | nur_frame0 |
| 15 | town-bush-plaque | 1 | 1 | nur_frame0 |
| 15 | town-ipecac-flower | 1 | 1 | nur_frame0 |
| 15 | town-ipecac-plaque | 1 | 1 | nur_frame0 |
| 15 | town-nature-trail-sign | 1 | 1 | nur_frame0 |
| 15 | town-warning-sign | 1 | 1 | nur_frame0 |
| 16 | biscuit-cutter-object | 1 | 1 | nur_frame0 |
| 16 | maggot-biscuit-object | 1 | 1 | nur_frame0 |
| 16 | pie-pan-object | 1 | 1 | nur_frame0 |
| 18 | offstage-wand | 1 | 1 | nur_frame0 |
| 20 | spotlight-east-button | 1 | 1 | nur_frame0 |
| 20 | spotlight-master-lever | 1 | 1 | nur_frame0 |
| 20 | spotlight-north-button | 1 | 1 | nur_frame0 |
| 20 | spotlight-northeast-button | 1 | 1 | nur_frame0 |
| 20 | spotlight-northwest-button | 1 | 1 | nur_frame0 |
| 20 | spotlight-south-button | 1 | 1 | nur_frame0 |
| 20 | spotlight-southeast-button | 1 | 1 | nur_frame0 |
| 20 | spotlight-southwest-button | 1 | 1 | nur_frame0 |
| 20 | spotlight-west-button | 1 | 1 | nur_frame0 |
| 21 | barber-int-chair-handle | 1 | 1 | nur_frame0 |
| 21 | barber-int-hairstyle-book | 1 | 1 | nur_frame0 |
| 21 | barber-int-paperweight | 1 | 1 | nur_frame0 |
| 21 | barber-int-scissors | 1 | 1 | nur_frame0 |
| 21 | barber-int-scissors-2 | 1 | 1 | nur_frame0 |
| 23 | clearing-b-keg | 1 | 1 | nur_frame0 |
| 28 | brimbeach-gate | 1 | 1 | nur_frame0 |
| 37 | lc-plank-rowboat | 1 | 1 | nur_frame0 |
| 54 | shipwreck-beach-bottle | 1 | 1 | nur_frame0 |
| 55 | mask-auger-object | 1 | 1 | nur_frame0 |
| 55 | village-measuring-cup | 1 | 1 | nur_frame0 |
| 58 | firefly-cursed-ring | 1 | 1 | nur_frame0 |
| 59 | ext-windmill-window | 1 | 1 | nur_frame0 |
| 61 | hotel-bar-cushion | 1 | 1 | nur_frame0 |
| 61 | hotel-bar-recipe-book | 1 | 1 | nur_frame0 |
| 61 | hotel-bar-storeroom-door | 1 | 1 | nur_frame0 |
| 66 | closet-portrait-nail | 1 | 1 | nur_frame0 |
| 68 | chisel-2 | 1 | 1 | nur_frame0 |
| 68 | chisel-3 | 1 | 1 | nur_frame0 |
| 68 | dog-house-chisel | 1 | 1 | nur_frame0 |
| 68 | dog-house-mallet | 1 | 1 | nur_frame0 |
| 69 | stancrypt-gate-shadow | 1 | 1 | nur_frame0 |
| 71 | crakwall-crowbar | 1 | 1 | nur_frame0 |
| 72 | morts-lantern | 1 | 1 | nur_frame0 |
| 75 | eggbeach-egg | 1 | 1 | nur_frame0 |
| 82 | snow-diorama-monkey-arm | 1 | 1 | nur_frame0 |
| 84 | hang-diorama-rope | 1 | 1 | nur_frame0 |
| 86 | pepper-mill | 1 | 1 | nur_frame0 |

Summe: `eigenes_frame` = 0, `nur_frame0` = 49, Summe 49; Abweichung zu den 49 Kandidaten: 0. Kandidaten ohne OBIM-Eintrag im Raum: 0.
Doppelte OBIM-Eintraege zu Kandidaten (doppelte LFLF, z. B. Raum 72): 1; davon mit abweichender (IMAG/OFFS-)Zaehlung: 0.
Zusatzspalten in `objektzustand.csv`: Dateiname, OFFS-Laenge in
Byte, WRAP-Kinder (OFFS + Frame-Chunks), `_0000`-Dateiname und ob
sie in `hd/objects` vorhanden ist, Kandidatendatei und die
Alpha-Abweichung je Kandidatendatei.

## Kandidatenpack (Kriterium 2)

Klasse `eigenes_frame`: **0** Objekte. Erzeugte Kandidatendateien unter `pack/`: **0** (Anzahl = Klassenzahl, Abweichung 0). Jede waere 4x mit `scripts/upscale_esrgan.py` (`--input`, `--output`) und `models/RealESRGAN_x4plus_anime_6B.pth` hochskaliert, Alpha bitgleich zur 8-Bit-Maske (nur 0/255, 4x NEAREST) wie in `reports/konform/BEFUND_44p.md`; das Skript zaehlt die Alpha-Abweichungen je Datei nach diesem Mass.

- (keine)

Alpha-Abweichungen je Datei (Pixel ungleich 4x-NEAREST-8-Bit-Maske):

- (keine Kandidatendatei)

Summe der Alpha-Abweichungen: 0.

## Klasse nur_frame0 und die `_0000`-Datei (Kriterium 3)

Klasse `nur_frame0`: **49** Objekte, keine Datei erzeugt. Von den 49 Kandidaten ist die `_0000.png` desselben Objekts im Pack (`hd/objects`) bei **49** vorhanden; bei **0** fehlt auch die `_0000.png` (beide Zahlen getrennt). Innerhalb der Klasse `nur_frame0`: `_0000.png` vorhanden 49, fehlt auch 0.

Kandidaten, deren `_0000.png` fehlt (namentlich): (keine).

## Zustands-Offset und hd_state.log (Kriterium 4)

Selbst nachgezaehlt in `/opt/data/local/comi-hd-repo/hd_state.log`: 60653 Zeilen, 547 mit `ROOM OBJ:`; Verteilung state=0: 516, state=1: 31; Zeilen mit `ROOM OBJ:` und `state>=2`: **0**.

Daraus folgt fuer die 49 nichts Belegbares ueber einen erreichten Pack-Zustand `_0001`: In diesem (vorhandenen) Log kommt `state=2` nicht vor, also ist nur belegt, dass dieser Lauf keinen `ROOM OBJ:`-Eintrag mit `state>=2` festgehalten hat; ob das Spiel ueberhaupt einen Zustand erreicht, der nach `hdPackState` (`scummvm/fork/engines/scumm/gfx.cpp:2045-2056`, fuer Version 8 eins abgezogen) als Pack-Datei `_0001` angefragt wird (also Spielzustand 2), folgt daraus nicht und wird hier nicht behauptet.

## Unberuehrt (Kriterium 5)

| Pruefung | vorher | nachher |
|---|---|---|
| `hd/objects` Dateien | 982 | 982 |
| `hd/objects` md5 ueber sortierte Dateiliste | `51b63ba105d9e34841e07b3e0d139cdb` | `51b63ba105d9e34841e07b3e0d139cdb` |
| `config/object_map.json` md5 | `81529b1cdd684cce53345546c2718e93` | `81529b1cdd684cce53345546c2718e93` |

Die beiden md5-Werte sind vorher/nachher identisch (ja); `config/object_map.json` ist unveraendert (ja).

## Vergleichsseite (Kriterium 6)

`index.html` in diesem Verzeichnis: ein Bildpaar je erzeugter Kandidatendatei (8-Bit-Ausschnitt gegen HD, 3x naechster Nachbar), 0 Bildpaar(e) bei 0 Kandidatendatei(en).

## Offene Frage (nicht geraten)

Ob das Spiel einen Zustand erreicht, der als Pack-Datei `_0001` angefragt wird (nach `hdPackState` also Spielzustand 2), ist aus dem vorhandenen Log **nicht belegt**: dort kommt `state=2` nicht vor (siehe oben). Beantworten wuerde es nur ein Lauf, der einen Kandidaten in Spielzustand 2 bringt und genau die Zeile
`ROOM OBJ: ... state=2 ... name=<kandidatenname>` (mit Raum-/
Objektangabe, z. B. Raum 9, `cannon-treasure-door`, obj=275) im
Log hinterlaesst; ohne eine solche Zeile fuer irgendeinen der 49 Namen ist die Wirkung der fehlenden `_0001`-Dateien offen und wird hier nicht behauptet. Ebenso offen, ohne eine solche Zeile: ob die Klasse `nur_frame0` ueberhaupt je als `_0001` angefragt wird, denn ihr 8-Bit-Bild ist nur Frame 0 (dessen HD-Datei `_0000` liegt bei 49 der 49 Kandidaten bereits im Pack).

## Empfehlung

Nach dieser Messung bleibt als Batch-Zielzahl aus den 49 **eigenes_frame = 0** uebrig, und die 49 sind fuer den Batch keine eigene Kunst-Arbeit: 49 haben nur Frame 0 (dessen `_0000.png` im Pack liegt) und 0 ein eigenes Frame 1 als Kandidat (siehe `pack/`).
