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
