# BEFUND 51g – Raum 13: Cel 19 Originalinhalt oder HD-Zuordnungsfehler?

**Status:** 8-Bit-Gegenprobe und Cel-Folge aus den vorhandenen Dumps/Logs vollstaendig
gemessen (Lauf g). Keine Engine gestartet, kein Build, `hd/` unveraendert, keine PPMs
committet. Rohdaten aus Lauf f2 unter `reports/konform/issue51f/`.

Reproduktion:

```
python3 reports/konform/issue51g/eightbit.py     # -> eightbit.csv, eightbit.json
python3 reports/konform/issue51g/cel_sequence.py # -> cel_sequence.json
python3 reports/konform/issue51g/per_cel.py      # -> per_cel.json (HD- vs 8-Bit je Cel)
```

## 1. 8-Bit-Gegenprobe (entscheidend)

**Messaufbau.** Dieselbe Flaeche wie in BEFUND_51f, aber im 640x480-`r`-Dump:
`(304,227)-(368,296)` halboffen = 64x69 px (halbe HD-Koordinaten `608,455/736,591`).
Luma = Mittel `0.299R+0.587G+0.114B` (identisch zu `measure.py`). Die `r`-Dumps sind
das echte 8-Bit-Original: `gfx.cpp:5433` schreibt fuer jedes Bild
`hdDumpReference(rpath, vs->getBasePtr(...))`, und `vs` wird im HD-Pfad nur lesend
benutzt (`vs->getBasePtr` erscheint ausschliesslich als `const uint8 *`, z. B.
`gfx.cpp:3458`, `:3495`, `:3602`, `:5433`). Groesse: alle 200 `r`-Dumps **640x480**
(`eightbit.json:r_sizes`), Gegenstueck zu den 200 `h`-Dumps 1280x960.

**Kanten.** Kante zu `frames.csv`-`F` = |Luma(`r[F-1]`) − Luma(`r[F-2]`)|, also
derselbe Uebergang, den BEFUND_51f in HD gemessen hat (Bildinhalt = Dump `F-1`).
Ueber alle 199 Kanten im 8-Bit:

| Groesse (8-Bit) | Wert |
|---|---:|
| Median | 0,1188 |
| MAD | 0,0588 |
| Schwelle Median+3·MAD | 0,2953 |
| Min / Max | 0,0000 / 0,3587 |

Zum Vergleich HD (aus BEFUND_51f): Median 0,4436, MAD 0,3276, Schwelle 1,4264.

**An den 21 HD-Sprung-Frames bleibt das 8-Bit ruhig.** Keine der 21 8-Bit-Kanten
uebersteigt die 8-Bit-Schwelle 0,2953; die groesste ist 0,2846. Die 9 grossen
HD-Spruenge (frames.csv-`F`; Log-F ist jeweils `F-1`):

| F (frames.csv) | Uebergang | HD-|ΔLuma| | 8-Bit-|ΔLuma| | 8-Bit / HD |
|---:|---|---:|---:|---:|
| 7  | 67→19 | 25,4963 | 0,0539 | 0,002 |
| 10 | 19→57 | 26,7894 | 0,1188 | 0,004 |
| 55 | 67→19 | 25,4963 | 0,0539 | 0,002 |
| 58 | 19→57 | 26,7894 | 0,1188 | 0,004 |
| 103| 67→19 | 25,4963 | 0,0539 | 0,002 |
| 106| 19→57 | 26,7894 | 0,1188 | 0,004 |
| 151| 67→19 | 25,4963 | 0,0539 | 0,002 |
| 154| 19→57 | 26,7894 | 0,1188 | 0,004 |
| 199| 67→19 | 25,4963 | 0,0539 | 0,002 |

Ueber alle 21 HD-Spruenge: 8-Bit-|Δ| min 0,0000 / Median 0,0539 / max 0,2846
(`eightbit.json:per_jump`). Das 8-Bit springt an keiner Stelle auch nur annaehernd
so wie HD (Faktor 0,002–0,09). Beispiel F=7: HD-Luma faellt 119,33 → 93,83, das
8-Bit bleibt 94,61 → 94,67. **Die 48er-Periode ist auch im 8-Bit exakt:**
`r_luma(F) == r_luma(F+48)` fuer alle pruefbaren F, **0 Brueche**; z. B. F=4…8 =
94,3596/94,4537/94,6147/94,6686/94,8240 identisch bei F=52…56 und F=196…200.

**Befund:** Der Cel-Wechsel ist im 8-Bit-Original unsichtbar (|Δ| ≤ 0,28 gegen
HD 25,50/26,79). Die sichtbaren Spruenge sind **reine HD-Ebene**, nicht
Originalinhalt.

## 2. Cel-Folge vollstaendig

Aus `run/hd_state.log`: **400 DRAW-Zeilen** fuer actor=17, `F=0…399` lueckenlos, genau
eine pro Frame (`cel_sequence.json:contiguous`). 46 verschiedene Cel-Werte.

**48er-Periode belegt:** `cel(F) == cel(F+48)` fuer alle 352 pruefbaren F, **0 Brueche**
(`cel_sequence.json:period48_ok=true, period48_breaks=[]`). Der erste Zyklus `F=0…47`
als Run-Laengen:

```
2x1, 80x1, 76x1, 72x1, 68x1, 67x1, 19x3, 57x1, 54x1, 52x1, 51x1, 49x1,
44x1, 43x1, 42x1, 41x1, 40x1, 39x1, 35x1, 36x1, 37x1, 38x1, 46x1, 48x1,
50x1, 53x1, 55x1, 56x1, 58x1, 59x1, 60x1, 64x1, 65x1, 66x1, 69x1, 70x1,
71x1, 73x1, 74x1, 75x1, 77x1, 78x1, 79x1, 81x1, 82x1, 83x1
```

Der Zyklus wiederholt sich 8-mal voll (F=0…383) plus 16 Frames; `19` steht in jedem
Zyklus genau **3-mal hintereinander** (F=6,7,8; 54,55,56; …), alle anderen Cels
1-mal. Deshalb die 400er-Zaehlung: `19` = 27 (9 Zyklen à 3), die meisten anderen 8,
die zyklusgrenzen-nahen (2, 43, 44, 49, 51, 52, 54, 57, 67, 68, 72, 76, 80) 9.

**Cel-Wert und Frame-Anzahl (alle 400):**

```
2:9  19:27  35:8  36:8  37:8  38:8  39:8  40:8  41:8  42:8  43:9  44:9
46:8  48:8  49:9  50:8  51:9  52:9  53:8  54:9  55:8  56:8  57:9  58:8
59:8  60:8  64:8  65:8  66:8  67:9  68:9  69:8  70:8  71:8  72:9  73:8
74:8  75:8  76:9  77:8  78:8  79:8  80:9  81:8  82:8  83:8
```

Maximal angefragter Cel ist **83**; die 9 grossen Spruenge sitzen genau auf den
Zyklusnaehten `67 → 19x3 → 57` (frames.csv-F 7 und 10 usw.).

**Korrektur zur Auftragsangabe:** BEFUND_51f nennt die Kanten „F 6/9, 54/57, …“;
das ist die **Log-F-Nummer** des Zielbildes. In der hier verwendeten `frames.csv`
traegt die Spalte `F` wegen `F=dump+1` die Nummer **7/10, 55/58, 103/106, 151/154,
199**. Gemeint ist derselbe Uebergang (Log-F 6 = Cel 19). Die 5×`67→19` und
4×`19→57` stimmen; die Label-Differenz ist nur die 1-basierte frames.txt-Nummer.

## 3. Anfrage-Seite (statisch, nur gelesen)

Der Cel-Index kommt **direkt aus dem AKOS-Kostuem-Code des Spiels**, nicht aus einem
separaten HD-Zaehler:

- `akos.cpp:394` (Einzel-Limb) und `akos.cpp:458` (DrawMany/Sub-Cel) schreiben
  `_hdLimbCel[limb] = (code & AKC_CelMask)` bzw. `= subCel` aus dem AKOS-Programm,
  waehrend genau dieser Cel in die 8-Bit-Flaeche gemalt wird. Das ist die
  Spiel-Cel-Nummer.
- `gfx.cpp:3928` liest `firstCel = a->_hdLimbCel[0]`, `gfx.cpp:3953`
  `int cel = a->_hdLimbCel[li]`, und `gfx.cpp:4054` ruft damit
  `_hdCostumeManager->loadCostume(a->_costume, cel, ...)`. Die DRAW-Zeile
  (`gfx.cpp:4234`) gibt genau dieses `cel` aus — die 400 Log-Zeilen sind also die
  angefragten Spiel-Cels.
- Der Dateiname ist 1:1 dieselbe Zahl: `hd_costume_manager.cpp:73`
  `..._aframe_%d.png` mit `frame`; die Registrierung parst `frame` aus dem Namen
  (`:323–327`); `hasCostume` sucht zuerst `key.frame = frame` direkt (`:368–376`)
  und wuerfelt **nur** modulo, wenn die exakte Nummer fehlt (`:384–390`).

**Nummerierung ist vollstaendig und direkt.** Der HD-Pack hat **84** Assets
`LFLF_0013_AKOS_0063_aframe_0.png … _83.png` (0…83). Das Spiel fragt in den 400
Frames maximal **cel 83** an; alle 46 vorkommenden Cels liegen in 0…83. Damit greift
der Direktpfad, **kein** Modulo-Wrap. aframe-Nummer = Spiel-Cel-Nummer, ohne
Versatz. Das Spiel fragt Cel 19 wirklich an (DRAW-Zeile `cel=19`), Cel 19 ist also
kein Artefakt der HD-Zuordnung.

*Nicht gemessen:* die tatsaechliche Cel-Gesamtzahl von Kostuem 0063 in den
Original-Spieldaten wurde nicht dekodiert. Belegt ist nur: Spiel fragt bis Cel 83
an, HD-Pack hat genau die 84 Dateien 0…83.

## 4. Urteil und Fix-Ort

**Cel 19 ist Originalinhalt** (der AKOS-Code fragt ihn an, aframe==Cel, keine
Nummerierungs-Luecke), aber **der sichtbare Luma-Sprung ist ein HD-Fehler**: das
8-Bit-Original bleibt an allen 21 HD-Sprungframes ruhig (|Δ| ≤ 0,28, Median 0,05),
waehrend HD um 25,50/26,79 springt. Da Cel-Auswahl (Spiel-Cel) und Nummerierung
(aframe==Cel, 84=0…83) belegt korrekt sind, liegt der Fehler im **Export**: die
grossen Frames (67, 57 und praktisch alle Cels ausser 19) sind im HD-Bild
systematisch **+18,99…+29,46 Luma heller** als das 8-Bit-Original
(`per_cel.json`, `per_cel.py`); nur Cel 19 trifft das Original (HD−8Bit = −0,82).
Die grossen Assets `aframe_57` (2528x1396) und
`aframe_67` (2516x1288) sind zu ~91 % alpha-0 und in diesen transparenten Pixeln
zu 99,99 % weiss (opaque Mittel ~184/202/200) — der aus BEFUND_51 bekannte
Weiss-Saum der Exporte. Nicht Cel 19 „einschieben“, sondern den **Export der
grossen Cels 67/57** (transparente Pixel ohne Weiss, Inhalt wie im 8-Bit) korrigieren.
Keine Engine-Aenderung, kein Asset-Tausch in diesem Lauf.

## 5. Abweichungen / Grenzen

- Keine Engine gestartet, kein Build; alles aus den 200 `h`/`r`-Dumps und
  `run/hd_state.log`.
- `frames.csv`-`F` ist gegenueber der Log-F-Nummer um +1 verschoben (siehe Abschnitt 2);
  die 8-Bit-Messung ist exakt auf diese frames.csv-Kanten bezogen.
- Die 8-Bit-Aussage ist eine Flaeche (64x69 px), kein Vollbildvergleich; sie ist aber
  genau die Flaeche, in der HD springt.

