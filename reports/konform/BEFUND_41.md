# BEFUND 41 – Temporäres Verschwinden von Bildteilen (Huhn, Guybrush-Haar)

Stand 2026-12-04, Branch `fix/lane-c41` auf `origin/main` dca5cdd2.
Nur Messung und geprüfte Kandidaten. Kein Produktionsasset getauscht, kein Laufzeitfix behauptet.

## 1. Kandidatenpack gegen Produktionspack gemessen

Daten: `reports/konform/issue41/messung_kandidaten.csv`,
Werkzeug `reports/konform/issue41/measure_cand41.py`, Log `measure_cand41.log`.
Verglichen wurde jedes der 44 PNGs in `reports/konform/issue41/kandidatenpack/`
mit der gleichnamigen Datei in
`/opt/data/local/comi-hd-repo/comi-hd-final/hd/costumes/`.

Gezählt auf Roh-Cel-Masse (Roh-Cel aus `dumps/LECF_0001/LFLF_0014`, HD-Alpha
über TRANSPOSE+NEAREST zurückgeführt). „Loch“ = Roh-Cel deckt
(`raw != 0 && raw != 255`), HD-Alpha ist 0.

| Kandidat | Dateien | Loch vorher | Loch nachher | geändert | hinzugefügt | begründet | unbegründet | entfernt |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LFLF 14 / AKOS 68 | 15 | 52334 | 0 | 64035 | 52334 | 52334 | 0 | 0 |
| LFLF 14 / AKOS 70 | 27 | 101814 | 0 | 120406 | 101814 | 101814 | 0 | 0 |
| LFLF 1 / AKOS 2 | 2 | 1650 | 0 | 2107 | 1650 | 1650 | 0 | 0 |
| **Summe** | **44** | **155798** | **0** | **186548** | **155798** | **155798** | **0** | **0** |

- Alle 44 Dateien ändern sich; alle 155798 hinzugefügten Pixel liegen dort, wo das
  Roh-Cel deckt und die HD-Farbe hell ist (`luma >= 100`). Kein hinzugefügtes Pixel
  ausserhalb dieser Bedingung, kein entferntes Alpha.
- Alpha-0-Fläche über alle 44 Dateien: 316593 -> 160795 Pixel. Die verbleibenden
  160795 Alpha-0-Pixel sind absichtlich transparent (Roh-Cel transparent/schwarz,
  bzw. Schatten).
- Restrisiko, gemessen: von den 186548 geänderten Roh-Pixeln sind 30750 bereits
  vorher teiltransparent (1..254) und werden auf 255 gesetzt. Das ist mehr als die
  reine Lochfüllung und kann Kanten begradigen. Es ist kein Produktionsfix, nur ein
  Kandidat.

Beispielhafte HD-Werte für `LFLF_0014_AKOS_0068_aframe_4.png`: Alpha-0 vorher
114669, nachher 59760; hinzugefügt 57626 HD-Pixel; 22686 vorher teiltransparente
Pixel werden auf 255 gesetzt. Der Roh-Cel-Messwert für dieselbe Datei ist
Loch 3518 -> 0.

## 2. Raum aus den Screenshots

Homographie der Screenshots gegen `hd/backgrounds/bg_0014.png` (5984x1920),
Werkzeug `reports/konform/issue41/geo41b.py`:

| Screenshot | Inlier | Skala | Spielecken TL/TR/BL/BR (Spielkoordinaten) | Crop |
|---|---:|---:|---|---|
| `shot1.png` | 230 | 0.999 | (952.7,93.4)/(1463.9,93.7)/(953.3,472.9)/(1465.0,472.6) | 511.1 x 379.4 |
| `shot2.png` | 2020 | 1.001 | (388.8,-0.1)/(1026.0,-0.1)/(389.1,476.9)/(1025.8,476.9) | 637.2 x 477.0 |

Die im Vorlauf geloggten Zahlen (2035x1523 bzw. 2550x1903, TL 952.7 usw.) sind
HD-Background-Pixel; der Screenshot liegt dort 1:1 auf dem HD-Background. Geteilt
durch den Faktor 4 ergeben sich die Spielkoordinaten oben. Beide Crops liegen
innerhalb von Raum 14: `docs/HD_MANIFEST_SPEC.md` führt `0014 fortbase` mit
1496x480 (HD 5984x1920). Damit ist der Raum **14 (fortbase)** belegt, nicht geraten.

Raum 14 enthält in `dumps/LECF_0001/LFLF_0014/` die Kostüme AKOS 67..74;
die Kandidaten betreffen AKOS 68 und 70. Diese Framefolgen werden im
Kandidatenwerkzeug als Hennen geführt. Unabhängig über Objektnamen belegt ist das
hier nicht; die gemessene Füllfarbe der Löcher ist beige (z. B. 245/222/172 für
AKOS 68 Frame 4), passend zum Hennenkörper. Die Homographie sagt also einen Raum,
in dem die Kandidaten-Hennen liegen; sie beweist nicht, dass genau die fehlende
Henne aus dem Issue dieselbe Textur ist.

Vorher/Nachher mit NEAREST 4x:
`reports/konform/issue41/huhn_vorher_nachher_zoom4.png`
(AKOS 68 Frame 4, AKOS 70 Frame 0, zusätzlich AKOS 2 Frame 129 für das Haar;
linke Spalte Produktionspack, rechte Spalte Kandidat, Hintergrund als Schachbrett).

## 3. Was offen bleibt

- Kein Laufzeit-A/B in diesem Lauf: die Kandidaten liegen nur unter
  `reports/konform/issue41/kandidatenpack/`, der Produktionspack ist unverändert.
- Hypothese A (fehlende Deckung in der HD-Kostümtextur) ist für die 44 Dateien
  belegt. Ob dieselbe Ursache das *temporäre* Verschwinden im Spiel erzeugt, ist
  nicht gemessen. Dafür wäre eine Frame-Dump-Serie im Raum mit dem Kandidatenpack
  nötig (Hypothese B), die hier aus Zeitgründen nicht lief.
- Die Kandidaten sind damit eine geprüfte Liste mit Zahlen, kein freigegebener Fix.
