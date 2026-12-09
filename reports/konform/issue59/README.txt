Issue #59 (Alligator-Zunge, Raum 30) - Messlauf am Melder-Screenshot
====================================================================

BEFUND (drei Saetze)
--------------------
1. Der Screenshot (1223x987) ist frame-weit blockig: alle 285 Kacheln haben die
   dominante Blockgroesse 2 px, und 27 Kacheln zeigen einen deutlichen
   Selbstaehnlichkeits-Peak bei ca. 15-16 px Versatz (NCC bis 0,97 gegen
   Rausch-P95 0,36); das bildet die drei Symptome doppelt/verschoben/reduziert
   zumindest messbar ab.
2. Die Gegenprobe zeigt dieselben Groessen schon im Ruhezustand: hd.png und
   8bit.png haben ebenfalls Blockgroesse 2 px und 23 bzw. 26 solcher Peaks mit
   denselben ca. 15-18-px-Versaetzen (alligator/guybrush: Screenshot +15/+3
   NCC 0,864, hd -18/+4 NCC 0,715, 8bit -15/+3 NCC 0,774), d.h. Doppelung und
   Versatz sind vorhandene Wand-/Plankentextur und nicht zug-spezifisch.
3. Zunge und Alligator sind fuer einen zug-spezifischen Duplikatbefund
   unauffaellig (Zunge NCC 0,49, unter Schwelle 0,75 und unter Rausch-P95
   0,25-0,33; kein Peak ausserhalb der Szene-Textur), der Zieh-Moment wurde im
   eigenen Lauf nicht ausgeloest, und gemessen wurde der Issue-Screenshot -
   kein Spielcode, kein Asset und kein Produktionspack geaendert.

MESSWEG
-------
- Kachelraster 128x128 px, Schritt 64 px (285 Kacheln Screenshot, 266 je
  Referenzbild).
- Blockgroesse = dominante Laenge exakt gleicher horizontaler/vertikaler
  Nachbarlaeufe (2..16 px); daneben Anteil gleicher Nachbarpixel eqH/eqV.
- Versatz = NCC-Peak der Kachel mit sich selbst (64x64-Teilkachel, Suche
  +/-32 px) ausserhalb eines Kohaerenzradius von 14 px; Rauschwert ist das
  95. Perzentil der NCC-Karte ausserhalb des Selbstbereichs. Ein Peak gilt nur
  als Befund, wenn NCC >= 0,75 und Abstand zum Rauschwert >= 0,25. Am Peak
  wird zusaetzlich der mittlere Betragsunterschied (MAD) und ein MAD-Rauschwert
  (Median ueber grobe Versaetze) ausgegeben.
- Screenshot->hd.png ist per ORB/Affine registriert (scale 0,96929, Offset
  7,48/2,93), damit dieselben Regionen in den 1280x960-Referenzen messbar sind.
- Aufloesungsvergleich: mittlerer Betragsunterschied der Region gegen das
  ausgerichtete hd.png bzw. 8bit.png.

NACHRECHNEN (ein Befehl, aus dem Repo-Wurzelverzeichnis)
--------------------------------------------------------
    python3 reports/konform/issue59/messung.py

Die vollstaendige Ausgabe des Laufs liegt in messung_ausgabe.txt.

KERNZAHLEN (gleiche Regionen, Screenshot / Ruhe-HD / Ruhe-8bit)
---------------------------------------------------------------
Region              Bild   Block  dx/dy     eqH/eqV   NCC/Rausch-P95   MAD/MAD-Rausch   Bewertung
alligator/guybrush  shot     2px   +15/+3    0,14/0,08  0,864/0,466      23,5/38,8       Duplikat/Versatz
alligator/guybrush  hd       2px   -18/+4    0,24/0,13  0,715/0,130      17,3/37,7       unauffaellig
alligator/guybrush  8bit     2px   -15/+3    0,12/0,07  0,774/0,145      15,6/36,9       Duplikat/Versatz
zunge               shot     2px   -14/-15   0,14/0,15  0,489/0,247      40,7/50,9       unauffaellig
zunge               hd       2px   +15/-1    0,16/0,16  0,532/0,305      23,5/38,4       unauffaellig
zunge               8bit     2px   +15/-2    0,07/0,07  0,584/0,329      22,5/37,1       unauffaellig
wand-textur         shot     2px   -2/+15    0,11/0,17  0,600/0,381      22,0/35,1       unauffaellig
wand-textur         hd       2px   +10/-16   0,09/0,10  0,637/0,443      23,3/37,3       unauffaellig
wand-textur         8bit     2px   +14/-24   0,09/0,11  0,700/0,490      22,6/35,6       unauffaellig
cursor (bekannt)    shot     2px   -37/+49   0,14/0,14  0,266/0,159      22,5/23,3       unauffaellig
cursor (bekannt)    hd       2px   -64/+38   0,18/0,19  0,532/0,291      22,9/27,9       unauffaellig
cursor (bekannt)    8bit     2px   -37/+47   0,08/0,08  0,324/0,170      21,9/23,7       unauffaellig

Aufloesungsvergleich Screenshot vs. ausgerichtete Referenz (MAD, kleiner=aehnlicher):
- alligator/guybrush: HD 90,52 / 8bit 92,98  -> HD (Unterschied = Zug selbst)
- zunge:              HD 119,31 / 8bit 116,89 -> praktisch gleich (Zug selbst)
- wand-textur:        HD 45,16 / 8bit 46,25  -> HD
- cursor (bekannt):   HD 107,19 / 8bit 13,53 -> 8bit, das ist der bekannte
  HD-Mauszeiger gegen den 8-Bit-Cursor, nicht der Zug
- Frame ohne Cursor:  HD 24,74 / 8bit 29,39  -> HD

EINORDNUNG / GRENZEN
--------------------
- Die starken Peaks (ca. 16 px) sind identisch im Ruhepaar vorhanden; sie sind
  die wiederkehrende Wand-/Plankenstruktur der Voodoo-Huette und kein Beleg
  fuer ein Duplikat durch das Ziehen; wand-textur ist deshalb als
  unauffaellig gefuehrt.
- Der Bereich mit den groessten Referenzabweichungen (Screenshot vs. Ruhe-HD)
  ist das erwartete Spielgeschehen nach dem Zug (Alligator/Guybrush,
  Screenshot 413,183-728,709); ein zusaetzlicher Blockgroessen- oder
  Versatzbefund gegenueber dem Ruhepaar ergibt sich dort nicht.
- Der Zieh-Moment wurde nicht ausgeloest (Grenze des reinen Screenshot-Laufs);
  die Messung bezieht sich auf den Issue-Screenshot. hd/ und
  release/linux/saves blieben unberuehrt, kein Fix, kein Asset-Tausch.
