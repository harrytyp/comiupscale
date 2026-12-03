# Befund Issue #14 — Erster Asset-Auftritt ruckelt

Status: Baseline gemessen, Fix gebaut und A/B nachgemessen. Fix bleibt.

## Aufbau der Messung

- `HDAssetManager::loadBackground`: `hdperf: lade hintergrund room=… ms=… cache=kalt`.
- `HdObjectManager::loadObject` / `getObjectSurface`: `hdperf: lade objekt obj=… ms=… call=<Aufrufstelle> cache=kalt`.
- `HdCostumeManager::loadCostume`: `hdperf: lade kostuem akos=… frame=… ms=… call=<Aufrufstelle> cache=kalt`.
- Frame-Zeit: `hdperf: bildzeit … max … ms` und `FRAME-TIMING: avg=… max=…` (je 30 Runden).
- Raumeintritt: `hdperf: raumeintritt room=… bg=… davor=… vorladung=… rest=… erstes_bild=…`.
- `hdperf` geht ueber `hdPrintf` nach `hd_state.log` im Arbeitsverzeichnis; die uebrigen
  Engine-Ausgaben in die umgeleitete Logdatei.

## Baseline Raum 10 (Kanonen-Szene, Skelett-Boote)

Lauf: `HD_EXIT_AFTER=400`, `--boot-param=10`, keine Dumps.
Rohdaten: `reports/konform/issue14/baseline_room10.log` (stdout) und
`reports/konform/issue14/baseline_room10.hd_state.log` (`hd_state.log`).

### Raumeintritt (Frame 0)

```
F=0 hdperf: raumeintritt room=10 t0=1998 bg=92 ms davor=109 ms vorladung=708 ms rest=382 ms erstes_bild=1291 ms dekodes=13
F=0 PREWARM: room 10 — 0 objects, 71 costume frames cached
```

- Hintergrund Raum 10 kalt: `F=0 hdperf: lade hintergrund room=10 ms=92`.
- Objekt `inventory-bg-object` kalt im Renderpfad:
  `F=0 … obj=114 room=3 state=0 ms=136 … call=render-raumobj`.
- Vorladen beim Eintritt: 13 protokollierte Cels (162 ms) plus stiller 8-Bild-Vorlauf.

### Erster kalter Asset-Auftritt im Renderpfad

```
F=1 hdperf: lade kostuem akos=45 frame=5 ms=83 w=0 h=0 call=render cache=kalt
F=1 hdperf: lade kostuem akos=44 frame=16 ms=0 w=0 h=0 call=render cache=kalt
F=1 hdperf: lade kostuem akos=35 frame=4 ms=36 w=0 h=0 call=render cache=kalt
```

Kaltlast von Frame 1: **119 ms** (83 + 36 + 0). Die Animation laeuft danach weiter in
neue, nicht vorgeladene Cels (F=2..5 `akos=35 frame=3,2,1,0` je 36–37 ms; F=10..15
`akos=45 frame=15..20` je 73–123 ms).

Summe aller kalten Ladevorgaenge im Renderpfad F=1..F=29: **1818 ms in 59 Aufrufen**.

### Frame-Zeit: betroffener Frame gegen ruhige Frames

Die `bildzeit`/`FRAME-TIMING`-Zeilen fassen 30 Runden zusammen; der Maximalwert des ersten
Fensters ist der Eintritts-/Erstbild-Frame, die spaeteren Fenster sind steady state.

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
(325–428 ms).

## Fix

Richtung: **Vorladen beim Raumeintritt** (nicht Dekode aus dem Renderpfad herausziehen).

In `renderHDComposite` (Raum-Eintritts-Prewarm, `scummvm/fork/engines/scumm/gfx.cpp`) wurde
der Vorlauf je sichtbarer Figur von `maxCel+1 … maxCel+8` auf ein Fenster
`maxCel-8 … maxCel+48` erweitert. Der Satz laeuft ueber das bereits vorhandene,
mehrfaedige `HdCostumeManager::preloadCostumeRange`/`hdPreloadCels` (4 Threads) und ist
gedeckelt. Damit liegen die Cels der ersten Animationsrunde schon vor Frame 1 im Cache.

Fuer die A/B-Messung laesst `HD_PF_ROOM_WINDOW=0` den alten 8-Bild-Vorlauf wieder aktiv;
ohne die Variable gilt das neue Fenster (+48).

Begruendung aus der Baseline: Frame 1 dekodiert `akos=45 frame=5` (83 ms) und
`akos=35 frame=4` (36 ms) kalt. Beide liegen ausserhalb des alten 8-Bild-Fensters:
`akos=45` springt von Cel 6 auf 5 (rueckwaerts), `akos=35` von 5 auf 4 (rueckwaerts).

## Vorher/Nachher

A/B mit **derselben Binärdatei** direkt hintereinander (die Maschine war waehrend der
Messung durch andere Lanes stark belastet; deshalb der gleiche-Binary-A/B statt
Zeitvergleich mit dem alten Baseline-Lauf):

| Messgroesse | Vorher (`HD_PF_ROOM_WINDOW=0`) | Nachher (+48) |
|---|---:|---:|
| Kalte Renderlast Frame 1 | **142 ms** (102 + 40 + 0) | **0 ms** |
| Kalte Renderlast F=1..29 | **3244 ms / 64 Aufrufe** | **223 ms / 26 Aufrufe** |
| Kostuem-Dekodes seit Start (Ende) | **77** | **39** |
| bildzeit steady mean (F=60..390) | 423 ms | 403 ms |
| bildzeit steady max mean (F=60..390) | 746 ms | 736 ms |
| Eintritt `vorladung` | 882 ms | 3179 ms |
| Eintritt `erstes_bild` | 1575 ms | 4265 ms |
| PREWARM-Cels | 71 | 277 |

- Der betroffene Frame (F=1) verliert seine komplette kalte Dekodelast (142 → 0 ms).
- Die steady-state-Zeit wird nicht schlechter (im verrauschten A/B sogar leicht besser).
- **Preis:** der blockierende Raumeintritt wird laenger (708 ms Baseline-Vorlauf bzw.
  882 ms im A/B gegen 3179 ms mit +48). Das ist der bewusste Tausch: die Dekodezeit wandert
  vom ersten sichtbaren Frame in den ohnehin blockierenden Eintritt mit Sanduhr.
  Wer den Eintritt kuerzer will, kann `HD_PF_ROOM_WINDOW` kleiner setzen (dann bleiben
  spaetere Animationsbilder kalt); der Default ist bewusst auf die erste Runde ausgelegt.

### Zweiter Auftritt (warm)

Beide Laeufe zeigen denselben Effekt im selben Lauf: nach der ersten Runde ist der
Dekodezaehler eingefroren, waehrend die Treffer weiter steigen.

```
vorher: F=29 treffer=777  dekode=77   …   F=389 treffer=8818 dekode=77
nachher: F=29 treffer=773 dekode=39   …   F=389 treffer=8858 dekode=39
```

D.h. die 360 folgenden Bilder mit zusammen ~8000 Kostuem-Zugriffen kosten **0 Dekodes
(0 ms)**. Konkret: `akos=45 frame=5` ist im Vorher-Lauf bei F=1 mit 102 ms kalt geladen;
im Nachher-Lauf erzeugt derselbe Frame keine `lade`-Zeile mehr, weil ihn der Eintritts-
Prewarm bereits im Cache hat (warm, ~0 ms).

## Nachrechnen

```
cd /opt/data/local/comi-hd-repo

# Baseline: Raumeintritt und Bildzeiten
grep -nE "hdperf: raumeintritt|hdperf: bildzeit|FRAME-TIMING" \
  reports/konform/issue14/baseline_room10.hd_state.log

# Baseline: erster kalter Renderpfad-Frame (F=1)
grep -E "^F=1 .*hdperf: lade (kostuem|objekt)" \
  reports/konform/issue14/baseline_room10.hd_state.log

# Kalte Renderlast F=1..29 (Vorher/Nachher austauschen)
grep -E "hdperf: lade (kostuem|objekt)" \
  reports/konform/issue14/ab_vorher_room10.hd_state.log \
  | sed -E 's/^F=([0-9]+).*ms=([0-9]+).*call=([a-zA-Z-]+).*/\1 \2 \3/' \
  | awk '$1>=1 && $1<30 && $3!="prewarm-raum" {s+=$2;n++} END{printf "n=%d sum_ms=%d\n",n,s}'

# Steady-state-Mittel F=60..390 (Vorher/Nachher austauschen)
grep "hdperf: bildzeit" reports/konform/issue14/ab_vorher_room10.hd_state.log \
  | grep -vE "F=(30|390)" \
  | sed -E 's/.*bildzeit ([0-9]+) ms.*max ([0-9]+) ms.*/\1 \2/' \
  | awk '{s+=$1;m+=$2;n++} END{printf "avg_mean=%.0f max_mean=%.0f n=%d\n",s/n,m/n,n}'

# Warm-Nachweis
grep "kostuemzugriffe" reports/konform/issue14/ab_nachher_room10.hd_state.log | head -1
grep "kostuemzugriffe" reports/konform/issue14/ab_nachher_room10.hd_state.log | tail -1
```

Logdateien:

- `reports/konform/issue14/baseline_room10.log`, `baseline_room10.hd_state.log` — Baseline (alter Stand).
- `reports/konform/issue14/ab_vorher_room10.{log,hd_state.log}` — A/B vorher (`HD_PF_ROOM_WINDOW=0`).
- `reports/konform/issue14/ab_nachher_room10.{log,hd_state.log}` — A/B nachher (Default +48).
- `reports/konform/issue14/after_room10.{log,hd_state.log}` — erster Nachher-Lauf (Default +48).
- `reports/konform/issue14/hd_state_vorlauf_20261203.log` — vorgefundener Zustand vor der Messung.
