# BEFUND 53m – Sweep ueber vorhandene Spielstaende (Ist-Zahlen)

Branch `fix/lane-b53m`. Slot 60 war der letzte Lauf und wurde vom Zeitbudget
abgeschnitten (27 min). Dieses Dokument haelt **nur** die bereits gemessenen
Zahlen aus `reports/konform/issue53/run_53m_slot*/summary.txt` fest. Es werden
keine Zahlen neu erhoben und keine Ursache behauptet.

Quelle je Zeile: `reports/konform/issue53/run_53m_slot<PAD>/summary.txt`,
erzeugt mit `reports/konform/issue53/run_53m.sh <slot>` (Taste `i`, Fenster
vor/nach der Taste, Pixelvergleich letzter Dump vor gegen letzten Dump nach
der Taste; `sdpix*` derselbe Vergleich im 8-Bit-Referenzbild `r<idx>.ppm`).

## Gemessene Slots

| Slot | Raum | Inventar | board | pixfrac HD | pixfrac 8-Bit |
|---|---|---|---|---|---|
| 0 | 25 | 0 | yes (invactive 26) | 0,00 | 2,00 |
| 99 | 14 | 4 | yes (invactive 21) | 92,45 | 84,22 |
| 4 | 9 | 0 | no | 2,29 | 1,39 |
| 5 | 84 | 16 | no | 23,84 | 22,19 |
| 60 | 11 | 1 | no | 19,59 | 89,12 |

Rohzeilen (unveraendert aus den `summary.txt`):

```text
slot=0 room=25 inv=0 board=yes inv_before=1 inv_after=1 invactive=26 overlay=26 pixdiff=46 pixtotal=1228800 pixfrac=0.00 sdpixdiff=2846 sdpixfrac=2.00 keyevents=5 loadcode=0
slot=99 room=14 inv=4 board=yes inv_before=0 inv_after=1 invactive=21 overlay=21 pixdiff=1135984 pixtotal=1228800 pixfrac=92.45 sdpixdiff=152815 sdpixfrac=84.22 keyevents=3 loadcode=0
slot=4 room=9 inv=0 board=no inv_before=0 inv_after=0 invactive=0 overlay=0 pixdiff=28090 pixtotal=1228800 pixfrac=2.29 sdpixdiff=4281 sdpixfrac=1.39 keyevents=1 loadcode=0
slot=5 room=84 inv=16 board=no inv_before=0 inv_after=0 invactive=0 overlay=0 pixdiff=292929 pixtotal=1228800 pixfrac=23.84 sdpixdiff=68176 sdpixfrac=22.19 keyevents=1 loadcode=0
slot=60 room=11 inv=1 board=no inv_before=0 inv_after=0 invactive=0 overlay=0 pixdiff=240680 pixtotal=1228800 pixfrac=19.59 sdpixdiff=273782 sdpixfrac=89.12 keyevents=1 loadcode=0
```

## n/a-Slots (Abbruchzeile)

Slots 1, 2, 9, 14, 19, 24, 40: `userPut` kam nicht. Slot 1/9/14/19/24/40
enden mit `INVKEY exec entry ... room=87`, Slot 2 mit `userPut=0 room=52`.

```text
slot=1 n/a loadcode=0 room=87 inv=0 board=n/a invactive=0 overlay=0 last=[F=440 INVKEY exec entry mks=0 userPut=1 room=87 ver=8]
slot=2 n/a loadcode=0 room=52 inv=15 board=n/a invactive=0 overlay=0 last=[F=506 INVKEY exec entry mks=0 userPut=0 room=52 ver=8]
slot=9 n/a loadcode=0 room=87 inv=0 board=n/a invactive=0 overlay=0 last=[F=13 INVKEY exec entry mks=0 userPut=1 room=87 ver=8]
slot=14 n/a loadcode=0 room=87 inv=0 board=n/a invactive=0 overlay=0 last=[F=13 INVKEY exec entry mks=0 userPut=1 room=87 ver=8]
slot=19 n/a loadcode=0 room=87 inv=0 board=n/a invactive=0 overlay=0 last=[F=13 INVKEY exec entry mks=0 userPut=1 room=87 ver=8]
slot=24 n/a loadcode=0 room=87 inv=0 board=n/a invactive=0 overlay=0 last=[F=13 INVKEY exec entry mks=0 userPut=1 room=87 ver=8]
slot=40 n/a loadcode=0 room=87 inv=0 board=n/a invactive=0 overlay=0 last=[F=433 INVKEY exec entry mks=0 userPut=1 room=87 ver=8]
```

## Ablesbare Beobachtung (ohne Ursache)

Die Inventar-Theorie ist mit diesen Zahlen widerlegt: Slot 0 oeffnet
(`board=yes`) mit 0 Gegenstaenden, Slot 60 nicht (`board=no`) mit 1 Gegenstand.
Der gemeldete Fall (Gegenstand vorhanden, Brett kommt nicht) ist in
**Slot 60 / Raum 11** reproduziert.

Offen ist, ob `board=no` in Slot 60/11 stimmt: die Spalte stammt aus den
Zaehlern `INVBOARD ... invActive=1` und `overlay deferred=1`; gleichzeitig
aendern sich 19,59 % der HD-Pixel und 89,12 % der 8-Bit-Pixel. Ob das Brett
gezeichnet wird und die Zaehler es nicht sehen, oder ob sich etwas anderes
(Kamera, Cursor, Raumwechsel) aendert, ist mit dieser Tabelle nicht
entschieden.

---

# Nachtrag – Slot 60 / Raum 11 visuell entschieden

## Lauf

```bash
cd /opt/data/worktrees/comi-b
DISPLAY=:99 xdpyinfo >/dev/null || { echo "kein Xvfb :99"; exit 1; }
pgrep -x scummvm && { echo "alter scummvm laeuft"; exit 1; }
timeout -k 5 180 bash reports/konform/issue53/run_53m.sh 60
cat reports/konform/issue53/run_53m_slot60/summary.txt
```

Ergebnis dieses Laufs (Taste `i`):

```text
slot=60 room=11 inv=1 board=no inv_before=0 inv_after=0 invactive=0 overlay=0 pixdiff=208522 pixtotal=1228800 pixfrac=16.97 sdpixdiff=265566 sdpixfrac=86.45 keyevents=1 loadcode=0
```

Die Taste kommt an: `F=81 INVKEY input area=4 val=105 mode=1 script=32 room=11 path=key`
(`grep -a 'INVKEY input' reports/konform/issue53/run_53m_slot60/hd_state.log`).

Aufbewahrte Dumps (`HD_CAPTURE_STEP=3`, `frames.txt`):

- vor der Taste: `dumps/h00025.ppm` (frame 78) und `dumps/r00025.ppm`
- stabil nach der Taste: `dumps/h00036.ppm` (frame 108) und `dumps/r00036.ppm`

## Rechteckvergleich (Brett = obj114, 0,0 640x472)

```bash
cd /opt/data/worktrees/comi-b/reports/konform/issue53
python3 run_53m_rectcheck.py run_53m_slot60 00025 00036 run_53m_slot99/dumps/h00088.ppm
```

```text
HD Brettrechteck (0,0)-(1280,944)
HD pre/post            mean_abs=  1.37  >40=  0.24%  ident= 83.85%
  HD Band 0 y=0..236   mean_abs=  0.06  >40=  0.06%  ident= 99.41%
  HD Band 1 y=236..472 mean_abs=  0.07  >40=  0.04%  ident= 99.56%
  HD Band 2 y=472..708 mean_abs=  0.27  >40=  0.18%  ident= 94.96%
  HD Band 3 y=708..944 mean_abs=  5.09  >40=  0.69%  ident= 41.50%
8-Bit Brettrechteck (0,0)-(640,472)
SD pre/post            mean_abs= 38.80  >40= 81.31%  ident= 12.62%
  SD Band 0 y=0..118   mean_abs= 46.65  >40= 82.58%  ident=  9.89%
  SD Band 1 y=118..236 mean_abs= 37.55  >40= 81.82%  ident= 11.62%
  SD Band 2 y=236..354 mean_abs= 35.89  >40= 87.24%  ident=  9.84%
  SD Band 3 y=354..472 mean_abs= 35.09  >40= 73.62%  ident= 19.14%
Phasenvergleich HD (auf 640x480) gegen 8-Bit im Brettrechteck
HDpre  vs SDpre        mean_abs=  4.45  >40=  2.27%  ident=  0.42%
HDpre  vs SDpost       mean_abs= 40.35  >40= 81.93%  ident=  0.04%
HDpost vs SDpre        mean_abs=  5.23  >40=  2.36%  ident=  0.30%
HDpost vs SDpost       mean_abs= 40.10  >40= 81.91%  ident=  0.29%
Abstand gegen bekannt offenes Brett (run_53m_slot99/dumps/h00088.ppm)
HDpre  vs Vorlage      mean_abs= 49.77  >40= 91.78%  ident=  0.06%
HDpost vs Vorlage      mean_abs= 49.83  >40= 91.82%  ident=  0.06%
```

NEAREST-Zooms des unteren Rechteckteils (HD y=600..960, 8-Bit y=300..480)
liegen als `run_53m_slot60/rect_hd_zoom_post_pre.png`,
`rect_hd_zoom_post.png`, `rect_sd_zoom_pre.png` und `rect_sd_zoom_post.png`
neben den Dumps.

Im HD-Rechteck aendern sich die oberen drei Viertel praktisch nicht
(Baender 0-2: 0,06 / 0,04 / 0,18 % ueber 40); im 8-Bit-Rechteck aendern sich
alle vier Baender (73,62-87,24 %). Der HD-Nachher-Zustand gleicht dem
8-Bit-**Vorher**-Zustand (mean_abs 5,23), nicht dem 8-Bit-Nachher-Zustand
(40,10). Gegen ein bekannt offenes Brett (Slot 99, `invActive=1`, overlay
deferred) bleibt das HD-Rechteck sowohl vorher als auch nachher weit entfernt
(mean_abs 49,77 / 49,83, identisch 0,06 %).

Dass der 8-Bit-Nachher-Zustand wirklich das offene Brett zeigt, belegt der
Vergleich derselben Referenz mit dem offenen Slot-99-Brett (linke 378 Spalten,
weil `r00088.ppm` 378x480 ist):

```bash
cd /opt/data/worktrees/comi-b/reports/konform/issue53
python3 - <<'PY'
from PIL import Image
import numpy as np
def A(p): return np.asarray(Image.open(p).convert('RGB')).astype(int)
t=A('run_53m_slot99/dumps/r00088.ppm')
for n,p in [('vorher','run_53m_slot60/dumps/r00025.ppm'),
            ('nachher','run_53m_slot60/dumps/r00036.ppm')]:
    a=A(p)[:472,:378]
    d=np.abs(a-t[:472,:378])
    print(n, 'mean_abs=%.2f >40=%.2f%% ident=%.2f%%' % (
        d.mean(),100*(d.max(axis=2)>40).mean(),100*(d.max(axis=2)==0).mean()))
PY
```

```text
vorher  mean_abs=53.16 >40=92.22% ident=0.01%
nachher mean_abs=13.31 >40=12.93% ident=83.19%
```

## Zweiter Eingabepfad: Rechtsklick (320,2)

```bash
timeout -k 5 180 bash reports/konform/issue53/run_53m_rclick.sh 60
cat reports/konform/issue53/run_53m_rclick_slot60/summary.txt
cd /opt/data/worktrees/comi-b/reports/konform/issue53
python3 run_53m_rectcheck.py run_53m_rclick_slot60 00048 00049 run_53m_slot99/dumps/h00088.ppm
```

Der Rechtsklick kommt an: `F=149 INVKEY input area=2 val=0 mode=2 script=32 room=11 path=mouseScene zone=0 x=320 y=2`.
Der Prozess endet danach mit `timeout: the monitored command dumped core`; die
Dumps `h00048.ppm` (frame 147, vorher) und `h00049.ppm` (frame 150, nachher)
liegen vor.

```text
HD pre/post            mean_abs=  0.97  >40=  0.29%  ident= 89.30%
  HD Band 0 y=0..236   mean_abs=  0.44  >40=  0.39%  ident= 98.96%
  HD Band 1 y=236..472 mean_abs=  0.07  >40=  0.04%  ident= 99.56%
  HD Band 2 y=472..708 mean_abs=  0.33  >40=  0.16%  ident= 95.32%
  HD Band 3 y=708..944 mean_abs=  3.03  >40=  0.57%  ident= 63.36%
SD pre/post            mean_abs= 38.56  >40= 81.33%  ident= 13.56%
HDpre  vs SDpre        mean_abs=  4.37  >40=  2.27%  ident=  0.26%
HDpre  vs SDpost       mean_abs= 40.09  >40= 81.94%  ident=  0.04%
HDpost vs SDpre        mean_abs=  4.81  >40=  2.31%  ident=  0.26%
HDpost vs SDpost       mean_abs= 39.93  >40= 81.93%  ident=  0.04%
HDpre  vs Vorlage      mean_abs= 49.79  >40= 91.79%  ident=  0.06%
HDpost vs Vorlage      mean_abs= 49.79  >40= 91.65%  ident=  0.00%
```

Also auch per Rechtsklick: 8-Bit-Brettrechteck aendert sich (81,33 %), HD-Rechteck
nicht (0,29 %) und bleibt im geschlossenen Phasezustand (`HDpost vs SDpre`
4,81 gegen `HDpost vs SDpost` 39,93).

## Urteil

**(b) Das Brett fehlt im HD-Bild wirklich**: Der Oeffnen-Pfad fuer das HD-Brett
endet an der Sichtbarkeitsschwelle `visiblePixels > sw * sh / 4` in
`scummvm/fork/engines/scumm/gfx.cpp:3330` und `gfx.cpp:3365`, sonst laeuft er in
`gfx.cpp:3376` (`step25_culled++`); die Logzeile
`F=81 INVBOARD obj114 vis=0 sw=640 sh=472 need=75520 invActive=0 invOpen=0 room=11 userPut=122 frame=81`
belegt, dass `invActive` nach der ankommenden Taste nicht gesetzt wird, obwohl
die 8-Bit-Referenz im selben Lauf das offene Brett zeigt.

Kein Fix in diesem Lauf: die Schwelle haengt an der Zaehlung gegen
`_hdCleanBackground`; eine Aenderung waere kein Einzeiler mit
Vorher/Nachher-Messbeleg im Zeitbudget.
