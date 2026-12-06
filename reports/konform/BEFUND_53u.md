# BEFUND 53u – Items im geoeffneten HD-Brett (Zeichenreihenfolge)

Branch `fix/lane-b53u`, Basis `origin/main` = `83052855`. Nur dieser Konflikt
wird geloest; Item-Pfad, Brett-Gate (#52) und Objektpfad bleiben unveraendert.

## Frage

Zeigt das geoeffnete HD-Inventarbrett die vier Gegenstaende, so wie das
8-Bit-Bild sie zeigt? Messort: Raum 22, Feld 51 (Ego 380,420), Brett per
Rechtsklick `rclick 320 2`.

## Fix (Kandidat 1)

Die Inventaritems aus Schritt 2.5b werden mit Surface und Zielrechteck
gemerkt. Nach dem verzoegerten Brett (2.6c) werden genau diese Rechtecke
erneut deckend (Alpha >= 128, wie 2.5b) in `_hdComposite` geschrieben:

- Merken: `scummvm/fork/engines/scumm/gfx.cpp:2255-2264` (Struktur/Array),
  `gfx.cpp:3873-3876` (`inventar && obj_nr != 114`).
- Neuzeichnen nach dem Brett: `gfx.cpp:4985-5008`; Log
  `step2.6d inv-items-over-board: items=4 drawn=93583`.
- Das Brett selbst bleibt unveraendert spaet: `gfx.cpp:4959-5010` (2.6c nach
  2.6b). Damit bleibt #37 erhalten, die Items liegen wie im 8-Bit-Bild
  darueber. Kein neuer Default-Schalter.

## Laeufe

`reports/konform/issue53/run_53u.sh` (Vorlage `run_53t.sh`), Spielstand 99,
Brett in Raum 14 mit `key i` schliessen, `room 22`, `walk 380 420`, `dump`,
`rclick 320 2`, warten, `dump`. Dumps unter
`reports/konform/issue53/run_53u/dumps`, `HD_DUMP_SEQ=1 HD_DUMP_REF=1
HD_CAPTURE_STEP=2`.

- VORHER (`origin/main`-Binaerstand): `pre=00036 frame=224` (Brett zu),
  `post=00049 frame=263` (Brett offen, `inv_after=1 active=1`).
- NACHHER (Fix gebaut ueber `build-lane.sh`, rc=0): `pre=00031 frame=262`,
  `post=00044 frame=301` (`inv_after=1 active=1`). Log: 2.6c
  `drawn=4137910`, 2.6d `items=4 drawn=93583`.

## Messung Item-Kaesten

HD-Kaesten `x=200/380/560/740, y=360, 160x112`; 8-Bit `x=100/190/280/370,
y=180, 80x56`; leerer Slot `x=460` (HD `x=920`). Befehl/Code und Ausgabe:
`reports/konform/issue53/run_53u/messung.txt`. Paarweise Unterscheidbarkeit
der vier Item-Kaesten (Mittel ueber 6 Paare):

| Ebene | `mean_abs` | `pixels_gt40` |
|---|---|---|
| HD VORHER (`main`) | 9.19 | 2.6 % |
| HD NACHHER (Fix) | **36.34** | **39.3 %** |
| 8-Bit VORHER | 33.77 | 37.0 % |
| 8-Bit NACHHER | 33.77 | 37.0 % |

`mean_abs` je Item gegen den leeren Slot:

| Item x (8-Bit) | HD VORHER | HD NACHHER | 8-Bit (vor/nach) |
|---|---|---|---|
| 100 | 9.2 | 21.9 | 20.4 |
| 190 | 12.3 | 40.1 | 37.2 |
| 280 | 11.2 | 26.5 | 23.7 |
| 370 | 8.6 | 16.0 | 15.1 |

Ergebnis: NACHHER unterscheiden sich die vier HD-Kaesten klar voneinander
(36.34 / 39.3 %) und vom leeren Slot; VORHER lagen sie auf Leer-Slot-Niveau
(9.19 / 2.6 %). Das 8-Bit-Bild ist zwischen VORHER und NACHHER pixelgleich:
Vollbild-Differenz `r00049` gegen `r00044` = **0 Pixel**.

Vergleichsbild: `reports/konform/issue53/53u_vergleich.png` (Brettbereich
`x=150..950, y=320..520`, NEAREST 2x; VORHER/NACHHER, rote Kaesten =
Item-Rechtecke).

## Kontrolle 1: Brett weiterhin ueber Raumobjekten (#37)

Dasselbe Bild, VORHER/NACHHER: Der Brettbereich oben (`y=0..320`) ist
pixelgleich (0 Differenzpunkte). Ausserhalb der vier Item-Textur-Rechtecke
bleiben nur 24 Differenzpunkte an `x=1237..1243, y=435..440` (rechter Rand,
Frame-Zeitpunkt), der Brettkoerper selbst ist unveraendert. Das Brett wird
weiter nach 2.6b/2.6c gezeichnet (2.6c `drawn=4137910` je offenem Frame) und
deckt das Raumbild; die Items liegen erst danach darueber. Im
Vergleichsbild ist die Brettkante ueber dem Raum zu sehen.

## Kontrolle 2: Geschlossenes Inventar (#52)

- Literal (`run_53u.sh closed`, nur Laden + `room 22`, kein `rclick`/`i`):
  **nicht 0**. `INVBOARD overlay deferred=1` = 89 (6 in Raum 14, 83 in
  Raum 22), 2.6c-Logzeilen = 3, 2.6d = 0. Ursache ist der Spielstand, nicht
  2.6d: Beim Laden schaltet `userPut` von 0 auf 1, waehrend `obj114` sichtbar
  bleibt (`F=128 room=14 vis=98944 > need=75520 userPut=1`). Dieser Lauf ist
  damit kein geschlossener Inventarzustand. 2.6d zeichnet nur, wenn 2.6c
  bereits deferred war und INV-BLAST-Items gemerkt wurden; es erzeugt kein
  Brett.
- Tatsaechlicher #52-Test (`run_53u.sh nortclick`: wie Hauptlauf inkl.
  Schliessen in Raum 22, aber ohne finalen Rechtsklick): vom Pre-Dump
  `frame=261` bis Post-Dump `frame=321` sind `INVBOARD overlay deferred=1`,
  `step2.6c inv-board`, `step2.6d` und `INV-BLAST` je **0**, `inv=0
  active=0`. Geschlossen bleibt geschlossen.

## Grenzen

- Nur Feld 51, je ein Lauf pro Zustand, ein ScummVM-Prozess.
- Der Literal-Kontrolllauf nach Vorgabe erreicht auf diesem Spielstand keine
  0, weil der geladene Stand das Brett bereits zeigt; das ist offen gelegt und
  durch den `nortclick`-Lauf als eigentlicher #52-Beleg ergaenzt.
- Die 24 Randdifferenzpunkte ausserhalb der Items sind nicht Brettflaeche; der
  Brett-Obenbereich ist exakt 0. PPM-Dumps werden nicht committet, nur
  Textlogs.
