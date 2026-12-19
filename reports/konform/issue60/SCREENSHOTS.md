# Issue #60: Screenshots des Melders gesichert und abgeglichen

Stand 2026-12-19, Rolle coder, Branch `issue60-screenshots`. Kein Code-, Asset- oder
Save-Eingriff, kein Fix, Issue #60 bleibt OPEN.

## 1. Gesicherte Dateien

Beide Attachment-URLs aus dem Issue-Text mit `curl -L` ohne Login geladen; Antwort jeweils
HTTP 200, `Content-Type: image/jpeg`.

| Datei | Bytes | sha256 | Format / Aufloesung |
|---|---:|---|---|
| `glitch1.jpg` | 923517 | `76b825f66315623881bc67be7bc546fe7b2895497eeb84de1f69b39d1db1a637` | JPEG, RGB, 1313x983 |
| `glitch2.jpg` | 1053124 | `28c61a5660feae5b98f5fe1566404f6ea45020d4518497930b0ff777d868299d` | JPEG, RGB, 1312x982 |

Quellen:
- glitch1: `https://github.com/user-attachments/assets/2532004e-11db-4ee2-a227-44338d592120`
- glitch2: `https://github.com/user-attachments/assets/01d9d3a6-9c69-454c-b52b-cde4a9f1a1a1`

Beide Dateien sind byte-identisch mit den bereits auf main vorhandenen
`reports/konform/issue60/s60_1.png` und `s60_2.png` (gleiche sha256). Die dort belegte
Background-Korrelation (`verify_60.txt`) ordnet glitch1 Raum 29 (`bg_0029`, Korrelation
0,8565) und glitch2 Raum 13 (`bg_0013`, Korrelation 0,8671) zu.

## 2. Bildbeschreibung

### glitch1.jpg (1313x983, Raum 29)

Oben links sitzt ein etwa 322x244 px grosser Block `(0,0)-(322,243)` aus vier senkrechten,
je rund 80 px breiten Streifen mit verzerrtem, mehrfarbigem Bildmuell (Palette-/Bildstoerung,
schwarze Trennlinien bei x≈78, 160, 243, horizontaler Abschluss bei y≈243). Dahinter ist
Raum 29 zu erkennen: links unten angeschnitten Guybrush, in der Mitte der Holz-/Knochensteg
mit Schaedellampen und Tiki-Bogen, rechts oben das Baumhaus-/Wrack mit Leiter, Schaedelflagge
und gelb leuchtender Tuer, davor Sumpfwasser, Schilf und Gebaelk. Statt der unteren
Bildschirmleiste liegt ueber `(0,895)-(645,980)` ein gepunktetes Raster aus regelmaessig
gesetzten weissen, gruenen und bunten Punkten auf dunklem Grund mit horizontalen
Scanline-Reihen bei y≈896, 926, 956. Bei `(9,941)-(53,969)` (rote Maske erweitert
`(5,941)-(53,969)`) steht eine orange-rote, schwarz umrandete X-/Fluegelform (Median-RGB
226,77,26, rund 44x28 px).

### glitch2.jpg (1312x982, Raum 13)

Oben links steht derselbe etwa 322x242 px grosse Block `(0,0)-(322,242)` aus vier rund 80 px
breiten senkrechten Streifen mit verzerrtem Bildmuell (gleiche Lage/Groesse wie in glitch1,
aber andere Pixelwerte: Korrelation der 320x240-Ausschnitte rund 0,0). Die Szene ist Raum 13
(Inseluebersicht): blauer Himmel mit Wolken und Sonne oben rechts, gruener Berg/Insel in der
Mitte, rechts die Bucht mit Stadt, Kaimauer und Segelschiff, davor Meer mit kleinen Booten.
Ein grosses Rechteck `(283,590)-(922,975)` ist von einem gepunkteten, mehrfarbigen
Raster/Checkerboard ueberzogen, das die Insel- und Meeresszene darunter in regelmaessigen
Kacheln zeigt; der untere UI-Bereich ist ebenfalls gerastert. Bei `(873,599)-(906,649)`
(rote Maske, rund 28x42 px) liegt am oberen Rand dieses Rasters bei der Stadt eine rot-
orangene, schwarz umrandete X-/Fluegelform (Median-RGB 241,74,12).

## 3. Abgleich mit der X-Flaeche der Raum-29-Dumps

Die weisse X-Flaeche der Dumps (`hd/objects/0003_system-cursor-icon_0000.png`, BBox
`(194,94)-(225,131)` in 1280x960, 31x37 px, weiss mit dunkler Kontur) ist in keinem der
beiden Screenshots vorhanden. Auf die jeweilige Bildgroesse skaliert liegt ihre Box bei
`(199,96)-(230,134)` (glitch1) bzw. `(198,96)-(230,134)` (glitch2) und damit mitten im
verzerrten 4-Streifen-Block oben links; dort sind Mittel-RGB 116/117/118 bzw. 124/124/124,
nur 63 bzw. 17 Pixel mit min(RGB)>200 (Rauschinseln, keine zusammenhaengende weisse Form)
und keine weisse X-Struktur.

Was in beiden Bildern vorkommt, ist eine orange-rote, schwarz umrandete X-/Fluegelform an
anderer Stelle: glitch1 bei `(9,941)-(53,969)` unten links, glitch2 bei `(873,599)-(906,649)`
rechts ueber der Stadt. Form und Farbe passen zur zweiten Zustandsform desselben Cursor-
Objekts 105, `hd/objects/0003_system-cursor-icon_0001.png` (rot (255,18,0) mit schwarzer
Kontur, deckende BBox `(108,64)-(171,139)` = 64x76 in 320x224), also zum roten Cursor-Frame
an unterschiedlicher Mausposition; es ist nicht die weisse X-Flaeche aus den Raum-29-Dumps.

## 4. Urteil und Empfehlung

**Urteil: c) Etwas anderes.** Der gemeldete Glitch ist in beiden Screenshots die flaechige
Muster-/Rasterstoerung, nicht das weisse X: ein in beiden Raeumen fast gleich positionierter
4-Streifen-Bildmuellblock oben links `(0,0)-(322,243)` plus eine gepunktete Rasterflaeche
(glitch1 unterer Streifen `(0,895)-(645,980)`, glitch2 Rechteck `(283,590)-(922,975)`) und
verfaelschte UI; das orange-rote X ist der bekannte Cursor obj=105 in seiner roten
Zustandsform (`_0001`) und nicht deckungsgleich mit dem weissen HD-X der Dumps.

**Empfehlung an den Planer:** Naechster Sichtauftrag sollte den kurzen Moment des
Raumwechsels selbst als 30-fps-Display-Frame-Serie ueber die Fenstergrenze aufnehmen (z.B.
Wechsel 30->29 wie bisher, zusaetzlich Raum 13), mit vollem Fenster `0,0,1280,960` und
Blick auf die beiden Stoerflaechen: 4-Streifen-Block `0,0,320,240` und gepunktetes Raster
(Fenster `0,80,360,260` fuer den unteren Streifen in Raum 29 bzw. `256,544,720,448` fuer das
Rechteck in Raum 13). Die Vision-Gate-Frage sollte auf diese Raster-/Streifenstoerung bzw.
deren Verschwinden nach 1-2 Frames zielen, nicht auf das weisse X.

## 5. Score und Status

- Score-Lauf `/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
  am 2026-12-19T06:42:30Z: `COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
  (PSP matched 5/5, SSIM 0.9922 nur Kontext).
- 2 Bilddateien und dieser Bericht unter `reports/konform/issue60/`; 0 Codeaenderungen,
  `git diff --check` rc 0, kein Build, kein `sicht.sh`, kein Vision-Gate, kein Push/Merge/Tag,
  Issue #60 bleibt OPEN.
