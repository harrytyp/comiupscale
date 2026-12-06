# BEFUND 53p – Heilung ueberspringt das offene Inventarbrett (HD_HEAL_SKIP_INV)

Branch `fix/lane-b53p` auf `main` = `40cdbb5b`. Aenderung nur in
`scummvm/fork/engines/scumm/gfx.cpp` (Selbstheilung `gfx.cpp:2148ff`), env-schaltbar
ueber `HD_HEAL_SKIP_INV`.

## Aenderung

Die Heilung nimmt die Vorlage nicht mehr aus einem Bild auf, das das offene
Inventarbrett (Objekt 114, 640x472) traegt. Erkannt wird das Brett direkt am
Abweichungsmuster im Heilbild: die Abweichung liegt fast vollstaendig im
114-Rechteck (gemessen 4225 von 4720 Stichproben = ueber 50 Prozent), waehrend
die Heilung insgesamt ueber 60 Prozent liegt. Dann wird
`hdRefreshCleanBackground("heal")` uebersprungen. Zusaetzlich werden vorhandene
Brett-Signale (`_verbs[].hd_obj_nr == 114` mit `curmode`, Objekt-Zeichenstempel)
als ODER-Bedingung mitgenommen; im entscheidenden Bild sind beide 0, deshalb
traegt das Pixelmuster die Entscheidung.

Nur bei `HD_HEAL_SKIP_INV=1` aktiv. Ruhige Bilder (unter 60 Prozent) laufen
unveraendert durch die Heilung.

## Vorher (HD_HEAL_SKIP_INV aus, `run_53p_slot60`)

```text
F=142 INVBOARD obj114 vis=31008 sw=640 sh=472 need=75520 invActive=0 invOpen=0
F=143 INVBOARD obj114 vis=29712 ... invActive=0
F=144 INVBOARD obj114 vis=0    ... invActive=0
F=145 INVBOARD obj114 vis=1680 ... invActive=0
F=146 INVBOARD obj114 vis=2848 ... invActive=0
RESULT slot=60 room=11 board=no invactive=0 overlay=0
hd_heal.log: heal? anders=4162 (86.7%)  -> Vorlage samt Brett kopiert
```

Maximum ueber alle 31 `INVBOARD`-Frames im Fenster ist `vis=31008` bei F=142
(Nachrechnen: `grep -o 'INVBOARD obj114 vis=[0-9]*' window.txt`). Das Gate
`visiblePixels > 75520` wird nie erreicht: nach dem Oeffnen bleibt vis bei
0..31008. `inventoryActive` bleibt 0, HD-Brett fehlt.

## Nachher (HD_HEAL_SKIP_INV=1, `run_53p_slot60_on`)

```text
F=100 INVBOARD obj114 vis=32944 ... invActive=0
F=101 INVKEY key ascii=105
F=101 INVBOARD obj114 vis=264128 sw=640 sh=472 need=75520 invActive=1
F=102 INVBOARD obj114 vis=264560 ... invActive=1
...
F=108 INVBOARD obj114 vis=270000 ... invActive=1
RESULT slot=60 room=11 board=yes invactive=17 overlay=17 inv_after=1
hd_heal.log: 89.2% in=4225/4720 out=58/80 -> uebersprungen; naechstes Bild 0.7%
```

vis im Oeffnungsbild **264128 > 75520**, `invActive=1`, HD-Brett wird gezeichnet.
Pixelbeleg nachrechenbar: Das Nachher-Paar ist ueber `dumps/frames.txt`
eindeutig – die Testtaste liegt bei `frame=101`, der letzte Dump danach ist
`00043 frame=132`, also `h00043.ppm` (HD) gegen `r00043.ppm` (8-Bit):

```text
python3 reports/konform/issue53/pixels_diff.py \
  reports/konform/issue53/run_53p_slot60_on/dumps/r00043.ppm \
  reports/konform/issue53/run_53p_slot60_on/dumps/h00043.ppm
ref=.../r00043.ppm size=640x480 mean_abs=4.03 pixels_gt40=2.0%
```

Das HD-Brett liegt damit deckungsgleich auf dem 8-Bit-Brett (kein
doppeltes/versetztes Brett).

## Gegenprobe Raum 14 (Slot 99, HD_HEAL_SKIP_INV=1, `run_53p_slot99_on`)

```text
BASELINE inv=1 -> CLOSE_ATTEMPT n=2 inv=0 -> TEST_KEY
RESULT slot=99 room=14 board=yes invactive=18 overlay=18 inv_after=1
       pixdiff=1135984 pixfrac=92.45 sdpixdiff=152815 sdpixfrac=84.22
```

Nur `pixdiff`/`sdpixdiff` sind identisch zum Lauf ohne Aenderung
(`reports/konform/issue53/run_53m_slot99/summary.txt`: 1135984 / 152815).
`invactive`/`overlay` sind dagegen 18 statt 21 wie in der Baseline, d. h. die
Brett-Zaehlung im Fenster weicht ab, das Pixelbild nicht. Kein doppeltes oder
versetztes Brett.

## Urteil

Kandidat bestaetigt: mit `HD_HEAL_SKIP_INV=1` bleibt `_hdCleanBackground` beim
Oeffnen bretfrei; das Gate sieht obj114 (vis 264128 statt 0..13k) und das
HD-Brett wird gezeichnet. Ohne den Schalter bleibt das alte Verhalten
(Vorher-Messung) reproduzierbar.
