# Befund E6: Der Zeichenweg liest seine Schalter einmal

Branch `e6-flaglesen` von `origin/main` (`63bb454e`), Commit `c1d34c5c`.
Kein Push, kein Merge, keine Issue-Kommentare.

## Umbau

Die 19 Aufrufe auf 17 Zeilen im Akteurspfad von `renderHDComposite`
(alte Zeilen 4446, 4562, 4578, 4596, 4612, 4635, 4638, 4639, 4640, 4644,
4647, 4648, 4655, 4935, 4995, 5058, 5105; `HD_SPY` dreimal, `HD_SPAN_MARGIN`
und `HD_CLIP8_TOL` je zweimal) lesen jetzt nur noch Felder von
`actorFlags`. Gefuellt wird die Struktur genau einmal, beim ersten Aufruf
von `renderHDComposite`: `gfx.cpp:2084-2113` (Struct `HdActorFlags` ab
2084, `static const HdActorFlags actorFlags` ab 2090, Fuellstelle als
Lambda am Funktionskopf). Die beiden lokalen Lesarten `flag()` / `zahl()`
(`gfx.cpp:2091` bzw. 2092-2095) rufen `getenv(name)` mit dem Namen als
Variable; je Name genau ein Aufruf zur Laufzeit (15 Namen), die beiden
`atoi`-Werte behalten die Vorgabe 1, `ringAn` ist wie bisher
`HD_NO_RING == nullptr`. Kein Name neu, keiner entfernt, keine Vorgabe
geaendert.

Zaehlung im Quelltext:

- `grep -o 'getenv("[^"]*")' scummvm/fork/engines/scumm/gfx.cpp | wc -l`:
  **121 -> 102** (Ziel hoechstens 104 erreicht; die Fuellstelle nutzt
  `getenv(name)` statt Wortlaut-Namen, daher fallen alle 19 weg).
- `git grep -c 'getenv' scummvm/fork/engines/scumm/gfx.cpp`:
  **113 -> 98** (= -17 entfernte Zeilen +2 Zeilen der beiden Lesarten;
  sonst in der Datei unveraendert).

## Messung (GETENV_CALLS)

Zaehler `tools/getenv_count.c` (Build:
`gcc -shared -fPIC -o /tmp/getenv_count.so tools/getenv_count.c -ldl`),
per `LD_PRELOAD` vor den Lane-Build
(`scummvm/fork/build-x11/scummvm` von `origin/main`, nach dem Umbau neu
gebaut). Testprogramm mit 1000 Aufrufen meldete exakt 1000. Der Zaehler
hat neben dem Destructor einen SIGTERM-Zweig, weil der Aufnahmelauf mit
TERM endet und ein Destructor dann nicht laeuft.

Laufspiegel von `autopilot/sicht.sh` (die Lane enthaelt kein
`autopilot/`; das Original hartverdrahtet `REPO=/opt/data/local/comi-hd-repo`):
gleiche Umgebung (`HD_DUMP_SEQ=1`, `HD_DUMP_AT=<20|40>`, `HD_CAPTURE_ROOM=85`,
`--boot-param=85`), zusaetzlich `HD_FIXED_DELTA=50`, Abbruch nach 33
HD-Frames, Raum 85, gleiche Befehlsfolge (keine Eingabe).

| Lauf | 20 s (DUMP_AT) | 40 s (DUMP_AT) |
|---|---|---|
| vorher (`e6-vorher` / `e6-vorher40`) | GETENV_CALLS=82673 | GETENV_CALLS=82963 |
| nachher (`e6-nachher` / `e6-nachher40`) | GETENV_CALLS=75979 | GETENV_CALLS=75472 |

Das Erfolgskriterium "hoechstens 80, zweimal gleich" ist **nicht**
erreicht: die Zahl sinkt um rund 6.700 (20-s-Paar: 82673 -> 75979;
die Framezahl schwankt laufeweise um wenige hundert), bleibt aber in der
Groessenordnung 75.000. Gemaess Auftrag ist das der Befund-Fall: die
restlichen Aufrufe sitzen in Pfaden, die dieser Auftrag nicht kennt.
Eine Histogramm-Variante des Zaehlers (nur lokal, nicht committet) ergab
fuer den Nachher-Build in 20 s (Gesamt 75541) die heissesten Namen:

| Name | Aufrufe | Fundstellen (heisseste zuerst) |
|---|---|---|
| `HD_TRACE_INVOPEN` | 42997 | `script.cpp:577` (`executeOpcode`, je Opcode), `script_v8.cpp:274,318`, `script_v6.cpp:1079` |
| `HD_TRACE_ACTORS` | 16161 | `gfx.cpp:2047` (`hdTraceActorWindow`, je Akteur aus dem Zeichenweg), `gfx.cpp:2129` (je Frame), `actor.cpp:51,191,3740` |
| `HD_SPY` | 8234 | `actor.cpp:2573` (je `drawActorCostume`), `gfx.cpp:2708,4170,4372`, `object.cpp:691,704`, `hd_object_manager.cpp:257,353` (`gfx.cpp:2826` ist schon `static`, einmal) |
| `HD_TRACE_MISSING` | 1665 | `gfx.cpp:2640,2688,2727` |
| `HD_TRACE_DRAW` | 881 | `gfx.cpp:3302,3345,3357,3414,3731,3753,4016,4218,4398`, `object.cpp:754,1893`, `verbs.cpp:1086,1290` |
| `HD_NO_ACTORS` | 391 | `actor.cpp:2570` (je `drawActorCostume`) |
| `HD_LEGACY_CAMX` | 294 | `gfx.cpp:1873` |
| `HD_TRACE_INVBOARD` | 293 | `gfx.cpp:2268,3553,3942,4080,5249` |
| `HD_EBENEN_FIX` | 98 | davon 1 aus der neuen Struktur; Rest `gfx.cpp:587` (je Frame, andere Funktion) |
| je-Frame-Rest (97-98 je Name, z. B. `HD_FIXED_DELTA` aus `scumm.cpp:3230`) | - | u. a. `gfx.cpp:2114` (`HD_STATE_LOG_OFF`, war 2079) |

(Zeilennummern in `gfx.cpp` nach dem Umbau, also ab +35 gegenueber
`origin/main`; andere Dateien unveraendert.) Kein zweiter Umbau in
diesem Lauf, wie im Auftrag vorgesehen.

## Bild (md5-Gegenprobe)

Gleiche Befehlsfolge, `HD_FIXED_DELTA=50`: je 33 `h*.ppm`-Dumps in
`reports/sicht/e6-vorher/seq` und `reports/sicht/e6-nachher/seq`
(uncommittete Messartefakte der Lane). Gemeinsame Frames: 33
(`h00000` bis `h00032`), Abweichungen: **0**. Die Liste ist vorher =
nachher:

```
d67beb840ef8d11f2053bf7bb931cb65  h00000.ppm
7a066b84a67fa647dc288ae5a8a17fca  h00001.ppm
945c0cef9f548322cfb943f31fc852ac  h00002.ppm
c3368462a73197a9d50f571ee18d8fd0  h00003.ppm
71906f9f025a5de355067f0d74fa0369  h00004.ppm
eb483e3f4b88c8ab75377040249811dc  h00005.ppm
ac89d3aa20b61445c473ea65616d95ae  h00006.ppm
d87dde525a121f14096ac474d600e06b  h00007.ppm
d57f8dc7d03d25ac7c2bb342ea298731  h00008.ppm
854e92170cf752d49c3c881c13d91d99  h00009.ppm
ef76a63fa10687ad35e8a5e6ac55ff99  h00010.ppm
f36f1f84a2d6f5a24b9a52e6aaeb8f7c  h00011.ppm
f8f7451dfce24084c13a600a64e2f47e  h00012.ppm
4585aabd18060721a97473282029830c  h00013.ppm
cbf491c097a69156e86a91a4635e2c1b  h00014.ppm
cc4fcabee1f80dde4c5c627165b04a65  h00015.ppm
3b16506f807a114e37e4a9a28aab862a  h00016.ppm
b6e99be29e1cb5b25a583b11033bd866  h00017.ppm
a5dfea04c0112dd413479452fd3ac02d  h00018.ppm
38e3decfb31199df6d58f54e9e24c961  h00019.ppm
c4ae97515fef7858bddd13fd8f269940  h00020.ppm
790c748b9e1ca6d85a5e47a59fd615f2  h00021.ppm
625528a73c858461c1b983507ebc693a  h00022.ppm
5fc174928a942a5605b6d0ffbc7b0d35  h00023.ppm
f6181a62ad0f3e00e29706d2c9b8e58f  h00024.ppm
2597da0128b33347d8980543f2e417ee  h00025.ppm
3c4dc3ebdfe948010a57858be671cf8e  h00026.ppm
371a87213404fac1b4a76f5a2f138ece  h00027.ppm
a36ccf7ad3e329440aac161baa5be3ed  h00028.ppm
4ac7fc85ae316790d0a44a91ebecc7ec  h00029.ppm
76b2936471b8a54e86774bc306f65769  h00030.ppm
99f07574357fce57cdaf969dc11a8f51  h00031.ppm
725b63cb4ab3ee16582cd42ddd4e2339  h00032.ppm
```

## Regress

`harness/regress.py` Exit 0 ("Faelle: 33 Baseline, 36 jetzt, 3 neu
(65, 66, 67), keine Regression"). Hinweis zum Aufruf: Baseline und
Skript liegen im Haupt-Repo `/opt/data/projects/comi-hd`, `reports/sicht`
und `venv` im lokalen Repo `/opt/data/local/comi-hd-repo`; gelaufen
wurde daher mit dem venv-Python des lokalen Repos, Arbeitsverzeichnis
lokales Repo, Skript- und Baseline-Pfad aus dem Haupt-Repo (in
`/opt/data/projects/comi-hd` existiert kein `reports/sicht`).

## Offene Punkte

- Das <=80-Ziel bleibt offen; die heissen Restpfade oben (vor allem
  `script.cpp:577` je Opcode) gehoeren einem Folgeauftrag.
- Fremde Lane-Aenderungen (`reports/konform/issue56/run_56_measure.sh`,
  `reports/konform/issue65b/scummvm_issue65.ini`, `_measure_archive/`)
  wurden nicht angefasst und nicht committet. Die Messdumps unter
  `reports/sicht/e6-*/` bleiben uncommittete Lane-Artefakte.
