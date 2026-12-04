# Befund Issue #25, Befund 3 — senkrechter Versatz in hohen Räumen

Stand: Raum 77 gemessen. Die Zahlen sind reproduzierbar, die Aussage daraus war
falsch (Messfehler der Vorlage, siehe Abschnitt "Korrektur"). 79 und 82 folgen.

## Messaufbau

- Fahrbefehl je Raum (Display :99, kein zweiter scummvm):
  `bash reports/konform/issue25b/run_one.sh <raum> 90`
  Das setzt `HD_SCROLL_TEST=1 HD_AUTO_SHOTS=1`, fährt den Raum mit der Kamera
  waagerecht und (bei hohen Räumen) senkrecht durch und legt je Komposition ein
  Paar `hd_refscan/rNNN_raumN_camX.ppm` (8-Bit-Ausschnitt 640x480) und
  `hd_scan/sNNN_raumN_camX.ppm` (HD-Komposition 1280x960, 2x) ab.
- Auswertung je Raum:
  `python3 reports/konform/issue25b/measure_y.py reports/konform/issue25b/roomN reports/konform/issue25b/roomN/messung.csv`
  `measure_y.py` importiert `analyse_pair` aus `harness/ab_scroll.py`; der
  Versatz kommt aus `best_shift` (Kreuzkorrelation, ganzer Suchbereich). Angegeben
  sind `dy`/`dx` in HD-Pixeln (1 HD-px = 0.5 Achtbit-px), `drift_y` = dy(letztes) -
  dy(erstes), `guete_mit` = mittlere Korrelationsgüte.
- Ein Raum gilt nur mit mindestens 3 Paaren als gemessen.

## Raum 77 (640x987)

Fahrt: `bash reports/konform/issue25b/run_one.sh 77 90` — rc=124 (timeout nach 90 s),
65 Paare (65 `hd_scan`, 65 `hd_refscan`). Auswertung wie oben.

| Größe | Wert |
|---|---|
| Bildpaare | 65 |
| versatz_max y (Betrag) | 232 HD-px |
| drift_y (letztes − erstes) | +232 HD-px |
| versatz_max x (Gegenprobe) | 0 HD-px |
| dy erstes / letztes Bild | 0 / +232 |
| mittlere Güte | 4.44 |

Verlauf: Bild 0–35 `dy=0`, ab Bild 36 wächst `dy` in Schritten von 8 HD-px
(8,16,24,…,232) bis zum letzten Bild; `dx` bleibt durchgehend 0. Die Kamera
dieses Raums fährt nur senkrecht (Raumbreite 640 = Bildschirmbreite, `maxCam=0`,
daher `camX=320` in allen Dateinamen). Ob `dy` der Kamera 1:1 folgt, ist offen;
sicher ist nur, dass er wächst, und zwar aus dem falschen Grund (siehe unten).

## Korrektur: der wachsende dy ist ein Messfehler der Vorlage

`HD_AUTO_SHOTS` schreibt die 8-Bit-Vorlage ab Zeile 0 des Puffers:

```
gfx.cpp:4989   int refW = MIN(_screenWidth, (int)vs->w - (int)vs->xstart);
gfx.cpp:4990   int refH = MIN(_screenHeight, (int)vs->h);
gfx.cpp:4995   hdDumpReference(rpath, (const byte *)vs->getBasePtr(0, 0), ...)
```

In Raum 77 ist der Puffer raumhoch (640x987), Zeile 0 ist also die Raumkante und
nicht der Anfang des sichtbaren Fensters (`_screenTop`). Belege:

- `r036` und `r064` sind byte-identisch, md5 `df337415412643a251682d63b61b7e76`.
  Die Vorlage steht still, obwohl die Kamera läuft.
- Die HD-Komposition wandert zwischen denselben Bildern um 224 HD-px nach unten
  (eigene SAD-Rechnung über `s036`/`s064`, Suchbereich ±400, beste Verschiebung
  +224 bei mittlerer Restdifferenz 2,0).

Damit ist `dy` der Weg, den die HD-Ebene gegen eine stehende Vorlage macht, und
nicht der Fehler der HD-Ebene. Der Pfad `HD_DUMP_SEQ` macht es seit längerem
richtig und trägt denselben Befund im Kommentar: `gfx.cpp:5123-5131` liest
`vs->getBasePtr(sdX, sdTop)`.

## Aussage

Befund 3 bleibt OFFEN und ungemessen. Solange die 8-Bit-Vorlage in
`HD_AUTO_SHOTS` nicht dem Fenster folgt, ist jede `dy`-Zahl aus diesem Pfad
wertlos. Nächster Schritt: Vorlage in `HD_AUTO_SHOTS` auf `(sdX, sdTop)`
umstellen, Raum 77 neu fahren, mit `measure_y.py` neu messen und erst dann
beurteilen, ob das HD-Fenster senkrecht der Kamera folgt. Danach Räume 79 und 82.

CSV: `reports/konform/issue25b/room77/messung.csv` (unverändert, die Zahlen selbst
stimmen), Kurzfassung und Rohdaten daneben.
