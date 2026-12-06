# BEFUND 53t – Items im geoeffneten Inventarbrett (Raum 22, Feld 51)

Branch `fix/lane-b53s`, Basis `65e301e7`. `git log -1 main` war `65e301e7`,
deshalb **kein Build** (Binaerstand aktuell).

## Frage

Zeigt das geoeffnete Inventarbrett im HD-Pack die Gegenstaende, die im
8-Bit-Bild zu sehen sind? Messort: Raum 22, Feld 51 (Ego 380,420), Brett per
Rechtsklick `rclick 320 2`.

## Zieldatei / Aufbau

`reports/konform/issue53/run_53t.sh` (Vorlage `run_53s4.sh`): Spielstand 99
laden, Brett in Raum 14 mit `key i` schliessen, `room 22`, `walk 380 420`,
`dump`, dann `rclick 320 2`, warten, `dump`. Nur Feld 51. Dumps unter
`reports/konform/issue53/run_53t/dumps`, `HD_DUMP_SEQ=1 HD_DUMP_REF=1
HD_CAPTURE_STEP=2`. Vorheriges Run-Verzeichnis wurde nach `archive_<TS>`
verschoben (nichts geloescht).

Lauf (`run_53t/summary.txt`):

```text
field=51 pos=380,420 pre=00027 post=00040 inv_after=1 active=1 room=22
```

`frames.txt`: Dump `00027` ist **frame=180** (VORHER), Dump `00040` ist
**frame=219** (NACHHER). 8-Bit-Dumps `r00027/r00040.ppm` (580x480),
HD-Dumps `h00027/h00040.ppm` (1280x960).

## Messung (Befehl je Zeile)

`python3 reports/konform/issue53/pixels_diff.py <r.ppm> <h.ppm>` (8-Bit als
Referenz, HD auf 580x480 BICUBIC skaliert):

| Paar | Frame | `mean_abs` | `pixels_gt40` |
|---|---|---|---|
| VORHER 8-Bit gegen HD | 180 | 34.55 | 43.6 % |
| NACHHER 8-Bit gegen HD | 219 | 19.66 | 22.1 % |

Die Vollbildzahl allein taugt nicht als Item-Urteil (HD-Remaster weicht auch
ohne Items ab). Deshalb der Item-Bereich. Aus `INVOBJ`/`INV-BLAST` (siehe
unten) liegen die vier Inventarobjekte **118/120/124/231** im 8-Bit bei
`x=100/190/280/370, y=180` (je 80x56); im HD-Dump (2x logisch) bei
`x=200/380/560/740, y=360` (je 160x112).

Kastenmessung `mean_abs` (8-Bit-Kasten 80x56, HD-Kasten 160x112):

| Item x | 8-Bit VORHER→NACHHER | HD VORHER→NACHHER | 8-Bit Item vs. leerem Slot x=460 | HD Item vs. leerem Slot x=460 |
|---|---|---|---|---|
| 100 | 44.7 | 34.2 | 20.4 | 9.2 |
| 190 | 62.4 | 51.4 | 37.2 | 12.3 |
| 280 | 116.4 | 122.2 | 23.7 | 11.2 |
| 370 | 99.2 | 103.0 | 15.1 | 8.6 |

Paarweise Unterscheidbarkeit der vier Item-Kaesten (Mittel ueber 6 Paare):

| Ebene | `mean_abs` | `pixels_gt40` |
|---|---|---|
| 8-Bit NACHHER | **33.8** | **37.0 %** |
| HD NACHHER | **9.2** | **2.6 %** |

Im 8-Bit sind die vier Items klar verschieden (auch vom leeren Slot x=460:
15–37), im HD sind alle vier Kaesten fast identisch (9.2) und ebenso nah am
leeren Slot (8.6–12.3) — sie zeigen das leere Brett. Die Items sind im
8-Bit also nach dem Oeffnen sichtbar und fehlen im HD-Bild.

Vergleichsbild: `reports/konform/issue53/53t_vergleich.png` (Brettbereich,
NEAREST vergroessert; Spalten 8-Bit / HD, Zeilen VORHER / NACHHER, rote
Kaesten = Item-Positionen).

## Urteil

**Nein** – das HD-Brett zeigt die Items nicht. Im 8-Bit erscheinen alle vier
Objekte nach dem Rechtsklick, im HD-Bild sind ihre Kaesten mit dem leeren
Brett identisch. Die Items werden in Schritt 2.5b aus der Blast-Queue
korrekt in `_hdComposite` gezeichnet (`engines/scumm/gfx.cpp:3863-3880`, Schreib
`dstRow[mx] = pix` in `gfx.cpp:3870`; `INV-BLAST obj=118/120/124/231 ... loaded`
in `run_53t/hd_state.log` ab F=183). Danach uebermalt das **verzoegerte**
HD-Inventarbrett dieselben Pixel: `gfx.cpp:4945-4972`, deckende Kopie
`dstRow[mx] = pix` in **`gfx.cpp:4962`**. Der Zeichenweg dreht dort die
8-Bit-Reihenfolge (Brett unten, Items oben) um; das Brett liegt im HD zuletzt
oben und deckt die Items zu.

Zusatz (nicht der entscheidende Pfad): im `_objs`-Durchlauf werden die
Inventarsymbole vor obj114 verarbeitet und mit `invActive=0` verworfen
(`CULL obj=120 fl=7 visible=4480 invActive=0`, Gate `gfx.cpp:3442`,
CULL-Log `gfx.cpp:3483`); gezeichnet werden sie trotzdem ueber die
Blast-Queue, nur eben unter dem Brett.

## Einschraenkungen

- Urteil aus Pixeln (Item-Kaesten) plus `hd_state.log` (`INVOBJ`/`INV-BLAST`),
  nicht aus `invActive` allein. Hier meldet `INVBOARD` zwar `invActive=1`,
  das ist aber nicht der Grund fuer die fehlenden Items.
- Die Item-Koordinaten stammen aus `INV-BLAST` (`pos=(100,180)` usw.) im
  selben Lauf, nicht aus dem Gedaechtnis.
- Vollbild-`mean_abs` enthaelt HD-Remaster-Unterschiede; die Item-Aussage
  stuetzt sich auf die Kaesten und die paarweise Unterscheidbarkeit.
- Nur Feld 51, ein Lauf, ein ScummVM-Prozess. Kein Push/Merge, kein
  Issue-Kommentar.
