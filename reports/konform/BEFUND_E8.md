# Befund E8: Die heissen getenv-Leser aus dem Zeichen- und Opcode-Pfad einmal lesen

Branch `e8-getenvpfade` von `origin/main` (`ba8cce68`), Lane `/opt/data/worktrees/comi-b`.
Kein Push, kein Merge, keine Issue-Kommentare. Vorarbeit fuer E9 (keine Score-Zahl bewegt sich).

## Umbau

Im Muster von E6 (`HdActorFlags` in `renderHDComposite`) bzw. als `static const bool`
einmal gefuellt, danach nur das Feld/die Variable benutzt. Kein Name neu, keine Vorgabe
geaendert, kein neuer Schalter. Zeilennummern nach dem Umbau:

- `HD_TRACE_INVOPEN` (je Opcode): `script.cpp:577` in `executeOpcode`, ferner die
  Schwestern `script_v8.cpp:274` (`readVar`) und `script_v8.cpp:319` (`writeVar`) sowie
  `script_v6.cpp:1079` (`o6_startScript`). Je Stelle ein `static const bool hdTraceInvOpen`.
  Die Trace-Zeile selbst (`INVOPEN OP ...`, `script.cpp:578-580`) ist unveraendert.
- `HD_TRACE_ACTORS`: Feld `traceActors` in `HdActorFlags` (`gfx.cpp`, Fuellung bei den
  E6-Feldern), benutzt fuer die Frame-Pruefung in `gfx.cpp:2133`. Zusaetzlich je ein
  `static const bool` in den beiden `hdTraceActorWindow` (`gfx.cpp:2048`,
  `actor.cpp:51`; Fenster `14..40` und `95..359` unveraendert) sowie in
  `Actor::initActor` (`actor.cpp:192`) und `Actor::setActorCostume` (`actor.cpp:3744`).
- `HD_SPY`: Feld `actorFlags.spy` (E6) jetzt auch fuer `gfx.cpp:2712,4174,4376` und
  fuer die schon statische Pixel-Stelle `gfx.cpp:2830` benutzt; je ein
  `static const bool hdSpy` in `Actor::drawActorCostume` (`actor.cpp:2573`,
  das `fopen(hd_spy.log)` je Aufruf im Block darunter ist unveraendert),
  `ScummEngine::drawObject` (`object.cpp:673`, zwei Stellen) und
  `HdObjectManager::loadObject` (`hd_object_manager.cpp:249`, zwei Stellen).
- `HD_NO_ACTORS`: `static const bool hdNoActors` in `drawActorCostume` (`actor.cpp:2572`).
- Rest in derselben Mechanik: `HD_TRACE_MISSING` als Feld `traceMissing` in
  `HdActorFlags` (Fuellung per `getenv("HD_TRACE_MISSING")`, benutzt
  `gfx.cpp:2644,2692,2731`); `HD_TRACE_DRAW` ueber das vorhandene Feld
  `actorFlags.traceDraw` an den neun Stellen in `renderHDComposite`
  (`gfx.cpp:3306,3349,3361,3418,3735,3757,4020,4222,4402`) sowie je ein
  `static const bool hdTraceDraw` in `object.cpp:674,1868` und `verbs.cpp:1076,1290`;
  `HD_LEGACY_CAMX` als `static const bool hdLegacyCamx` in `hdWindowLeft`
  (`gfx.cpp:1873`).

Zaehlung im Quelltext:

- `gfx.cpp`: `grep -o 'getenv("[^"]*")' | wc -l` **102 -> 86**,
  `grep -c 'getenv('` **95 -> 80**.
- Namensmenge: `git grep -h -o 'getenv("HD_[A-Z0-9_]*")' -- '*.cpp' | sort -u` ist
  vorher = nachher (je 95 Namen, `diff` leer). Im Diff stehen 36 entfernte Zeilen mit
  `getenv("HD_...")` und 19 hinzugekommene: 18 davon sind die Einmal-Fuellungen oben
  fuer bestehende Namen, die 19. ist die veraenderte Zeile mit dem unveraenderten
  `getenv("HD_TRACE_LIMBS")` (`gfx.cpp:4222`, kurzgeschlossen hinter `traceDraw`).
  Kein neuer Name, keine geaenderte Vorgabe (`!= nullptr` ueberall wie bisher bei
  blossen Flag-Abfragen).

## Messung (GETENV_CALLS)

Zaehler `tools/getenv_count.c`
(`gcc -shared -fPIC -o /tmp/getenv_count.so tools/getenv_count.c -ldl`), per
`LD_PRELOAD` vor den Lane-Build (`scummvm/fork/build-x11/scummvm`, gebaut mit
`make -C scummvm/fork/build-x11 -j4`; ein `reports/r48/README.txt` existiert in Lane,
lokalem Repo und Hauptprojekt nicht, gebaut wurde daher im vorhanden konfigurierten
Build-Verzeichnis). Laufspiegel von `autopilot/sicht.sh` (Lane enthaelt kein
`autopilot/`; Original aus `/opt/data/projects/comi-hd` hartverdrahtet
`REPO=/opt/data/local/comi-hd-repo`): gleiche Umgebung (`HD_DUMP_SEQ=1`,
`HD_DUMP_AT=<20|40>`, `HD_CAPTURE_ROOM=85`, `--boot-param=85`), zusaetzlich
`HD_FIXED_DELTA=50`, Raum 85, keine Eingabe, Abbruch nach >=33 HD-Frames
(Abfrage alle 0,5 s + 1 s wie in `sicht.sh`, dadurch 36-37 `h*.ppm` je Lauf erzeugt;
verglichen werden die gemeinsamen Frames `h00000` bis `h00032`).

| Lauf | 20 s (DUMP_AT) | 40 s (DUMP_AT) |
|---|---|---|
| vorher (`e8-vorher20` / `e8-vorher40`) | GETENV_CALLS=82902 | GETENV_CALLS=82642 |
| nachher (`e8-nachher20` / `e8-nachher40`) | GETENV_CALLS=5422 | GETENV_CALLS=5421 |

Erwartung **nachher in beiden Laeufen `<= 20000` erreicht** (heute 75979 bzw. 75472
in E6; Rueckgang um rund 93,5 Prozent). Die Vorher-Werte liegen ueber den E6-Werten,
weil dieser Lauf je 36-37 statt 33 Frames bis zum Abbruch zaehlt; vorher/nachher
innerhalb E8 nutzen denselben Messweg und dieselbe Framezahl-Groessenordnung
(vorher 37/36, nachher 36/36 Frames).

## Bild (md5-Gegenprobe, Pflicht)

Gemeinsame Frames `h00000` bis `h00032`: vorher (20 s und 40 s) = nachher (20 s und
40 s), Abweichungen **0**. Die Liste ist (vorher = nachher) in allen vier Laeufen identisch:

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

Die Dumps liegen unter `reports/sicht/e8-*/seq` (uncommittete Messartefakte der Lane).

## Trace-Ausgabe

Unveraendert im Diff: das `fopen("/opt/data/projects/comi-hd/work/dumps/hd_spy.log","a")`
je `drawActorCostume` (`actor.cpp:2575`-Block) und die `INVOPEN OP`-Zeile
(`script.cpp:578-580`) sind geblieben, gecacht ist nur das `getenv`. Stichprobe mit
`HD_SPY=1 HD_TRACE_INVOPEN=1` (12 s, Raum 85, sonst wie Messlauf): `hd_spy.log`
waechst um 233 `AKOS nr=... frame=... x=... y=...`-Zeilen, und die Debug-Spur
enthaelt `INVOPEN OP`-Zeilen mit vollem Format, z. B.
`F=0 INVOPEN OP slot=6 off=8 op=01 o6_pushWord room=0 frame=0`.

## Score

`python3 /opt/data/scripts/score_projects.py` danach, woertlich:

```
COMI: 26 offene Issues, 982 HD-Objekte, 790 fehlende State-Dateien
```

Unveraendert wie erwartet (26 / 982 / 790); dieser Lauf ist Vorarbeit und bewegt
keine der drei Zahlen.

## Offene Punkte

- Restliche ~5.400 `getenv`-Aufrufe je Lauf sind der kalte Rest (u. a. je Frame
  und je Script-Start; `script.cpp:51` in `runScript` wurde bewusst gelassen).
  Das Ziel `<= 20000` ist erreicht, ein Histogramm des Restes wurde in diesem
  Lauf nicht erhoben.
- Fremd-dirty in der Lane (`reports/konform/issue56/run_56_measure.sh`,
  `reports/konform/issue65b/scummvm_issue65.ini` sowie die vielen uncommitteten
  `reports/`-Artefakte) wurden nicht angefasst und nicht committet. Die Messdumps
  unter `reports/sicht/e8-*/` bleiben uncommittete Lane-Artefakte.
- Naechster Lauf bleibt E9 (Sichtpaar ohne HD-Pack in Raum 25, dann #27/#46 entscheiden).
