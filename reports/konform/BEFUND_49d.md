# Befund 49d - Fadenkreuz-Cursor scharf neu zeichnen

Stand 2026-12-05, Branch `fix/lane-c49d` (von `origin/main` = `f992b859`).
Melder-Option c: das bilineare Hochskalieren wirkt unscharf, das Fadenkreuz
soll scharf neu gezeichnet werden.

## Asset und Zustaende

Das Fadenkreuz im Spiel ist der Systemcursor **Objekt 105 "system-cursor-icon"**:

- `hd/object_map.json:3070` (identisch `config/object_map.json:3070`) fuehrt
  Objekt 105 mit zwei Zustaenden:
  - `0003_system-cursor-icon_0000.png` = weisser Normalzustand,
  - `0003_system-cursor-icon_0001.png` = roter Hotspot-Zustand.
- Der rote Zustand ist am HD-Asset belegt: `_0001.png` hat als Grundfarbe
  `(255,18,0)` neben Schwarz, `_0000.png` dagegen Weiss `(255,255,255)` neben
  Schwarz.
- Die Rohdaten des #49-Laufs zeigen dieselben zwei Staende als
  `reports/konform/issue49/cursor_raw/cursor_000001_d44230a2.bmp` (CURSORBLIT 1,
  hash `d44230a2`) und `cursor_000002_77a0f246.bmp` (CURSORBLIT 2, hash
  `77a0f246`), je 80x56.
- Gezeichnet wird der SD-Rueckfall im Spiel in `hdDrawCursorInto`
  (`scummvm/fork/engines/scumm/gfx.cpp:1528`, Einsetzen ab `gfx.cpp:5034`).
- Das in der Aufgabe genannte `0003_bullseye-icon_0000.png` ist **Objekt 152**
  (`hd/object_map.json:263`), also nicht der Cursor, sondern nur die
  Stil-/Groessenreferenz fuer Leinwand und deckende bbox.

Es gibt also **zwei Zustaende**: weiss (normal) und rot (Hotspot).

## Kandidat

Gezeichnet mit `reports/konform/issue49d/draw_candidate49d.py` (PIL, keine
Filter-Upscale-Strecke, `hd/` unberuehrt). Zwei Knochen als Kapseln mit
abgerundeten Endknollen, X-foermig, harte Kanten, satte schwarze Kontur:

- weisse Fuellung und rote Fuellung `(255,20,0)`.
- Leinwand **320x224** = 4x SD-Flaeche (80x56).
- deckende bbox exakt **x=64..243, y=36..215** wie
  `hd/objects/0003_bullseye-icon_0000.png` (PIL-`getbbox` = `(64,36,244,216)`,
  d. h. inklusive 64..243 / 36..215).
- Ablage: `reports/konform/issue49d/kandidatenpack/objects/`
  `0003_system-cursor-icon_0000.png` (weiss) und `_0001.png` (rot).

## Messzahlen

Methode wie `reports/konform/issue49/measure_cursor49.py`, auf einem einzelnen
RGBA-Bild: Maske = deckende Pixel (Alpha >= 128), Flaeche = eigene deckende
bbox, gezaehlt werden Kantenpaare mit Sprung >128 im 8-Bit-Kanal, mittlerer
Gradient und Anteil identischer Nachbarpixel. Nachrechnen:
`/opt/data/local/comi-hd-repo/.venv-upscale/bin/python reports/konform/issue49d/measure_candidate49d.py`.

| Messgroesse | SD-bilinear (Ist, BEFUND_49) | Kandidat weiss | Kontrollwert HD-Asset `_0000` |
|---|---:|---:|---:|
| deckende Pixel | 4640 | 11125 | 2768 |
| Kanten >128 | 448 | **1180** | 432 |
| mittlerer Gradient | 12,61 | **15,33** | 23,01 |
| identische Nachbarpixel | 94,79 % | **58,60 %** | 37,07 % |

Hinweis zur Ist-Spalte: die Zahlen 448 / 12,61 / 94,79 stehen in
`BEFUND_49.md` in der Spalte **vorher** (Naechster-Nachbar). Die dortige Spalte
**nachher** (bilinear) nennt 4626 px, **0** Kanten >128, 8,43 und 83,50 %.
Beide Werte sind im Befund 49 belegt; neu gemessen wurde hier nur der Kandidat
und der Kontrollwert. Der rote Kandidat misst 11125 px, 1180 Kanten >128,
Gradient 15,33, 58,36 % identisch.

Der Kontrollwert ist das vorhandene HD-Asset `_0000.png`; seine Flaeche ist
kleiner (bbox 108..171 / 64..139), deshalb sind die absoluten Kantenzahlen nur
eingeschraenkt mit dem grossen Kandidaten vergleichbar.

## Vorher/Nachher

`reports/konform/issue49d/vorher_nachher_49d.png` (4x NEAREST-Zoom), erzeugt mit
`compose_49d.py`:

- **VORHER** = tatsaechlicher bilinearer SD-Cursor aus dem #49-Lauf
  (`reports/konform/issue49/data/bg_after.png`).
- **NACHHER** = Kandidat, mit der Engine-Blendformel (Alpha-ueber) auf denselben
  HD-Frame (`bg_after_noc.png`) komponiert.

## Sichtpaar

`bash /opt/data/projects/comi-hd/autopilot/sicht.sh 49d 9` lief mit 200 h- und
200 r-Dumps; gewaehltes Paar `h00036/r00036`, Korrelation 0,943, mittlere
RGB-Summen-Differenz 15,51, `ausrichtung.txt` = sicher. Der Mauszeiger ist in
diesem Frame nicht sichtbar (die CURSORBLIT-Eintraege sind zu diesem Zeitpunkt
1x1), das Paar zeigt also nur Raum 9 als Lagebild. `reports/sicht/49/` blieb
unveraendert.

## Grenzen

- Der Kandidat ist **nicht** in die Engine geladen; das Nachher-Bild ist als
  **simuliert** gekennzeichnet.
- Die Ist-Zahlen stammen aus `BEFUND_49.md` und wurden nicht neu erhoben: die
  Aufgabe nennt 448 / 12,61 / 94,79 als "SD-bilinear", in `BEFUND_49.md` ist das
  aber die NEAREST-Spalte; die bilineare Spalte ist 0 / 8,43 / 83,50. Beides ist
  oben offengelegt.
- Groesse/bbox des Kandidaten folgen der Vorgabe (Bullseye-Referenz), nicht dem
  kleineren realen Cursor-Asset. Ob diese Groesse im Spiel passt, ist **nicht
  gemessen**, sondern nur als Bild vorgelegt.
- Kein Engine-Build, kein Produktionspack `hd/`, keine Aenderung an
  `reports/sicht/49/`.

## Urteil

Der scharfe Kandidat hat mit 1180 harten Kanten >128 gegenueber 448 (Ist) bzw.
0 (bilinear) und 58,60 % identischen Nachbarpixeln die geforderte harte
Neuzeichnung; er ist als weisser und roter Zustand begutachtbar, die
Engine-Einbindung steht noch aus.
