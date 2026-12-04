# BEFUND 8 – Raum 40: braune Flaechen sind Schiffsrumpf, nicht Schatten

**Entscheidung vorab: Die braunen Flaechen (Mittel um `100/39/23`) sind der
Schiffsrumpf, gezeichnet von **Kostuem 0244 / 0245** (Akteur 2 und 18). Sie sind
nicht die Schattenfamilie des #8-Fixes (`R 140..205 / G 30..80 / B <= 15`).
Der frueher genannte Bereich von 35000..60000 braunen Pixeln auf blauem Wasser
entsteht durch die abgeschnittene 8-Bit-Referenz und ist mit voller Referenz nicht
reproduzierbar: es bleiben 90 breite Brauntoene auf 8-Bit-Wasser.**

## 1. Laeufe (derselbe Frame, Referenz voll)

Aufnahmeantrieb wie in `scummvm/fork/engines/scumm/scumm.cpp:4056-4135`.
`HD_SCROLL_HOLD=400` haelt den Rasterindex auf 0; das Raumskript verschiebt die
Kamera in der Senkrechten trotzdem um 5 px/Bild (`cam.txt`: `sdTop` 102..67).
Fuer die Messung zaehlt nur Frame 0; HD-Komposit und 8-Bit-Referenz werden in
demselben Frame geschrieben und zeigen dasselbe Fenster.

**Lauf A – volle Referenz (ausgewertet).** Kamera links, `sdX=0`, dadurch fuellt
die 8-Bit-Ebene die volle Breite (640 px), nicht nur `vs->w - xstart`.

```
cd /opt/data/local/comi-hd-repo/run
FIFO=/opt/data/tmp/jev_cmd_comi-hd-repo.fifo
rm -f $FIFO && mkfifo $FIFO
DISPLAY=:99 JEV_CMD_FIFO=$FIFO \
  HD_CAPTURE_ROOM=40 HD_DUMP_SEQ=1 HD_EXIT_AFTER=300 \
  HD_DUMP_DIR=/opt/data/local/comi-hd-repo/reports/konform/issue8/raum40_dump \
  HD_SCROLL_TEST=1 HD_SCROLL_HOLD=400 HD_SCROLL_STEP=160 \
  HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1 HD_FIXED_DELTA=20 \
  HD_TRACE_DRAW=1 HD_EXIT_AFTER_SHOTS=8 \
  /opt/data/local/comi-hd-repo/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=40 comi > .../raum40_dump/run.log 2>&1
cp hd_state.log .../raum40_dump/hd_state.log      # Log liegt im Arbeitsverzeichnis
```

`cam.txt` Zeile 0: `00000 0 102 640 480 ... ref=640x480`. Die Referenz
`r00000.ppm` ist 640x480; rechts davon wird nichts verglichen.

**Lauf B – Alpha/Geometrie.** Gleicher Aufbau, zusaetzlich `HD_ALPHA_SPY=1`,
`HD_EXIT_AFTER_SHOTS=4`, Ziel `.../raum40_spy`. Hier ist `sdX=252` und die
Referenz 388 px breit; dieser Lauf dient nur den `ALPHASPY`-Zeilen und der
Kostuem-Geometrie, nicht dem Wasser-Vergleich.

## 2. Die drei entscheidenden Zahlen

Skript (liest beide Laeufe, gibt auch `raum40_messung.json` aus):

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue8/mess_raum40.py
```

**a) Braune Pixel und Lage.** Im gueltigen Fenster von Lauf A (Frame 0):

| Maske | Pixel | Mittel RGB | Raum-BBox (x0,y0,x1,y1) |
|---|---:|---|---|
| braun `100/39/23` +-40/25/25 | 1178 | 85,8 / 45,3 / 27,9 | 168,0 / 135,0 / 243,5 / 292,5 |
| braun breit (R 70..140, R>G+20, R>B+20) | 2237 | 114,1 / 74,5 / 38,9 | 168,0 / 135,5 / 243,5 / 292,5 |
| braun breit **auf 8-Bit-Wasser** | **90** | 107,6 / 53,8 / 43,6 | 168,5 / 141,0 / 242,0 / 292,5 |

Die `DRAW kostuem`-Zeilen aus `hd_state.log` (Trace, F=0) liefern fuer dasselbe
Bild:

```
F=0 DRAW kostuem actor=2  costume=0244 cel=0 hd=(668,536) 8bit=(167,134) blit=312x648
F=0 DRAW kostuem actor=18 costume=0245 cel=0 hd=(672,544) 8bit=(168,136) blit=320x464
```

Umgerechnet auf Raumkoordinaten (`sdX + hd/4`):

| Kostuem | Raum-BBox |
|---|---|
| 0244 | 167,0 / 134,0 / 245,0 / 296,0 |
| 0245 | 168,0 / 136,0 / 248,0 / 252,0 |

Die Brau-BBox `168..243,5 / 135..292,5` liegt **vollstaendig** in der BBox von
Kostuem 0244 (und im Ueberlapp mit 0245). Ausserhalb der beiden Schiffskostueme
gibt es keine braune Flaeche. `BEFUND_31d.md` belegt bereits an Raum 41, dass
Akteur 2 = Kostuem 0244 und Akteur 18 = Kostuem 0245 die beiden Schiffe sind.

**b) Braunfilter je Kostuem.** `step2.6 costumes ... schatten=16989` (F=0,
`hd_state.log`). Die `ALPHASPY`-Zeilen desselben Frames:

```
F=0 ALPHASPY ai=2  akos=244 cel=0 schatten=3 ... a0schatten=0 opak=47249 halb=13407
F=0 ALPHASPY ai=18 akos=245 cel=0 schatten=3 ... a0schatten=0 opak=85385 halb=8546
```

Beide gezeichneten Kostueme sind 0244/0245. `a0schatten=0` heisst: der
Alpha-0-Schattenzweig hat **nicht** gefeuert. Also stammen alle 16989
`step26_shadow`-Treffer des Frames aus dem Braunfilter, und der Braunfilter
trifft Kostuem 0244/0245 (16989 - 0 = **16989 px/Frame**). Das ist aber die
hellere Familie `140..205 / 30..80 / <=15` (Mittel im Endbild `170,4 / 44,6 / 8,7`,
142 px), nicht die gemessene Rumpffamilie um `100/39/23`.

**c) Deckung / Rand.** Die `100/39/23`-Punkte liegen ausserhalb des
Braunfilters und ausserhalb des Alpha-0-Schattenzweigs (`a0schatten=0`,
`step26_shadow` dort 0). Sie werden im Zweig `alpha == 255` geschrieben; die
`opak`-Zaehler belegen das (0244: 47249, 0245: 85385 deckende Punkte je Frame).
Im gueltigen 8-Bit-Fenster gibt es **0** dunklere Wasserpixel (Wasser-Luma ueberall
46,1; Schwelle `< Median-15`), also auch keinen 8-Bit-Schatten, der hier
durchscheinen koennte. Nur 90 der 2237 breiten Brauntoene liegen ueberhaupt auf
8-Bit-Wasser (4,0 %), die uebrigen auf 8-Bit-Braun/Dunkel (49,5 %) oder sonstigem
8-Bit-Inhalt (46,4 %).

## 3. Warum die frueheren 35000..60000 Pixel nicht stimmen

Im alten Vergleichslauf `run40_r5_before` ist `sdX=172`; die 8-Bit-Referenz ist
dort nur 468 px breit (`vs->w - xstart`), waehrend der HD-Komposit 640 Raum-Pixel
zeigt. Rechts von Raum-x = 640 (ppm x >= 936) ist die Referenz undefiniert; in
diesem Streifen liegen im alten `h00000.ppm` allein 196296 Pixel der engen
Braunfamilie und 227969 der breiten. Ein Vergleich dort zaehlt HD-Schiffsrumpf
gegen undefinierte/als Wasser gelesene 8-Bit-Flaeche. Mit voller Referenz
(Lauf A) bleibt von der Mismatch-Flaeche nur **90 px** uebrig.

## 4. Ergebnis

**Braune Flaechen = Schiffsrumpf (Kostuem 0244/0245).** Der #8-Braunfilter
trifft dieselben Kostueme zwar mit 16989 px/Frame, aber das ist deren hellere
Schattenfamilie (`140..205`); die untersuchten `100/39/23`-Flaechen sind opaker
Rumpf und werden nicht vom Filter geschrieben/entfernt. Keine Codeaenderung.

Rohdaten: `reports/konform/issue8/raum40_dump/` (Lauf A, inkl. `hd_state.log`,
`cam.txt`, `frames.txt`, `h00000.ppm`, `r00000.ppm`) und
`reports/konform/issue8/raum40_spy/` (Lauf B, `ALPHASPY`). Skript:
`reports/konform/issue8/mess_raum40.py`, Messwerte `.../raum40_messung.json`.
