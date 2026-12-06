# BEFUND Issue #53x: I-Taste nach dem Laden (8-Bit vs. HD)

Lane `comi-c`, Branch `fix/lane-c53x`, Basis `origin/main` = `89d427c6`.
Nur Messung, kein Codefix.

## Frage

Oeffnet die I-Taste in einem geladenen Spielstand das Inventarbrett, und zwar
getrennt in 8-Bit-Referenz und HD-Komposit? Slots 99 (4 Items) und 4.

## Geruest (vor der Messung)

- Laufskript: `reports/konform/issue53/x/run_53x.sh <slot>`
- Zaehlung: `report/formkon`-unabhaengig mit
  `python3 reports/konform/issue53/x/count_board.py x/dumps_slotNN ...`
- Vorlage offenes Brett: `issue53/run_53m_slot99/dumps/h00088.ppm` / `r00088.ppm`
  (Lane comi-b, unveraendert gelesen).
- Dumps je Slot: `reports/konform/issue53/x/dumps_slot99/`, `.../dumps_slot04/`.

## Messung

Zustandslog: `reports/konform/issue53/x/dumps_slot99/hd_state.log` (Rahmen-Protokoll
des vorigen Laufs: `.agent-runs/run_20261206-073036.log`). PPMs aus
`reports/konform/issue53/x/dumps_slot99/`; offene Referenz aus
`/opt/data/worktrees/comi-b/reports/konform/issue53/run_53m_slot99/dumps/`
(`h00088.ppm` / `r00088.ppm`). HD-Vergleich ueber den `count_board.py`-Ausschnitt
1280x944, SD ueber 378x480. Slot 4 lag als Dump vor, wurde gemaess Auftrag
(nur Slot 99) nicht ausgewertet.

| Messpunkt | Wert | Quelle |
|---|---|---|
| Vor I-Taste, Dump 00092 (F=277) | Brett nein; HD mean 112.24; INVBOARD vis=2096 invActive=0 | `h00092.ppm`, `hd_state.log` F=277 |
| Erste I-Taste (F=278) | `INVKEY key ascii=105` path=key; `INVOPEN WRITE var=336 old=60920 new=61340`; INVBOARD vis 2096 -> 152704, invActive 0 -> 1 | `hd_state.log` F=278 |
| Dump 00093 (F=280) | Brett ja; SD `r00093` md5 `ffd29c70…` = `r00088`, Diff 0; HD mean 1.83, gt40 18818 (1.56 %) | `h00093.ppm`, `r00093.ppm` |
| Dump 00094 (F=283) | Brett ja; HD mean 1.80 | `h00094.ppm` |
| Itempositionen | SD-Brett byte-identisch zur offenen Referenz (md5 gleich), HD mean 1.83; Itempositionen wie Referenz | `r00093.ppm` vs `r00088.ppm`, `h00093.ppm` vs `h00088.ppm` |
| Zweite I-Taste (F=285) | `INVOPEN WRITE var=336 old=61340 new=61375`; INVBOARD vis 152704 -> 1936, invActive 1 -> 0 | `hd_state.log` F=285 |
| Nach zweiter I-Taste, Dump 00105 (F=316) | Brett nein; HD mean 112.19 | `h00105.ppm` |
| Rechtsklick-Kontrolle (F=358) | `INVKEY input area=2 … path=mouseScene zone=0 x=320 y=2`; INVBOARD vis 1472 -> 152704, invActive 0 -> 1 | `hd_state.log` F=358 |
| Dump 00130 (F=391) | Brett ja; HD mean 1.96; SD md5 = Referenz | `h00130.ppm`, `r00130.ppm` |
| Brettbereich / nicht-schwarze Pixel | Overlay `surf=2560x1888 pos=(0,0)` (vollflaechig); offen vs. geschlossen geaendert 980030/1208320 HD (81.11 %), 144289/181440 SD (79.52 %); nicht-schwarz offen 1185470 HD / 177157 SD, geschlossen 1207348 / 181255 | `hd_state.log`, `h00093/h00105.ppm`, `r00093/r00105.ppm` |

## Urteil

Ja, das Inventarbrett erscheint in Slot 99 auch im HD-Komposit: die erste
I-Taste oeffnet es bei F=278 (`INVKEY key ascii=105`, `INVOPEN var=336 60920->61340`,
`INVBOARD obj114 vis=2064->152704 invActive=0->1`), und Dump 00093 (F=280) ist im
8-Bit-Bild byte-identisch zur offenen Referenz (`r00088`) und im HD-Bild mit
mean_abs 1.83 praktisch gleich; geschlossen wird es erst durch die zweite, vom
Messskript zusaetzlich gesendete I-Taste bei F=285 (`INVOPEN var=336 61340->61375`,
`INVBOARD invActive=1->0`), nicht durch einen HD-Fehler. Der Post-Key-Dump 00105
zeigt es deshalb geschlossen; die Rechtsklick-Kontrolle oeffnet es erneut und
laesst es offen (Dump 00130, mean_abs 1.96).
