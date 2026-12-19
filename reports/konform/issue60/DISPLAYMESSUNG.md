# Issue #60 Teil 8: Frischer 30-fps-Display-Lauf, 4-Streifen-Block und Wartesymbol zeitlich zugeordnet (Rolle build)

Stand 2026-12-19, Branch `nur` auf `origin/main` = `df247c3186500e42aa286a969cba840d5c5553e4`
(`git fetch origin`, HEAD == origin/main). Kein Code-, Schalter- oder Asset-Eingriff,
nichts geloescht/verschoben, kein Tag/Release, Issue #60 bleibt OPEN.

## Ergebnis in einem Satz

Der frische 30-fps-Display-Lauf (302 Dekodier-Frames, 0-basiert `f0000..f0301`)
zeigt den 4-Streifen-Block mit Stundenglas-Wartesymbol erneut in zwei gehaltenen
Zustaenden: Raumwechsel 30->29 in `f0068..f0076` (9 Frames, ~0,30 s) und
Rueckwechsel 29->30 in `f0160..f0161` (2 Frames, ~0,07 s). Der erste Block-Frame
`f0068` liegt praktisch exakt auf `WAITCURSOR an` (t=13272 ms) und
`CURSORBLIT w=320 h=224` (t=13276 ms): Abstand 0,2 ms bzw. -3,8 ms, also
gleichzeitig (innerhalb desselben 33-ms-Frames). Fuer den zweiten Block
(`f0160`) betraegt der nominale Abstand zu `WAITCURSOR an`/`CURSORBLIT`
+34,9 ms/+30,9 ms, also ebenfalls innerhalb ~1 Frame. Das Vision-Gate lief
deterministisch durch und endete mit Exit-Code **2** (`unklar`), weil beide
Modelle im Wochen-/Rate-Limit waren; gemaess Auftrag gueltiges Ergebnis, nicht
korrigiert.

## 1. Build und Regression

- Build-Befehl (vorhandener Wrapper, rc 0):
  ```
  PATH=/opt/data/cache/scratch/opencode/bin:$PATH \
  LD_LIBRARY_PATH=/opt/data/cache/scratch/opencode/ccache-deb/root/usr/lib/x86_64-linux-gnu \
  bash /opt/data/projects/comi-hd/autopilot/build-lane.sh \
    /opt/data/worktrees/comi-build/scummvm/fork/build-x11
  ```
  (Build-Konfiguration frisch mit denselben Configure-Flags wie
  `build-x11/config.log` in `scummvm/fork/build-x11` erzeugt; ccache-Treffer,
  Binary `scummvm/fork/build-x11/scummvm`, 65 MB.)
- `harness/regress.py` (Venv-Python, Baseline
  `/opt/data/projects/comi-hd/harness/baseline.json`, cwd Haupt-Repo):
  `Faelle: 33 Baseline, 38 jetzt, 5 neu (19, 30, 65, 66, 67)`, `keine Regression`, Exit 0.

## 2. Frischer 30-fps-Display-Lauf

Eigener Xvfb `:98` mit 2560x1920x24 (Xvfb aus dem Scratch-Deb,
`/tmp/xkbcomp`-Shim), damit die bestehende `:99` (1280x1024) unangetastet bleibt.
Lauf unter dem globalen `sicht.lock` (kein paralleler HD-Lauf). Skript
`/opt/data/cache/scratch/opencode/run_display60.sh` entspricht
`reports/konform/issue60/run_display.sh` und setzt zusaetzlich
`HD_CURSOR_BLIT_DUMP=/opt/data/cache/scratch/opencode/display60/cursor`.
Rohdump/Video liegen nur in `/opt/data/cache/scratch/opencode/display60/`.

Kernbefehle des Laufs:
```
DISPLAY=:98 JEV_CMD_FIFO=$RUN/jev_cmd.fifo HD_STATE_LOG=1 HD_TRACE_ARM=1 \
  HD_CURSOR_BLIT_DUMP=$RUN/cursor HD_EXIT_AFTER=1000000 \
  timeout -k 5 200 $BIN --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=/opt/data/worktrees/comi-build/run/game --boot-param=30 comi > run.log 2>&1 &
# FIFO: sleep 4, oeffnen; sleep 7; 10 s x11grab (30 fps) starten; sleep 2; room 29; sleep 3; room 30
DISPLAY=:98 timeout -k 2 10 ffmpeg -hide_banner -loglevel error -y -f x11grab \
  -framerate 30 -video_size 2560x1920 -i :98 -vf scale=640:480 \
  -c:v rawvideo -pix_fmt bgr24 cap.nut
```
Zeitmarken (`timeline.txt`): Programmstart `T0`, ffmpeg-Start `TFF`,
`TFF-T0 = 11,006 s`; `room 29` bei `T0+13,009 s`, `room 30` bei `T0+16,016 s`.

- Video: `ffprobe` 640x480, `r_frame_rate=30/1`, **302 Frames** (0-basiert
  `f0000..f0301`, PTS 0,000..10,067 s in 1/30-s-Schritten).
- Fenster im 640x480-Root-Frame: 400x300 bei `(240,180)` (1600x1200-Fenster
  auf 2560x1920). Der Block ist die linke obere 40-%-Flaeche des Fensters:
  **Box `(240,180)-(399,299)` = 160x120 = 19.200 px**. Auf das Fenster
  zugeschnitten/auf 640x480 skaliert entspricht das der alten Geometrie
  `(0,0)-(255,191)` = 256x192 = 49.152 px; vier Senkrechtstreifen zu je
  40x120 (Trennspalten bei x=280/320/360) mit Stundenglas mittig.
- Block-Frames:
  - Wechsel 30->29: **`f0068..f0076`** (9 Frames, ~0,30 s), Block-Box wie oben,
    19.200 px; `f0067` und `f0077` sind normale Raumframes.
  - Rueckwechsel auf 30: **`f0160..f0161`** (2 Frames, ~0,07 s), gleiche Box,
    19.200 px; `f0162` ist normaler Raum-30-Frame.
- Beleg-PNGs (aus dem frischen Lauf, Fenster 400x300 -> 640x480):
  `reports/sicht/60-display/f0068_block.png`,
  `reports/sicht/60-display/f0160_block.png`.

## 3. Log-Zahlen und zeitliche Zuordnung

Aus `hd_state.log` / `run.log` des Laufs:

| Zeile | Anzahl | Zeitpunkte (ms) |
|---|---:|---|
| `ROOM CHANGE` | 3 | F=0 room 30, F=110 room 29, F=140 room 30 |
| `WAITCURSOR an` | 3 | t=3274 (Boot 30), t=13272 (29), t=16304 (30) |
| `WAITCURSOR aus` | 3 | t=3533, t=13470, t=16335 |
| `CURSOR_HD` | 191 | ueber den Lauf (Cursor-Objekt 108) |
| `CURSORBLIT` gesamt | 195 | u.a. 1x1 `hash=4b95f515` |
| `CURSORBLIT w=320 h=224` | 2 | `CURSORBLIT 112 t=13276 hash=78dbe892`, `CURSORBLIT 144 t=16308 hash=78dbe892` |

Cursor-Dump (`HD_CURSOR_BLIT_DUMP`): `cursor_000001_4b95f515.bmp`,
`cursor_000112_78dbe892.bmp`, `cursor_000113_4b95f515.bmp`,
`cursor_000144_78dbe892.bmp`, `cursor_000145_4b95f515.bmp` (Wartesymbol-Hash
`78dbe892` genau an beiden Wechseln, jeweils nur kurz aktiv).

Zeitabstand (Frame-Zeit `TFF + n/30`, Log-Zeit `T0 + t/1000`; SDL-Tick-Null
naeherungsweise `T0`, Aufloesung 1 Frame = 33,3 ms):

| Ereignis | Frame | Frame-Zeit vs. Log | Abstand |
|---|---|---|---:|
| 30->29 Block beginnt | `f0068` | vs. `WAITCURSOR an` 13272 | +0,2 ms |
| 30->29 Block beginnt | `f0068` | vs. `CURSORBLIT` 13276 | -3,8 ms |
| 30->29 Block endet | `f0076` | vs. `WAITCURSOR aus` 13470 | +68,9 ms (2 Frames Nachlauf) |
| Rueckwechsel Block beginnt | `f0160` | vs. `WAITCURSOR an` 16304 | +34,9 ms (~1 Frame) |
| Rueckwechsel Block beginnt | `f0160` | vs. `CURSORBLIT` 16308 | +30,9 ms (~1 Frame) |

**Ja, gleichzeitig:** Der 4-Streifen-Block erscheint im selben Frame wie
`CURSORBLIT w=320 h=224`/`WAITCURSOR an` (Abstand <= 1 Frame, beim ersten
Wechsel < 4 ms). Er bleibt waehrend des Wartesymbol-Intervalls stehen und
verschwindet kurz nach `WAITCURSOR aus`. Das stuetzt den Present-Pfad-Befund
aus `DISPLAY.md` (alter `_screen` + Cursor-Overlay vor dem neuen Komposit).

## 4. Vision-Gate auf das Wartesymbol

Aufruf (Venv-Python, `harness/vision_gate.py`, Sichtordner in Scratch aus
frischem Display-Frame `f0068` als `hd.png` (Fenster-Crop, 640x480) und frischem
`8bit.png` aus `sicht.sh 60 29` (18 s, 34 Paare, Ausrichtung sicher), Fenster
`0,0,320,240`, faktische ja/nein-Frage):

```
/opt/data/local/comi-hd-repo/venv/bin/python3 harness/vision_gate.py gate \
  --issue 60 --raum 29 --fenster 0,0,320,240 \
  --sicht /opt/data/cache/scratch/opencode/gate_sicht60 \
  --frage "Ist im rechten HD-Bild oben links in einem senkrecht gestreiften Bereich ein Stundenglas-Wartesymbol sichtbar?"
```

- Exit-Code: **2** (`status: unklar`), `status_text: "primaeres Modell nicht erreichbar"`.
- Grund: beide Modelle (`xiaomi/mimo-v2.6-flash`, `xiaomi/mimo-v2.6-pro`)
  antworteten mit `RATE_LIMITED` ("weekly usage limit", Reset 2026-12-21T10:30:40Z).
  Deterministische Vorpruefung lief durch (kein Ablehnungsgrund), Score 0 Tokens.
- Belege kopiert nach `reports/sicht/60-display/vision_gate/ergebnis.json`
  und `montage.png`. Gemaess Auftrag ist Exit 2 im Rate-Limit gueltig; keine
  Korrektur/Wiederholung, kein `ja` behauptet.

## 5. Score-Zeile

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
am 2026-12-19T10:27:44Z (rc 0):

```
COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```

(PSP-Kontext: matched 5 von 5, SSIM 0.9922.)

## 6. Grenzen / Status

- Ein frischer Display-Lauf; Fenstergroesse im eigenen Xvfb 1600x1200 auf
  2560x1920, daher Block im Root-Frame 160x120 (40 % des Fensters) und im
  fenstergeschnittenen 640x480-Beleg 256x192 wie im alten `f0062`.
- Rohvideo `cap.nut` (266 MB), Frame-Serie, Logs und Cursor-Dumps liegen nur
  unter `/opt/data/cache/scratch/opencode/display60/`; im Branch nur Bericht,
  zwei kleine Beleg-PNGs und `ergebnis.json`/`montage.png`.
- Keine Code-/Schalter-/Asset-Aenderung, kein Loeschen/Verschieben, kein
  Tag/Release, keine Issue-Kommentare; Issue #60 bleibt OPEN.
