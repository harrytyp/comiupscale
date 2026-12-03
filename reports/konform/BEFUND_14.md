# Befund Issue #14 — Erster Asset-Auftritt ruckelt

Status: Baseline gemessen (Raum 10). Fix folgt.

## Aufbau der Messung

- `HDAssetManager::loadBackground`: loggt `hdperf: lade hintergrund room=… ms=… w=… h=… cache=kalt`.
- `HdObjectManager::loadObject` / `getObjectSurface`: loggt `hdperf: lade objekt obj=… room=… state=… ms=… call=<Aufrufstelle> cache=kalt`.
- `HdCostumeManager::loadCostume`: loggt `hdperf: lade kostuem akos=… frame=… ms=… call=<Aufrufstelle> cache=kalt`.
- Frame-Zeit: `hdperf: bildzeit … max … ms …` (Fenster zu 30 Runden) plus `FRAME-TIMING: avg=… max=…`.
- Raum-Eintritt: `hdperf: raumeintritt room=… bg=… davor=… vorladung=… rest=… erstes_bild=…`.
- Die `hdperf`-Zeilen gehen ueber `hdPrintf` in `hd_state.log` im Arbeitsverzeichnis; die
  normalen Engine-Ausgaben in die umgeleitete Logdatei.

## Baseline Raum 10 (Kanonen-Szene, Skelett-Boote)

Lauf: `HD_EXIT_AFTER=400`, `--boot-param=10`, keine Dumps.
Rohdaten: `reports/konform/issue14/baseline_room10.log` (stdout) und
`reports/konform/issue14/baseline_room10.hd_state.log` (`hd_state.log`).

### Raumeintritt (Frame 0)

```
F=0 hdperf: raumeintritt room=10 t0=1998 bg=92 ms davor=109 ms vorladung=708 ms rest=382 ms erstes_bild=1291 ms dekodes=13
```

- Hintergrund Raum 10 kalt: `F=0 hdperf: lade hintergrund room=10 ms=92`.
- Objekt `inventory-bg-object` kalt im Renderpfad: `F=0 … obj=114 room=3 state=0 ms=136 … call=render-raumobj`.
- Vorladen beim Eintritt: 13 protokollierte Cels, Summe 162 ms; zusaetzlich stiller
  Bereichsvorlauf (naechste 8 Bilder je Figur), Gesamtblock 708 ms.

### Erster kalter Asset-Auftritt im Renderpfad

Der erste Bildaufbau nach dem Eintritt (Frame 1) dekodiert zwei Kostuem-Cels kalt:

```
F=1 hdperf: lade kostuem akos=45 frame=5 ms=83 w=0 h=0 call=render cache=kalt
F=1 hdperf: lade kostuem akos=44 frame=16 ms=0 w=0 h=0 call=render cache=kalt
F=1 hdperf: lade kostuem akos=35 frame=4 ms=36 w=0 h=0 call=render cache=kalt
```

Kaltlast dieses Frames: **119 ms** (83 + 36 + 0).

Die Animation laeuft danach weiter in neue, nicht vorgeladene Cels:

```
F=2  akos=35 frame=3 ms=37
F=3  akos=35 frame=2 ms=37
F=4  akos=35 frame=1 ms=36
F=5  akos=35 frame=0 ms=36
F=10 akos=45 frame=15 ms=76
F=11 akos=45 frame=16 ms=77
F=12 akos=45 frame=17 ms=81
F=13 akos=45 frame=18 ms=112
F=15 akos=45 frame=20 ms=123
```

Summe aller kalten Ladevorgaenge im Renderpfad F=1..F=29: **1818 ms in 59 Aufrufen**.

### Frame-Zeit: betroffener Frame gegen ruhige Frames

`hdperf: bildzeit`/`FRAME-TIMING` fassen jeweils 30 Runden zusammen; der Maximalwert des
ersten Fensters ist der betroffene Eintritts-/Erstbild-Frame, die spaeteren Fenster sind
der eingeschwungene Zustand.

| Fenster | bildzeit avg | bildzeit max | FRAME-TIMING avg | FRAME-TIMING max |
|---|---:|---:|---:|---:|
| F=30 (Eintritt + erste Animation) | 403 ms | **1199 ms** | 351 ms | **1184 ms** |
| F=60 | 281 ms | 374 ms | 235 ms | 330 ms |
| F=90 | 303 ms | 426 ms | 257 ms | 381 ms |
| F=120 | 288 ms | 396 ms | 242 ms | 347 ms |
| F=150 | 289 ms | 428 ms | 244 ms | 382 ms |
| F=180 | 287 ms | 399 ms | 241 ms | 355 ms |
| F=210 | 295 ms | 408 ms | 249 ms | 362 ms |
| F=240 | 280 ms | 373 ms | 236 ms | 329 ms |
| F=270 | 281 ms | 370 ms | 236 ms | 326 ms |
| F=300 | 292 ms | 374 ms | 247 ms | 329 ms |
| F=330 | 271 ms | 370 ms | 227 ms | 325 ms |
| F=360 | 275 ms | 373 ms | 230 ms | 328 ms |
| F=390 | 292 ms | 394 ms | 247 ms | 349 ms |

Der Eintrittsframe liegt mit 1184–1199 ms rund **3,3×** ueber dem steady-state-Maximum
(325–428 ms). Der Grossteil davon ist der blockierende Raumeintritt (1291 ms erstes Bild);
der Renderpfad-Nachlauf F=1..F=29 traegt weitere 1818 ms ueber die ersten 29 Bilder.

### Zweiter Auftritt (warm)

Wird nach dem Fix aus demselben Lauf nachgezogen (Raum 10 erneut betreten, Cache warm).

## Fix

TBD

## Vorher/Nachher

TBD

## Nachrechnen

```
cd /opt/data/local/comi-hd-repo
# Raumeintritt und Bildzeiten
grep -nE "hdperf: raumeintritt|hdperf: bildzeit|FRAME-TIMING" reports/konform/issue14/baseline_room10.hd_state.log
# Erster kalter Renderpfad-Frame (F=1)
grep -E "^F=1 .*hdperf: lade (kostuem|objekt)" reports/konform/issue14/baseline_room10.hd_state.log
# Summe der kalten Renderpfad-Ladungen F=1..F=29
grep -E "hdperf: lade (kostuem|objekt)" reports/konform/issue14/baseline_room10.hd_state.log \
  | sed -E 's/^F=([0-9]+).*ms=([0-9]+).*call=([a-zA-Z-]+).*/\1 \2 \3/' \
  | awk '$1>=1 && $1<30 && $3!="prewarm-raum" {s+=$2;n++} END{printf "n=%d sum_ms=%d\n",n,s}'
```
