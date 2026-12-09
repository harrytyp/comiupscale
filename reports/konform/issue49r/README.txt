Der 49d-Kandidat war rund 4x zu gross, weil er das Bullseye-Asset (Objekt 152, bbox 180x180) als Groessenreferenz nahm statt den Cursor; das Ist-Asset ist 64x76, und Commit 52775eaa hat 49d nur zurueckgenommen, ohne dies zu beziffern.
Die SD-Glyphe misst 16x19 Pixel (173 deckende px), x4 ergibt exakt 64x76 an (108,64); die beiden #35-BMPs enthalten dagegen nur eine weisse 80x14-Leiste und taugen nicht als Formquelle.
49r zeichnet diese SD-Silhouette hart als schwarze Kontur mit weisser bzw. (255,20,0) Fuellung, trifft die deckende bbox exakt 64x76 an x=108/y=64 und hat 2768 deckende Pixel.
Mit derselben Methode wie 49d gemessen hat 49r 436 Kanten >128, keine weiche Kante (0 zwischen 24 und 128) und 100% Form-IoU zur SD-Silhouette, waehrend der bilineare SD-Upscale (BEFUND_49) 0 harte Kanten und das Ist-Asset 407 weiche Kanten hat.
Nachrechnen: python3 reports/konform/issue49r/measure_candidate49r.py; die 49d-Zahlen sind aus reports/konform/issue49d/messung_49d.txt uebernommen.
