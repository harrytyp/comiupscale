# BEFUND 36FONT – HD-Schrift zeichnet gefuellte Rechtecke

**Ergebnis:** Nicht `drawChar`, `Step 2.7` oder der Farbpfad sind falsch. Das im
Lauf-Verzeichnis benutzte Font-Paket `hd/fonts/FONT0..4.NUT_chars.png` besteht aus
**veralteten Platzhalter-Sheets der Vor-#17-Pipeline** (`create_char_grid`): Sie sind
vollstaendig deckend (Alpha ueberall 255) und enthalten statt Glyphen schwarze
Platzhalter auf blau/magenta Hintergrund. `drawChar` sucht die Glyphen-Bounding-Box
ueber `alpha > 128`; bei Alpha 255 ist das die **ganze 224x224-Zelle**. Der Farbpfad
faerbt dann den hellen Zellhintergrund mit `col=19` gelb (`255,211,83`) ein und malt
die schwarzen Platzhalter schwarz – genau die gemessenen gelben Rechtecke mit
schwarzen Aussparungen.

**Fix:** Kandidatenpack mit den manifest-konformen Sheets (Alpha + echte Glyphen)
getrennt abgelegt; Produktions-/Arbeitspack nicht ueberschrieben. Zusaetzlich
verwirft `HdFontManager::loadFontSheet` jetzt vollstaendig deckende Sheets mit
Warnung, damit ein veraltetes Paket nicht mehr als Rechteckflaeche gerendert wird,
sondern lesbar auf den 8-Bit-Font zurueckfaellt.

## 1. Ursache mit Logging belegt

Font-Slots und Atlas-Ausschnitt (Trace aus dem echten SAY-Lauf, Raum 77,
`--boot-param=77`; Text "oberes Ende der Klippe"):

```
F=0 FONTTRACE slot=1 chr=111 x=10 y=314 hdX=40 hdY=1256 col=19 t=255,211,83
F=0 FONTTRACE slot=1 chr=98  x=22 y=314 hdX=88 hdY=1256 col=19 t=255,211,83
F=0 FONTTRACE slot=1 chr=101 x=33 y=314 hdX=132 hdY=1256 col=19 t=255,211,83
...
F=0 FONTTRACE slot=1 chr=101 x=221 y=314 hdX=884 hdY=1256 col=19 t=255,211,83
```

- **fontSlot = 1**, `chr` = ASCII des Zeichens (`o`=111, `b`=98, ...), `col=19`,
  Tint `tR,tG,tB = 255,211,83`.
- `detectFontLayout`: Sheets sind 3584x3584, `cellW=cellH=224` (16x16-Raster).
  Fuer `chr=111` ist der Atlas-Ausschnitt `col=15, row=6`, also
  `srcX=3360, srcY=1344`.
- Im veralteten Sheet liegt die Alpha-Bounding-Box dieser Zelle bei
  `(0,0)..(223,223)` mit Deckung **1.000** – deshalb wird die ganze Zelle
  gezeichnet. Im Kandidaten-Sheet ist die `o`-Zelle z. B. `(0,48)..(35,83)`,
  Deckung 0.012.
- Der Farbpfad ist nicht die Ursache: Er tintet wie vorgesehen die Fuellung; weil
  beim veralteten Sheet die ganze Zellflaeche "Fuellung" ist, wird sie komplett
  gelb.

## 2. Font-Sheets: Ist-Paket vs. Kandidat

Gemessen mit `reports/konform/issue36/measure_issue36.py` (vollstaendiger Lauf in
`reports/konform/issue36/messung.txt`):

| Sheet | Alpha min..max | Anteil Alpha=255 | Anteil Alpha=0 | Zelle `o` (224x224) |
|---|---|---|---|---|
| Ist `hd/fonts` FONT0..4 | 255..255 | 1.000 | 0.000 | bbox `(0,0)..(223,223)`, Deckung 1.000 |
| Kandidat FONT0 | 0..255 | 0.004 | 0.958 | bbox `(0,48)..(35,83)`, Deckung 0.012 |
| Kandidat FONT1/2 | 0..255 | 0.015 | 0.948 | bbox `(0,48)..(47,95)`, Deckung 0.032 |
| Kandidat FONT3 | 0..255 | 0.003 | 0.965 | bbox `(0,44)..(27,71)`, Deckung 0.007 |
| Kandidat FONT4 | 0..255 | 0.015 | 0.930 | bbox `(0,64)..(43,111)`, Deckung 0.026 |

Der Kandidat ist kein neu erfundenes Asset: Es sind die fuenf Sheets aus
`release/linux/hd/fonts/`, byte-identisch zu `docs/asset-manifest.txt`
(SHA256 in `reports/konform/issue36/hd_candidate/fonts/SHA256SUMS`).
Das Ist-Paket ist aelter (30.06.) als der #17-Font-Fix (26.08.) und wurde nie
synchronisiert.

## 3. Zahlen vorher/nachher (identischer Lauf, Raum 77)

Aufruf (Raum 77, SAY "oberes Ende der Klippe", `HD_DUMP_SEQ=1 HD_DUMP_AT=15`):

```
cd <laufdir>
DISPLAY=:99 timeout -k 5 45 env HD_DUMP_SEQ=1 HD_DUMP_AT=15 \
  HD_CAPTURE_ROOM=77 HD_MOUSE_AT=350,90 \
  /opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=77 comi
```

Textbereich im 1280x960-Dump: `x=0..520, y=80..200`, Frame `h00001`
(Schriftzug oberer Bildrand; gleiche Methode fuer alle Zeilen).
"gelb"/"hell" = Pixel des Text-Fuelltons `(255,211,83)` bzw. Leuchtdichte > 180
(fuer diesen Text identisch), Bounding-Box ueber diese Pixel.

| Lauf | gelbe/helle Textpixel | Bounding-Box | Breite | Hoehe |
|---|---|---|---|---|
| HD **vorher** (Ist-Sheet, ohne Guard) | **30777** | `(20,80)..(474,191)` | 455 | **112** |
| HD Ist-Sheet **mit Guard** (Fallback 8-Bit) | **3052** | `(22,94)..(457,135)` | 436 | **42** |
| Original 8-Bit (`hdfontoff=true`) | **3052** | `(22,94)..(457,135)` | 436 | **42** |
| HD **nachher** (Kandidaten-Sheet) | **3078** | `(23,94)..(457,135)` | 435 | **42** |

Nachher weicht nur um +26 gelbe Pixel (0,85 %) vom 8-Bit-Original ab; die
Bounding-Box-Hoehe ist exakt gleich (42 px statt 112 px). Die alte Messung
(20070 vs. 1944, Hoehe 111 vs. 41) bestaetigt dasselbe Verhaeltnis mit einer
anderen Textbox.

`step2.7 fonts:` im Lauf:
- vorher (Ist-Sheet): `chars=22 glyphs=22 drawn=22`
- nachher (Kandidat): `chars=22 glyphs=22 drawn=19` (3 Leerzellen werden korrekt
  als leer erkannt)

## 4. Raum 87 (Titel)

Gleicher Aufruf, `HD_CAPTURE_ROOM=87`; Region `(400,180)..(1200,620)` in
Frame `h00000`, Farbzaehlung:

| Lauf | gelb | weiss | schwarz |
|---|---|---|---|
| HD vorher (Ist-Sheet) | 57068 | 107227 | 88981 |
| Original 8-Bit | 9724 | 12584 | 69974 |
| HD nachher (Kandidat) | 9791 | 12721 | 62226 |

Nachher liegt innerhalb <1 % beim 8-Bit-Original; `step2.7 fonts:` meldet
`chars=147 glyphs=147 drawn=130`. Wichtig: Unter dem veralteten Ist-Sheet war
auch der Titeltext betroffen (deutlich zu viele gelbe/weisse Pixel). Die Annahme
"Titelraum ist sauber, also schriftspezifisch" trifft fuer dieses Paket nicht zu;
mit dem Kandidaten-Sheet sind Titel und SAY beide sauber.

## 5. Aenderungen

- **Code:** `scummvm/fork/engines/scumm/hd_font_manager.cpp` – beim Laden wird
  geprueft, ob das PNG ueberhaupt transparente Pixel hat. Ein vollstaendig
  deckendes Sheet (veraltetes Platzhalter-Sheet) wird mit `warning()` verworfen
  und nicht als `loaded` markiert. Dadurch bleibt der 8-Bit-Font sichtbar statt
  gelber Rechtecke. Das Kandidaten-Sheet passiert die Pruefung unveraendert.
- **Assets:** Kandidatenpack unter
  `reports/konform/issue36/hd_candidate/fonts/` (5 Sheets + `SHA256SUMS`).
  Das Produktions-/Arbeitspack `/opt/data/local/comi-hd-repo/hd/fonts` wurde
  **nicht** angefasst.
- **Belege:** `reports/konform/issue36/measure_issue36.py`,
  `messung.txt`, `vergleich.png` (Original, HD vorher, Guard-Fallback, HD
  nachher; 3x NEAREST), `vergleich_raum87.png`.

## 6. Deployment des Kandidaten (manuell, nicht ausgefuehrt)

```
cp -a <hd>/fonts <hd>/fonts.backup-vor-issue36
cp -a reports/konform/issue36/hd_candidate/fonts/FONT*.NUT_chars.png <hd>/fonts/
```

Danach zeigt der reproduzierte Lauf echte HD-Glyphen; ohne Deployment verhindert
der Guard die Rechteckflaechen und laesst den lesbaren 8-Bit-Text stehen.
