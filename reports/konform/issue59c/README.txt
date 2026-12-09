Issue #59c - Duplikat/Versatz/Aufloesung im Melder-Screenshot raeumlich belegen
==============================================================================

URTEIL (drei Saetze)
--------------------
1. Der Screenshot ist ein beschnittener, mit dem nicht-ganzzahligen Faktor
   0,9689 resampelter HD-Frame (SIFT/RANSAC: 1844/1916 Inliers, sichtbarer
   hd-Bereich x 7,7..1192,7 bei 1280 Breite), kein 8-Bit-Fallback.
2. Die translatorische Duplikatsuche findet viele Paare (NCC bis 0,998) bei
   Versaetzen von ca. +/-5..16 px; dieselben Paare liegen im Ruhe-HD-Bild an
   derselben Stelle mit demselben Versatz und NCC ~0,99 und werden von einer
   reinen Fenster-Skalierungs-Simulation (hd.png durch dasselbe Raster)
   zahlenmaessig reproduziert - es ist wiederkehrende Wand-/Plankentextur,
   kein zug-spezifisches Duplikat.
3. Die Aufloesungskarte zeigt auf Spielart keine 8-Bit-Flaeche (H=351 Zellen
   HD-nah, 8=1 Zelle, und die ist der bekannte Mauszeiger bei Spiel (112,48));
   der scheinbare "reduzierte/verschobene" Eindruck ist das Resampling des
   HD-Frames auf die 1223x987-Fensterflaeche, also ein Screenshot-/
   Fensterartefakt und kein HD-Kompositfehler (keine Codestelle zu fixen).

BELEG A - DUPLIKAT-PAAR (Screenshot-Koordinaten, 1223x987)
----------------------------------------------------------
Repraesentatives Paar aus dem Alligator/Guybrush-Feld:
  A = Rechteck (652,546)-(668,562)   B = Rechteck (646,557)-(662,573)
  Versatz = (-6,+11) px, NCC = 0,998
Dasselbe Paar, uebertragen ins HD-Raster (1280x960):
  A = (639,532)-(655,548)  B = (633,543)-(649,559)  Versatz (-6,+11), NCC = 0,998
Im 8-Bit-Referenzbild am selben Ort: NCC = 0,986.
Weitere Spitzenpaare (Alligator: (+6,-11) NCC 0,998, (+2,+9) NCC 0,998;
Wand: (+5,-11) NCC 0,998) verhalten sich identisch. Ein Duplikat, das nur im
Melder-Screenshot und nicht im Ruhe-HD existiert, gibt es nicht.

BELEG B - FENSTER-SKALIERUNG STATT SPIELBUG
-------------------------------------------
- Registrierung Screenshot -> hd.png per SIFT/RANSAC (deterministisch,
  cv2.setRNGSeed(0)): scale 0,968949, Offset (7,676; 2,813). Der Faktor ist
  nicht ganzzahlig; der Screenshot zeigt nur x 7,7..1192,7 des 1280 breiten
  HD-Frames (rechts ~87 px beschnitten).
- Kontrollsimulation: hd.png durch dasselbe Fenster-Raster gewarpt
  (hd -> 1223x987 -> 1280x960). Duplikat-Peaks im Alligator-Feld:
  Screenshot 610 Kacheln mit NCC>=0,90 / 345 mit >=0,95,
  Simulation 677 / 438; im Wandfeld 114/76 gegen 98/75. Die Peaks sind also
  Fenster-/Textur-Eigenschaft, nicht der Zieh-Moment.
- Korrektur zu 59b (uebernommene Ausgangslage, dort als "dominante
  Blockgroesse 2 px" notiert): 59b zaehlte nur Laeufe 2..16 und schloss
  Laenge 1 aus. Mit Laenge 1 dominieren 1-px-Laeufe im Screenshot
  (67,0 %), 2 px nur 14,2 %; nach Rueckrechnung auf das HD-Raster
  (shot_on_hd) sind die Werte nahe hd.png (eqH 0,239 gegen 0,249).
  Frame-weite 2-px-Bloecke existieren nicht.

BELEG C - AUFLOESUNGSKARTE (16x16 Spielpixel = 32x32 HD)
--------------------------------------------------------
Vergleich gegen zwei gleich behandelte Kontrollen: hd_roundtrip und
8bit_roundtrip (jeweils durch dasselbe Fenster-Raster gewarpt). Zellen:
H=HD-nah, 8=8bit-nah, m=gemischt, X=Zustand geaendert (Zug/Cursor), .=flach.
Zaehlung: H=351, 8=1, m=49, X=76, .=633, leer=90.
Die einzige 8bit-nahe Zelle ist (112,48) - der Mauszeiger (HD-Cursor gegen
8-Bit-Cursor), nicht Spielart. Zunge/Alligator sind HD-nah bzw.
zustandsgeaendert; ihre Laplace-Varianz auf dem HD-Raster (Zunge 995,
Alligator 610) liegt weit ueber 8bit_roundtrip (163 bzw. 86), d. h. HD-
Aufloesung mit Zieh-Zustand, kein 8-Bit-Fallback unter der HD-Ebene.

HD-QUELLE DER GEOMETRIE
-----------------------
Fenster-/Screenshot-Skalierung. Hintergrund 0030_voodoo-i.png und
Zungen-Layer 0030_voodoo-alligator-tongue_0000.png sind als HD-Art
vorhanden; Objekt 710 (Alligator) hat keinen eigenen HD-Eintrag, wird aber
im Screenshot nicht als blockiger 8-Bit-Sprite sichtbar. Kein Fix noetig.

UEBERNOMMEN (nicht neu gemessen)
--------------------------------
- Aus Lauf 59b: Ausgangsbefunde "dominante Blockgroesse 2 px", 27/285
  Peaks, Zunge NCC 0,489; diese Zahlen werden hier nur als Ausgangslage
  zitiert und in Punkt "Korrektur zu 59b" eingeordnet.
- Aus reports/sicht/59/meta.json: Raum-30-Objekte 710/711, HD-Eintraege,
  Zungen-bbox (264,120)-(288,160); als uebernommen gekennzeichnet.
Eigene Zahlen dieses Laufs stehen in ausgabe_59c.txt.

NACHRECHNEN (aus dem Repo-Wurzelverzeichnis)
-------------------------------------------
    python3 reports/konform/issue59c/messung_59c.py

Rohausgabe: reports/konform/issue59c/ausgabe_59c.txt

GRENZEN
-------
- Nur der Melder-Screenshot wurde gemessen; kein Spielstart, kein Fix, kein
  Asset-Tausch. hd/ und release/linux/ blieben unveraendert.
- Die Referenzen hd.png/8bit.png zeigen den Ruhezustand; der Zieh-Zustand
  weicht erwartungsgemaess am Alligator/Zunge ab. Genau deshalb wird die
  Aufloesung ueber gleich behandelte Roundtrip-Kontrollen klassifiziert und
  nicht ueber absolute Pixelgleichheit.
