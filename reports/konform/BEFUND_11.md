# Befund #11 – `renderHDComposite()`: Stand der sieben Posten und Messung der zwei Kandidaten

Basis: `main` e55d491b, Lane-Branch `fix/lane-a11`.
Messraum: 44, `HD_EXIT_AFTER=400`, keine Dumps, Display `:97`.

**Ergebnis vorweg:** Kein Quelltext wurde geaendert. Die beiden noch offenen
Kandidaten #4 und #6 wurden mit der vorgeschriebenen Messung geprueft; #4 kann
hoechstens 0,65 ms der 1-ms-Uebergabe sparen (unter der Lauf-zu-Lauf-Streuung),
#6 wird im Messraum ueberhaupt nicht ausgeloest. Damit gibt es fuer keinen der
beiden Punkte eine messbare Verbesserung, die die Regel "nur behalten, wenn die
Zielzahl messbar besser ist" erfuellt. Der Baum enthaelt deshalb nur diesen
Befund und die Rohlogs.

## 1. Pruefung: Welche der sieben Posten sind in e55d491b noch offen?

| # | Stand im Code | Beleg |
|---|---|---|
| 1 | **umgesetzt** – Schritt 2 laeuft ueber die 8-Bit-Ebene (`visX` Spalten), nicht mehr ueber alle HD-Pixel; jeder 8-Bit-Pixel wird auf sein HD-Rechteck erweitert. | `gfx.cpp:2294-2300` (Kommentar "Step 2 (optimized)"), Schleife `gfx.cpp:2334` (`sx < visX`). |
| 2 | **umgesetzt** – Sichtbarkeitsprobe der Objekte tastet nur jedes 4. Pixel je Achse ab. | `gfx.cpp:3002-3005` (`Sparse sampling: stride=4`, `pxStep = 4`). |
| 3 | **umgesetzt** – Alpha-Maske ist ein persistenter Puffer (`_hdAlphaMask`), kein `calloc/free` je Bild. Es bleibt nur ein `memset` ueber die Maskengroesse (2 MiB). | `gfx.cpp:2554-2577`, `scumm.h:692-693`. |
| 4 | **offen** – Schritt 3 laedt weiterhin das ganze Composite per `copyRectToScreen` in den Systempuffer. | `gfx.cpp:4741-4752`. |
| 5 | **umgesetzt** – beide Logpfade benutzen einen persistenten `FILE*` statt `fopen/fwrite/fclose` je Bild. Das `fflush` je Bild bleibt, ist bei ~106 KiB Log auf 400 Bilder aber kein Posten. | FRAMESTATE `gfx.cpp:1790-1801`; Debug-Log `gfx.cpp:5100-5114`, `scumm.h:691`. |
| 6 | **im Code offen** – `pruneCache()` verwirft Eintraege einzeln und sucht fuer jeden das aelteste; im laufenden Spiel wird die Eviction-Schleife bei 1,5 GiB Budget aber nicht betreten (siehe Abschnitt 3). | `hd_object_manager.cpp:544-565`; Budget `hd_object_manager.h:121-124`. |
| 7 | **Gate im Quelltext vorhanden, in diesem Build aber nicht wirksam** – der Block steht unter `#ifndef NDEBUG`; `build-x11` definiert kein `NDEBUG` (`config.mk` ohne `-DNDEBUG`), und `strings build-x11/scummvm` findet `VERIFY obj=`. In Raum 44 wird der Block nicht erreicht (0 `VERIFY`-Zeilen im Log), weil dort kein Raumobjekt durch diesen Pfad gezeichnet wird. | `gfx.cpp:3325-3368`; Buildpruefung: `strings scummvm \| grep -c "VERIFY obj="` = 1. |

Damit sind #1, #2, #3 und #5 wirklich umgesetzt. #4 ist offen. #6 ist im Code
offen, greift bei diesem Budget aber nicht. #7 ist nicht so geschlossen, wie
die Notiz behauptet: das Compile-Zeit-Gate ist da, der Messbuild definiert
`NDEBUG` aber nicht. Das ist ausserhalb der Kandidaten #4/#6 und wird hier nur
festgehalten; in Raum 44 selbst ist es nicht messbar, weil der Block dort nicht
laeuft.

## 2. Baseline Raum 44, 400 Bilder, ohne Dumps

Zwei unabhaengige Laeufe mit identischem Befehl. Beide erreichen 400 Bilder
(`grep -c CURSORBLIT` = 400). Auswertung der 13 `FRAME-TIMING`- bzw.
`hdperf`-Meldungen (F=30 bis F=390), letzter Batch ist F=390.

| Groesse (30-Bilder-Batches) | Lauf 1 | Lauf 2 |
|---|---:|---:|
| Bildzeit `FRAME-TIMING avg`, Mittel / Median | 91,8 / 87 ms | 92,8 / 88 ms |
| Bildzeit, nur steady state F>=60, Mittel / Median | 87,25 / 87 ms | 87,75 / 88 ms |
| Bildzeit, groesster Batch-Mittelwert | 146 ms (F=30, Einschwingen) | 153 ms (F=30, Einschwingen) |
| Komposition gesamt, Mittel / Median | 92,0 / 87 ms | 92,9 / 88 ms |
| Hintergrund (Schritt 1), Mittel | 2,08 ms | 2,08 ms |
| Vordergrund (Schritt 2), Mittel | 2,08 ms | 2,15 ms |
| Objekte+Kostueme+Schrift, Mittel / Median | 82,7 / 78 ms | 83,5 / 79 ms |
| **Uebergabe an die Grafik (Schritt 3), Mittel** | **1,00 ms** | **1,00 ms** |
| Uebergabe, groesster Einzel-Maximalwert | 3 ms | 5 ms |

Die Streuung der Bildzeit zwischen zwei identischen Laeufen betraegt im
steady state bis zu 1 ms je 30-Bilder-Mittelwert. Der zu optimierende Posten
#4 liegt mit 1 ms bereits auf der Aufloesungsgrenze von `getMillis()`.

## 3. Kandidat #4 – Dirty-Rects fuer den Composite-Upload

**Code:** `gfx.cpp:4741-4752` kopiert `copyW x copyH` des RGBA-Composites in
einem Stueck in den Systempuffer. Bei 2560x1920 sind das
`2560*1920*4 = 19.660.800` Byte = **18,75 MiB** (nicht 8 MB wie im Issue-Text
angenommen).

**Messung des moeglichen Gewinns:** Der Upload kostet im gesamten Lauf
1,00 ms im Mittel. Um die Obergrenze eines Dirty-Rect-Uploads zu bestimmen,
wurde in einem separaten 65-Bilder-Lauf die tatsaechliche 8-Bit-Schmutzflaeche
aus `_hdDirtyTop/_hdDirtyBot` protokolliert (`HD_FG_DIRTY=1`, nur zur
Protokollierung):

```
F=30 hdDirty: streifen=81 belegt=55 flaeche=108952 von 307200
F=60 hdDirty: streifen=81 belegt=55 flaeche=108952 von 307200
```

Das sind `108952 / 307200 = 35,47 %` der 8-Bit-Flaeche. Selbst wenn ein
Dirty-Rect-Upload exakt nur diese Flaeche uebertruege und sonst nichts kostet,
waere die Ersparnis hoechstens `(1 - 0,3547) * 1 ms = 0,645 ms`. Das liegt
unter der oben gemessenen Lauf-zu-Lauf-Streuung (bis 1 ms) und weit unter den
78 ms, die Schritt 2.5/2.6 kostet. Ein Schattenpuffer plus Zeilenvergleich
oder eine Dirty-Verfolgung im Compositor wuerde zusaetzlich Speicher lesen und
die Ersparnis wieder aufbrauchen.

**Entscheidung:** #4 wird nicht geaendert. Die Zielzahl ist mit 1 ms nicht
messbar besser zu bekommen, ohne die Bildzeit durch die Verfolgung wieder zu
verschlechtern. Eine Aenderung waere eine ungemessene Aenderung und damit
laut Auftrag unzulaessig.

## 4. Kandidat #6 – `pruneCache()` in einem Durchlauf / LRU-Container

**Code:** `hd_object_manager.cpp:544-565`. Solange die Gesamtgroesse das
Budget uebersteigt, wird in jedem Durchgang die Summe neu berechnet und das
aelteste Element gesucht; das ist der O(k*n)-Teil. Bei 1,5 GiB Budget
(`hd_object_manager.h:121-124`) wird die Schleife nur betreten, wenn der Cache
das Budget uebersteigt.

**Messung im selben Baseline-Lauf:**

- Objekt-Cache: genau 7 kalte Ladevorgaenge, alle in F=0. Zusammen
  `320x224 + 128x128 + 128x160 + 320x224 + 2560x1888 + 320x160 + 320x160`
  Pixel = **19,52 MiB** = **1,30 %** des 1,5-GiB-Budgets. Von F=1 bis F=399
  gibt es keinen weiteren kalten Objektladevorgang.
- Kostuem-Cache: 4 Dekodes im gesamten Lauf; die bereits vorhandene
  Instrumentierung meldet `prune=0.0 ms` je Cel. Auch hier wird die
  Eviction-Schleife nie betreten.

Die O(k*n)-Schleife laeuft in Raum 44 also **null Mal**. Unter dem Budget ist
`pruneCache()` nur ein einzelner O(n)-Durchlauf ueber wenige Eintraege je
Cache-Einfuegung, nicht pro Bild. Eine Ein-Durchlauf- oder LRU-Umschreibung
wuerde das Verhalten nicht aendern und in dieser Messung exakt dieselbe
Bildzeit liefern. Um sie messbar zu machen, muesste man das Budget kuenstlich
verkleinern; das waere kein realer Raumzustand und damit keine belastbare
Vorher/Nachher-Messung.

**Entscheidung:** #6 wird nicht geaendert. Der Posten ist bei diesem Budget
nicht ausloesbar; eine Aenderung waere nicht messbar besser und wird daher
zurueckgenommen bzw. gar nicht erst in den Baum gelegt.

## 5. Bildgleichheit

Da kein Quelltext geaendert wurde, ist die Ausgabe konstruktionsbedingt
identisch. Zur Kontrolle wurden zwei unabhaengige Laeufe desselben Binaries
mit `HD_DUMP_STEPS=1 HD_DUMP_FULL=1 HD_DUMP_AT=0` gefahren und die vier
Composite-Stufen verglichen. Alle vier SHA-256 sind gleich, `cmp` liefert
Exit 0:

| Stufe | SHA-256 (Lauf A = Lauf B) | `cmp` |
|---|---|---|
| 1_hintergrund | `f38c682d32500763086a5518bf843ba4ce7ac8343445b1de8cb6d2903a8c8851` | 0 |
| 2_vordergrund | `62afbbf11ab9a8964d22f2358cb560ec55a4abbb27024ca01d746dd32da8ef4a` | 0 |
| 3_objekte | `62afbbf11ab9a8964d22f2358cb560ec55a4abbb27024ca01d746dd32da8ef4a` | 0 |
| 4_kostueme | `60370bcd9f820909a5def3cfeaeba36c627716f25827b4802aefbfe6ceb886ed` | 0 |

Die vollstaendigen Zeilen stehen in `issue11/bildgleichheit_hashes.txt`.
Die PPM-Dumps liegen unter `issue11/dump_a/` und `issue11/dump_b/`; sie werden
wegen ihrer Groesse (je ~14 MiB x 4) nicht eingecheckt.

## 6. Rohdaten und Nachrechnen

Rohdaten in `reports/konform/issue11/`:

- `baseline_room44.hd_state.log`, `baseline_room44.stdout.log`
- `baseline2_room44.hd_state.log`, `baseline2_room44.stdout.log`
- `dirtyprobe_room44.hd_state.log`, `dirtyprobe_room44.stdout.log`
- `dump_a/`, `dump_b/`, `dump_a.stdout.log`, `dump_b.stdout.log`
- `bildgleichheit_hashes.txt`

Baseline-Befehl (Raum 44, 400 Bilder, keine Dumps):

```
FIFO=/opt/data/tmp/jev_cmd_lane-a11.fifo
rm -f $FIFO && mkfifo $FIFO
cd /opt/data/local/comi-hd-repo/run
DISPLAY=:97 JEV_CMD_FIFO=$FIFO HD_CAPTURE_ROOM=44 HD_EXIT_AFTER=400 \
  /opt/data/local/comi-hd-repo/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=44 comi
```

Dump-/Bildgleichheitsbefehl (zwei Laeufe, Dateien dazwischen archivieren):

```
FIFO=/opt/data/tmp/jev_cmd_lane-a11.fifo
cd /opt/data/local/comi-hd-repo/run
DISPLAY=:97 JEV_CMD_FIFO=$FIFO HD_CAPTURE_ROOM=44 \
  HD_DUMP_STEPS=1 HD_DUMP_FULL=1 HD_DUMP_AT=0 HD_EXIT_AFTER=10 \
  /opt/data/local/comi-hd-repo/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=44 comi
```

Auswertung (Bildzeit und Upload):

```
cd /opt/data/local/comi-hd-repo/reports/konform/issue11
python3 - <<'PY'
import re, statistics
for name in ["baseline_room44.hd_state.log", "baseline2_room44.hd_state.log"]:
    frame, up, upmax = [], [], []
    for l in open(name, errors="ignore"):
        m = re.search(r"FRAME-TIMING: avg=(\d+)ms max=(\d+)ms", l)
        if m: frame.append(int(m.group(1)))
        m = re.search(r"uebergabe an die grafik (\d+) ms im Schnitt, max (\d+) ms", l)
        if m: up.append(int(m.group(1))); upmax.append(int(m.group(2)))
    print(name, "frame mean/median", round(sum(frame)/len(frame),2), statistics.median(frame),
          "| upload mean/median", round(sum(up)/len(up),2), statistics.median(up),
          "| upload max", max(upmax))
PY
```

## 7. Empfehlung

- #4 nicht anfassen: 1 ms Upload, maximal 0,65 ms Einsparung, unter der
  Messstreuung; die eigentliche Bildzeit steckt in Schritt 2.6 (Kostueme).
- #6 nicht anfassen: bei 1,5 GiB Budget im Spiel nicht ausloesbar.
- #7 getrennt pruefen: das `#ifndef NDEBUG`-Gate ist in diesem Build wirkungslos
  (kein `NDEBUG`), der Block laeuft in Raeumen mit gezeichneten Raumobjekten
  mit. In Raum 44 wird er nicht erreicht, daher hier nicht gemessen.

## 8. Gegenprobe des Orchestrators auf frisch gebautem e55d491b

Die Messungen oben liefen mit dem Binary, das um 15:27 gebaut wurde, also aus
dem Stand vor dem Merge von #13 (`5e13970c`). Der Branch-Stand war schon
`e55d491b`, das Binary aber nicht. Nachtrag: `flock build.lock make -j1` im
Build-Verzeichnis von Lane A nach dem Merge liefert `RC=0`, Binary-Zeitstempel
16:05, danach ein Lauf Raum 44 mit 400 Bildern ohne Dumps (`RC=0`,
400 `CURSORBLIT`, 13 `FRAME-TIMING`-Meldungen).

| Groesse, 30-Bilder-Batches | Abschnitt 2 (Binary 15:27) | Gegenprobe (Binary 16:05, e55d491b) |
|---|---:|---:|
| Bildzeit, Mittel / Median | 91,77 / 87 ms | 88,69 / 85 ms |
| Bildzeit steady state F>=60, Mittel | 87,25 ms | 84,75 ms |
| Schritt 1 Hintergrund, Mittel | 2,08 ms | 2,08 ms |
| Schritt 2 Vordergrund, Mittel | 2,08 ms | 2,00 ms |
| Objekte+Kostueme+Schrift, Mittel | 82,69 ms | 79,85 ms |
| Uebergabe an die Grafik (Schritt 3), Mittel | 1,00 ms | 1,00 ms |
| step2.6 Kostueme, Mittel | nicht getrennt | 75,00 ms |
| FPS im letzten Batch (F=390) | nicht notiert | 12,0 (83 ms) |

Die drei tragenden Aussagen bleiben damit auf dem gemergten Stand gueltig:
Schritt 3 kostet 1 ms, also hoechstens 0,65 ms Einsparung fuer #4; Schritt 1
kostet 2 ms, nicht die 800 ms aus dem alten Issue-Text; die Bildzeit haengt an
Schritt 2.6 (Kostueme, 75 ms von 85 ms). Die Abweichung nach unten ist
Messtreuung plus der #13-Zeilenvergleich.
