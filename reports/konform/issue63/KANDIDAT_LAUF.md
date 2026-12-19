# Issue #63 – Kandidatenpack AKOS 0365 im eigenen HD-Root (Build-Lane)

Rolle: build. Branch `build/63-kandidat` von `origin/main` (`8d5957a7`),
Datum 2026-12-19. Kein Push, kein Merge, kein Tag, kein Release, keine
Issue-Kommentare; `hd/` und `hd_candidate63/` nur gelesen/verlinkt, `hd/`
unveraendert. Fremde Arbeitsbaum-Aenderungen (`scripts/setup_build_env.sh`,
`opencode.json`, `run/`) blieben unangetastet. Issue #63 bleibt **OFFEN**.

## 1. Kandidaten-HD-Root (Scratch, ausserhalb des Repos)

Root: `/opt/data/cache/scratch/63-kandidat-hd`

Aufbau (Skript in der Lane, nur Symlinks):

- 8 Top-Level-Eintraege aus `hd/` per Symlink uebernommen:
  `audio`, `backgrounds`, `bg_0019.png`, `fonts`, `hd.json`, `object_map.json`,
  `objects`, `objects_layers`.
- `costumes/` als echtes Verzeichnis mit **25302** Symlinks:
  - alle Dateien ausser den 12 AKOS-0365-Dateien -> `hd/costumes/...`
  - die 12 `LFLF_0072_AKOS_0365_aframe_0..11.png` ->
    `hd_candidate63/costumes/LFLF_0072_AKOS_0365_aframe_0..11.png`
- Vollstaendigkeitspruefung: 25302/25302 Costume-Links, 0 kaputte Links,
  0 abweichende Ziele; 12 Kandidaten-Overrides.

Beleg:

```
readlink /opt/data/cache/scratch/63-kandidat-lauf/hd
-> /opt/data/cache/scratch/63-kandidat-hd
readlink /opt/data/cache/scratch/63-kandidat-hd/costumes/LFLF_0072_AKOS_0365_aframe_0.png
-> /opt/data/local/comi-hd-repo/hd_candidate63/costumes/LFLF_0072_AKOS_0365_aframe_0.png
readlink /opt/data/cache/scratch/63-kandidat-hd/costumes/LFLF_0072_AKOS_0365_aframe_11.png
-> /opt/data/local/comi-hd-repo/hd_candidate63/costumes/LFLF_0072_AKOS_0365_aframe_11.png
git status --porcelain hd/ hd_candidate63/   # vorher und nachher leer
```

HD-Pfadmechanismus der Lane (kein neuer Schalter, keine Code-Aenderung):
`SICHT_BIN` zeigt auf einen Scratch-Wrapper, der in
`/opt/data/cache/scratch/63-kandidat-lauf` wechselt (`game -> $REPO/game`,
`hd -> 63-kandidat-hd`) und das vorhandene
`/opt/data/local/comi-hd-repo/scummvm/fork/build-x11/scummvm` startet.
Das Log belegt:

```
WARNING: ScummEngine: HD path from sibling: ./hd!
WARNING: hd_trace: HdCostumeManager: 25302 HD costume frames available!
WARNING: HD mode enabled, scale=4, path=./hd!
```

CWD des laufenden Prozesses ist `/opt/data/cache/scratch/63-kandidat-lauf`,
`./hd` zeigt auf `/opt/data/cache/scratch/63-kandidat-hd`.

## 2. Frischer Sichtlauf

Befehl (Basis wie im Briefing, zusaetzlich Warte-/Timeout-Werte und die
vorhandenen Trace-Variablen fuer die Frame-Logzeilen):

```
SICHT_BIN=/opt/data/cache/scratch/63-kandidat-bin.sh \
SICHT_CMD_WARTE=14 SICHT_CMD_DELAY=2 SICHT_FRAMES=300 SICHT_TICKS=220 \
HD_STATE_LOG=1 HD_TRACE_ACTORS=1 HD_TRACE_DRAW=1 HD_TRACE_LIMBS=1 \
SICHT_OUT="$PWD/reports/sicht/63-kandidat" \
SICHT_CMD_FILE="$PWD/reports/konform/issue63/kandidat-cmd.txt" \
bash /opt/data/projects/comi-hd/autopilot/sicht.sh 63 30 160
# -> abbruch nach 110 s, rc=0; rc=0 h=200 r=200
```

`sicht.sh` waehlte automatisch das Raum-30-Paar `h00024/r00024` (vor der
Pin-Aufnahme). Fuer den Beleg wurde daraus nicht verwendet; das Paar wurde
aus demselben frischen Lauf auf den Mort-Frame `h00051/r00051` umgestellt
und `hd.png`, `8bit.png`, `8bit_nativ.png`, `diff.png`, `ausrichtung.txt`,
`messung.txt` daraus neu erzeugt. `seq/` ist geloescht.

### Frame-Logzeilen (`hd_state.log` des Laufs)

```
F=0   ROOM CHANGE: entering room 30, 200 objects:
F=0   JEV INV: count=0 objs=
F=119 JEV OBJSTATE: obj=707 name=voodoo-pin-object pos=(392,328) sz=(16x40) where=1 untouch=0
F=138 ROOM CHANGE: entering room 72, 200 objects:
F=138 JEV INV: count=1 objs=707
F=138 ACTORS i=4 num=80 costume=0365 room=72 number=4 visible=1 dup=0
F=138 DRAW kostuem actor=4 costume=0365 cel=5 hd=(1008,972) 8bit=(252,243) blit=576x624 sort=380
F=150 costume HIT: actor=4 costume=0365 cel=0 pos=(1008,972) surf=576x624 sort=380 scl=255,255 blit=576x624
F=150 DRAW kostuem actor=4 costume=0365 cel=0 hd=(1008,972) 8bit=(252,243) blit=576x624 sort=380
F=154 DRAW kostuem actor=4 costume=0365 cel=0 hd=(1008,972) 8bit=(252,243) blit=576x624 sort=380
F=179 ROOM CHANGE: entering room 30, 200 objects:
F=179 JEV INV: count=1 objs=707
```

Frame-Zuordnung aus `seq/frames.txt` (vor dem Loeschen):
`00051 frame=154 arm=0 t=770`. Gewaehlt: **F=154, Cel 0, Raum 72**
(Folgeraum nach `act 7 707`, Vorbild run63d F=256 mit Cel 0).

## 3. Messung (`h00051/r00051`)

Paar-Ausrichtung (Algorithmus aus `sicht.sh`):

```
basis=h00051.ppm/r00051.ppm
korrelation=0.851
abweichung_pixel=119688
ausrichtung: sicher (Korrelation 0.851, mittlere Differenz 16.34)
```

Fenster `320,400,640,480`, Weissmaske RGB alle Kanaele >= 250:

| Bereich | HD | 8-Bit |
|---|---:|---:|
| Fenster `320,400,640,480` | **1 px** | **0 px** |
| Mort-Box HD `288x312@(504,486)` / 8-Bit `144x156@(252,243)` | 1 px (`89,144` in Box) | 0 px |
| Vergleich Produktionspack `8c54a8d9` (Mort-Box/Fenster) | 7105 px | 0 px |

Fenster-Diff (Summen-RGB >25): 60944 Pixel, Mittel 35.51 (Vollbild: 119688
Pixel, Mittel 16.34). Der verbleibende einzelne HD-Weisspunkt ist ein
Glanzsprenkel im Kandidatenpack (Textur frame0: 67 weisse Pixel gesamt,
Block 0; Produktionspack 28811).

Wiederverwendete bestehende Messskripte (nicht neu geschrieben):

```
/opt/data/local/comi-hd-repo/venv/bin/python3 reports/konform/issue63/run63d/measure_scene.py
# (auf h00051/r00051 umgebogen):
HD  (h_scene_f256, 1280x960): box=288x312@504,486 weiss=1 px (0.00% der Box) groesste=1 bbox=(89, 144, 1, 1)
8bit(r_scene_f256, 640x480): box=144x156@252,243 weiss=0 px (0.00% der Box) groesste=0 bbox=(0, 0, 0, 0)

/opt/data/local/comi-hd-repo/venv/bin/python3 reports/konform/issue63/measure_mort63.py /opt/data/cache/scratch/63-kandidat-hd
# 12/12 Dateien, 576x624, Anker/Blit 4.000, Maske IoU 0.9967,
# texture frame0: white=67 inside_8bit_mask=67 statt 28811 (Produktion);
# die alte Assertion 'white > 20000' FAILt erwartungsgemaess, alle uebrigen PASS.
```

## 4. Vision-Gate

Gate ist bis `2026-12-21T10:30:40Z` `RATE_LIMITED`. Aufruf gemaess Briefing
ausgelassen; keine Abnahme, kein `ergebnis.json`/`montage.png`, kein
`reports/sicht/63-kandidat/vision_gate/`. Die Sicht-HTML/Abnahme bleibt bei
Kolja; `meta.json` nennt `room: 30` gemaess Auftrag und `szenen_room: 72`
(Szene nach dem Pin).

## 5. Commit-Inhalt

- `reports/konform/issue63/kandidat-cmd.txt` (FIFO-Befehlsfolge)
- `reports/konform/issue63/KANDIDAT_LAUF.md` (dieser Bericht)
- `reports/sicht/63-kandidat/{8bit.png,8bit_nativ.png,hd.png,diff.png,ausrichtung.txt,messung.txt,meta.json,sicht_cmd.log}`
- `seq/` im Sichtordner geloescht; keine Rohdumps im Commit.

## 6. Score

```
# Score, Stand 2026-12-19T21:04:21Z

PSP: matched 5 von 5 Port-Frames gegen 9 Referenzframes, 0 davon leer, 3 verschiedene Bildinhalte
     Ehrlich (Metrik v3): echt gematcht 5 von 5 (Mindestkorrelation 0,7), mittlere beste Korrelation 0.996
     Zusatz (Metrik v2): SSIM 0.9692, FLIP 0.0521, Kantenanteil 0.0894 bei 7787 Maskenpixeln

COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien

Ziel: PSP matched steigt, COMI issues und luecken sinken, hd_objekte steigt.
```
