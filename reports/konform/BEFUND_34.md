# BEFUND 34 – Alpha-Sprenkel in HD-Objekttexturen

**Ergebnis:** Der Issue-Wert **113 Dateien / 33051 Sprenkelpixel** ist reproduzierbar, aber
nur mit **8er-Nachbarschaft** und einer **Meldegrenze von mindestens 32 Sprenkelpixeln je
Datei**. Ohne diese Grenze haben im ausgelieferten Pack **241 Dateien / 34639 Sprenkelpixel**
kleine Alpha-0-Innenloecher. Die Per-Datei-Werte stimmen mit `reports/konform/alpha_sprenkel.csv`
des Issues ueberein.

Die Loecher entstehen **nicht im ESRGAN-Modell** und **nicht in den Laufzeitfunktionen
`hdFillAlphaHoles` / `removeWhiteFringe`**. Sie liegen bereits in den ausgelieferten PNGs.
Fuer 203 der 241 Dateien ist der historische Alpha-Schritt `add_object_alpha_v6.py` direkt
belegbar: 100 % ihrer Sprenkelpixel liegen in dessen Farbmaske (greenish oder Abstand < 80
zur dominanten Randfarbe); beim im Issue genannten `0087_foreign-placard-object_0000` sind
es 6477 von 6477 Pixeln.

Der Fix ist ein getrenntes Kandidatenpack mit geschlossenen Loechern. Das Produktionspack
wurde nicht beschrieben. Grosse Innenloecher bleiben unveraendert.

## 1. Nachmessung (982 Objekttexturen)

Messdefinition wie im Issue: Alpha-Kanal, zusammenhaengender Alpha-0-Bereich, **nicht am
Bildrand**, Flaecheninhalt **< 64 Pixel**. Messskript:
`reports/konform/issue34/measure_alpha_holes.py`.

| Metrik | Dateien | Sprenkelpixel |
|---|---:|---:|
| 4er-Nachbarschaft, alle Dateien | 288 | 44603 |
| 8er-Nachbarschaft, alle Dateien | 241 | 34639 |
| 8er-Nachbarschaft, nur Dateien mit >= 32 Sprenkelpixeln | **113** | **33051** |

Die Issue-CSV `alpha_sprenkel.csv` hat 113 Zeilen. Alle 113 Zeilen stimmen in
`sprenkel_anzahl` und `sprenkelpixel` exakt mit der 8er-Messung ueberein. Die 113/33051
sind also nicht alle betroffenen Dateien, sondern die Dateien oberhalb der Meldegrenze.
Rohdaten: `issue34/messung_ist_live_8conn.txt`, `issue34/ist_live_8conn.csv`,
`issue34/messung_ist_live_4conn.txt`.

Beispiele (Issue-Wert = 8er-Messung):

| Datei | Sprenkel | Pixel |
|---|---:|---:|
| `0087_foreign-placard-object_0000.png` | 3960 | 6477 |
| `0019_stage-broken-dishes_0000.png` | 961 | 2875 |
| `0012_treasure-flotation-device_0000.png` | 701 | 2440 |
| `0037_lc-plank-plank_0001.png` | 1101 | 2283 |

## 2. Wo entstehen die Loecher?

### Quellen haben kein Alpha

Die Original-PNGs im ZIP sind Palettenbilder ohne `tRNS`; es gibt dort keinen Alpha-Kanal,
aus dem Loecher direkt kommen koennten:

```
objects/0000_foreign-placard-object_0000.png: mode=P transparency=None
objects/0000_stage-broken-dishes_0000.png:    mode=P transparency=None
```

Die Maske wird also erst im Alpha-Schritt aus Paletteninformation rekonstruiert. Dabei
entstehen die winzigen Loecher als gestreute Masken-/Randfarbpixel im Motiv.

### ESRGAN ist nicht die Ursache

`scripts/upscale_esrgan.py` skaliert nur RGB: `upscale_bgr()` liefert drei Kanaele
(`scripts/upscale_esrgan.py:272`). Das Alpha kommt getrennt aus der Quellmaske per
`INTER_NEAREST` (`:280`) bzw. aus Konturen (`:289-290`). Das Modell selbst kann daher keine
Alpha-Sprenkel erzeugen.

### Laufzeitfunktionen sind nicht die Ursache

`hdFillAlphaHoles` (`scummvm/fork/engines/scumm/hd_costume_manager.cpp:850`) fuellt Loecher,
es erzeugt keine. `removeWhiteFringe` (`scummvm/fork/engines/scumm/hd_fringe.h:53`) setzt
nur fast-weisse Pixel an bereits transparenten Kanten auf Alpha 0. Beide laufen erst nach
dem PNG-Dekodieren (`hd_object_manager.cpp:118,121`), schreiben keine Assets und koennen
die im Pack gemessenen PNG-Pixel nicht verursachen.

### Beleg: historischer Alpha-Schritt v6

`scripts/add_object_alpha_v6.py` (laut `docs/TEXTURE_MASK_PIPELINE.md` der historische
Schritt 3) setzt Alpha nach Farbregeln: `greenish = (g > 100) & (g > r*1.1) & (b < 120)`
und `near_bg = diff < 80` zur dominanten Randfarbe (`add_object_alpha_v6.py:63-103`).
Jeder Treffer wird Alpha 0. Objektpixel, die zufaellig wie die Rand-/Maskenfarbe aussehen,
werden dadurch zu kleinen Loechern.

Messung (`issue34/messung_ursache.py`, Ausgabe `issue34/ursache_messung.txt`):

| Messwert | Wert |
|---|---:|
| Sprenkelpixel gesamt | 34639 |
| davon in der v6-Farbmaske (heutige RGB) | 22752 (65,7 %) |
| Dateien mit >= 99 % Sprenkeln in der v6-Farbmaske | 203 / 241 |
| `0087_foreign-placard-object_0000` | 6477 / 6477 (100 %) |

Fuer die uebrigen 38 Dateien laesst sich der genaue historische Teilschritt aus den
heutigen RGB-Werten nicht mehr rekonstruieren, weil spaetere Schritte RGB unter Alpha 0
geaendert haben. Diese Loecher liegen aber ebenfalls bereits in den gelieferten PNGs; der
Ausschluss von ESRGAN und der Laufzeit-Nachbearbeitung gilt fuer alle Dateien.

## 3. Fix

Neues Werkzeug: `scripts/fill_alpha_speckles.py`.

- labelt Alpha-0-Bereiche mit 8er-Nachbarschaft (`cv2.connectedComponentsWithStats`)
- schliesst nur Bereiche **< 64 Pixel**, die **nicht am Bildrand** haengen
- fuellt jeden Lochpixel mit Alpha **und RGB** des naechsten bereits deckenden Nachbarn
  (Voronoi/Distanztransformation), keine harte Fuellfarbe
- schreibt in einen getrennten Zielordner; unveraenderte Dateien werden nur verlinkt
- bricht ab, wenn `--input` und `--output` gleich sind, solange nicht `--in-place` gesetzt ist

Kandidatenpack:

```
/opt/data/local/comi-hd-repo/hd/objects_candidate34/
  982 Dateien, 241 davon neu geschrieben, 741 unveraendert verlinkt
```

Produktionspack unangetastet, Beispiel `0087_foreign-placard-object_0000.png`:

| | Produktionspack | Kandidatenpack |
|---|---|---|
| MD5 | `ffeb0275806ae430b40e963276d9e3a3` | `a3e6530577a850fbc36fad4d80b1de6b` |
| mtime | 2026-11-24 22:55 | 2026-12-03 07:38 |

## 4. Vorher/Nachher ueber alle 982 Texturen

Messung wie in Abschnitt 1 (8er-Nachbarschaft, < 64 Pixel, nicht am Rand):

| | Vorher | Nachher |
|---|---:|---:|
| Dateien mit Sprenkeln | 241 | **0** |
| Sprenkelpixel | 34639 | **0** |
| Issue-Meldegrenze (>= 32 px/Datei) | 113 / 33051 | **0 / 0** |

Rohdaten: `issue34/messung_nachher_symlink_8conn.txt`, `issue34/nachher_symlink_8conn.csv`,
`issue34/fix34_dateien.csv`, `issue34/fix34_lauf.log`.

Die Verifikation `issue34/verify_candidate.py` (Ausgabe `issue34/verifikation_kandidat.txt`)
prueft zusaetzlich:

| Pruefung | Wert |
|---|---:|
| geaenderte Dateien | 241 |
| Pixel-Aenderungen ausserhalb kleiner Loecher | **0** |
| grosse Innenloecher vorher | 280 Bereiche / 595923 Pixel |
| grosse Innenloecher nachher | **280 Bereiche / 595923 Pixel** |

Damit sind Bilderrahmen, Fenster und Kranz unveraendert. Unter der strengeren
4er-Nachbarschaft bleiben nach dem Fix 225 Dateien / 9964 Pixel uebrig; das sind
diagonal verbundene Teile groesserer Zusammenhaenge, die nach der Issue-Definition
(8er-Nachbarschaft, wie die Issue-CSV sie belegt) keine eigenen kleinen Loecher sind.

## 5. Sichtprobe

`reports/konform/issue34/vergleich.png` zeigt einen dichten Ausschnitt von
`0087_foreign-placard-object_0000.png` (x=1189..1309, y=1732..1822), **NEAREST 8x**,
Transparenz als Schachbrett, Alpha-0-Sprenkel im Vorherbild rot:

- Vorher: 3960 Sprenkel / 6477 Pixel (im Ausschnitt 183 rote Pixel)
- Nachher: 0 Sprenkel / 0 Pixel (keine roten Pixel)

Erzeugungsskript: `issue34/make_vergleich.py`.

## 6. Symlink-Test

Testwurzel `/tmp/issue34_hd` mit `objects -> /opt/data/local/comi-hd-repo/hd/objects_candidate34`
und allen uebrigen HD-Ordnern per Symlink auf das Produktionspack. Darin gemessen:
982 Dateien, 0 Sprenkel (siehe Abschnitt 4).

Der Fork lief einmal mit dieser Testwurzel (`DISPLAY=:99`, `--boot-param=87`, 45 s, Log
`issue34/symlink_test_room87.log`):

```
WARNING: ScummEngine: HD path from config domain 'comi': /tmp/issue34_run/hd!
WARNING: HDAssetManager: HD mode ENABLED at /tmp/issue34_run/hd!
WARNING: HD mode enabled, scale=4, path=/tmp/issue34_run/hd!
WARNING: OBJQUEUE: 982 object textures queued for lazy loading!
```

## 7. Offen / Hinweise

- `hd/objects_layers` wurde nicht neu geschrieben. Das Issue zaehlt die 982 Objekttexturen;
  die Engine laedt die Ebenen derzeit nicht. Wenn der Ebenenpfad spaeter aktiv wird, muss
  derselbe Schritt dort ebenfalls laufen (oder das Ebenen-Alpha aus dem Kandidatenobjekt
  uebernommen werden), sonst tragen die Ebenen weiter die alten Sprenkel.
- Das Kandidatenpack ist bewusst nicht in das Produktionspack gemergt und nicht in einen
  Release-ZIP geschrieben.
