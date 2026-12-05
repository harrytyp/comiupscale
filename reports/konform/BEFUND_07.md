# BEFUND 07 – VERIFY-Block hinter Env-Gate: Zaehlung 0 vs. >0, Frame-Timing unveraendert

**Ergebnis:** Der debug-only VERIFY-Block in `gfx.cpp` laeuft jetzt nur noch mit
`HD_VERIFY_OBJECTS=1`. Ohne Env entstehen **0** `VERIFY obj=`-Zeilen, mit Env
**800**. Die Frame-Timing-Zeile ist in beiden Laeufen im Rauschen gleich
(avg-Mittel 59,15 ms vs. 59,23 ms; FPS-Mittel 17,27 vs. 17,25). Das Gate bringt in
diesem Raum also **keine messbare Frame-Verbesserung**; es ist trotzdem default
aus, weil die Kosten pro gezeichnetem Objekt linear mit der Objektzahl skalieren
und nur der Mess-/Debugfall sie zahlen soll.

## 1. Aenderung

`scummvm/fork/engines/scumm/gfx.cpp:3370` (`#ifndef NDEBUG`): Der bisher immer
aktive Block steht nun hinter

```cpp
static int hdVerifyObjects = -1;
if (hdVerifyObjects < 0) {
    const char *v = getenv("HD_VERIFY_OBJECTS");
    hdVerifyObjects = (v && *v) ? atoi(v) : 0;
}
if (hdVerifyObjects) {
    ...
}
```

once-read, `atoi`, 0/1. Nur die Einrueckung des Blocks wurde korrigiert, die Logik
ist unveraendert (drei Checks SIZE / IS_HD / POSITION, gleiche Ausgabe).
Hintergrund: `scummvm/fork/build-x11/config.mk:26` setzt kein `-DNDEBUG`, deshalb
ist `#ifndef NDEBUG` im Release-Build immer wahr.

Build:

```
bash /opt/data/projects/comi-hd/autopilot/build-lane.sh \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11
```

Ausgang: `LINK scummvm` (nur bestehende Warnungen, keine Fehler).

## 2. Messaufbau

Raum 9, kein Inventar, keine HD-Dumps (`HD_DUMP_*` nicht gesetzt), feste
Bildzahl `HD_EXIT_AFTER=400`, Xvfb `:99`, jeweils ein ScummVM-Prozess. Beide
Laeufe endeten regulaer mit `rc=0` und letztem Frame `F=399`, also derselben
Frame-Spanne 0..399.

Befehl (aus dem jeweiligen Laufverzeichnis, `game`/`hd` als Symlink auf
`/opt/data/local/comi-hd-repo`):

```
DISPLAY=:99 [HD_VERIFY_OBJECTS=1] HD_EXIT_AFTER=400 \
  <LANE>/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=9 comi
```

Ohne Env wurde `HD_VERIFY_OBJECTS` explizit entfernt (`env -u`).

## 3. Zahlen

| Lauf | `VERIFY obj=` | FRAME-TIMING-Zeilen | avg-Mittel | max global | FPS-Mittel | Wall | rc |
|---|---:|---:|---:|---:|---:|---:|---:|
| ohne Env | **0** | 13 | 59,15 ms | 780 ms | 17,27 | 44,63 s | 0 |
| `HD_VERIFY_OBJECTS=1` | **800** | 13 | 59,23 ms | 791 ms | 17,25 | 44,53 s | 0 |

Die avg-Mittel sind ueber die 13 `FRAME-TIMING`-Zeilen (alle 30 Frames)
gemittelt; `max global` ist das groesste `max=` ueber den Lauf. Beide Laeufe
sehen identisch aus:

```
F=390 FRAME-TIMING: avg=54ms max=98ms FPS=18.5 (30 frames)   # ohne Env
F=390 FRAME-TIMING: avg=53ms max=99ms FPS=18.9 (30 frames)   # mit Env
```

Mit Env: 800 Zeilen = 2 Objekte je Frame ueber 400 Frames
(`obj=275(cannon-treasure-door)` und `obj=279(ramrod-object)`, je 400x). Beide
haben hier `isHD=0` (Raum 9, 8-Bit-Texturen, colors 217 bzw. 45), `sizeOK=1`,
`posOK=1`, `matches=20/20`. Der Zaehlbeleg ist damit unabhaengig davon, ob die
Textur wirklich HD ist.

## 4. Bewertung

Der Overhead des Blocks (Farbzaehlung ca. 5000 Proben in eine `HashMap`,
Namensabfrage, 20 Zufallsvergleiche) verschwindet in Raum 9 mit nur 2 Objekten im
~56-ms-Frame-Rauschen. Eine messbare Frame-Verbesserung ist hier **nicht** zu
sehen; das wird nicht beschoenigt. Default aus bleibt sinnvoll, weil die Kosten
je Objekt anfallen und mit der Objektzahl wachsen (Raum 9 ist der guenstigste
Fall), waehrend der Block reine Debug-Ausgabe liefert und im Release-Build
ohnehin nie gebraucht wird. Das Gate macht den Debugpfad explizit anforderbar,
ohne den Normalfall je Objekt eine `getenv`-Abfrage zahlen zu lassen.

## 5. Logs

- `reports/konform/issue07/hd_state_ohne.log` (0 `VERIFY obj=`)
- `reports/konform/issue07/hd_state_mit.log` (800 `VERIFY obj=`)
- `reports/konform/issue07/stdout_ohne.log`, `stdout_mit.log`
- `reports/konform/issue07/timing_ohne.txt`, `timing_mit.txt`
- Rohlaeufe: `reports/konform/issue07/run_ohne/`, `run_mit/`
