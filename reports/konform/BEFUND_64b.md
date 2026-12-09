# Befund #64b - Ausloeser des Low-res-Blitzes in Raum 30

Lane `comi-b`, Branch `fix/lane-b64c`. Kein HD-Asset und kein `hd/`-Pfad geaendert.
Der Befund ist umkehrbar: alle neuen Trace-Ausgaben haengen an `HD_TRACE_EFFEKT=1`,
das Harness-Kommando `runscript` ist nur ueber `JEV_CMD_FIFO` erreichbar. Ohne diese
Umgebungsvariablen bleibt das Spielverhalten unveraendert.

## Ergebnis in einem Satz

Der 8-Bit-Abschnitt ist ein SMUSH-Video: `o8_startVideo()` in **Globalskript 416**
startet am Bytecode-Offset **636** die Datei **`zap010.san`**. `ZAP010.SAN` hat
**36 Frames**; im Melder-Video sind f0238-f0272 (35 Frames) durchgehend 8 Bit.
`renderHDComposite()` steigt bei aktivem SMUSH vor der Komposition aus
(`gfx.cpp:2094-2097` und `gfx.cpp:2284-2287`), deshalb zeigt das Fenster in dieser
Zeit das native 640x480-Video statt des HD-Komposit.

## Beleg: Logzeile und Opcode

Erzwungener Start von Skript 416 in Raum 30 (`runscript 416` ueber die FIFO,
`HD_TRACE_EFFEKT=1`):

```
F=231 EFFEKT runScript n=416 room=30 frame=111
F=231 EFFEKT startVideo script=416 off=636 room=30 frame=231 file=zap010.san
F=231 EFFEKT roomOps script=416 off=839 room=30 frame=231 subop=0x58
F=231 EFFEKT darkenPalette script=416 off=840 room=30 frame=231 a=255 b=255 c=255 d=24 e=229
F=231 EFFEKT roomOps script=416 off=866 room=30 frame=231 subop=0x58
F=231 EFFEKT darkenPalette script=416 off=867 room=30 frame=231 a=255 b=255 c=255 d=230 e=255
```

(opcode 0xB9 = `o8_startVideo`, `script_v8.cpp:1118`; die Palette-Operatoren danach
sind der Hell/Dunkel-Rahmen des Blitzes, nicht der Umschalter). Vollstaendiger Auszug:
`logs/startvideo416_hd_state.txt`.

Die Framezahl des Videos ist mit demselben Befehl nachrechenbar:

```
$ python3 reports/konform/issue64b/smush_frames.py run/game/RESOURCE/ZAP010.SAN
file=run/game/RESOURCE/ZAP010.SAN bytes=768114 AHDR_size=794 version=2 nframes=36 dummy=0
```

Das passt zum Video-Befund aus Runde 1 (f0238-f0272 = 35 Frames 8 Bit; ein
Grenzframe des 36-Frame-Videos liegt ausserhalb des gemessenen Sprungpaars).
Ausgabe: `logs/zap010_header.txt`.

## Was statisch in Raum 30 steht (und was nicht der Ausloeser ist)

Raum 30 wurde mit `-u` gedumpt (Skripte, ENCD/EXCD, Objekte). Der Scan findet in
allen Raum-30-Skripten **genau zwei** Palette-/Uebergangs-Opcodes, beide in der
lokalen LSCR **2011**:

```
$ python3 reports/konform/issue64b/scan_palette_ops.py
room-30-2011.dmp file_off=216 (0xd8) subop=0x58 SO_ROOM_RGB_INTENSITY ctx=... ab 58 02 01 00 00 40 01 64 ...
room-30-2011.dmp file_off=439 (0x1b7) subop=0x5f SO_ROOM_SATURATION ctx=... ab 5f ...
# Treffer: 2 in 18 Raum-30-Dumps
```

LSCR 2011 ist **nicht** der Umschalter: ein erzwungener `runscript 2011` in Raum 30
lief nur bis `SO_ROOM_SATURATION` und erzeugte weder `fade*`/`transitionEffect`
noch ein Video. Auszug: `logs/ruleout_2011.txt`. Ausserdem wird 2011 beim
Raumeintritt nicht gestartet (siehe unten).

## Raumeintritt ohne Blitz

Mit `HD_TRACE_EFFEKT=1` und `--boot-param=30` gestartet, laufen beim Eintritt nur
die erwarteten Skripte 2000, 2001, 2010, 2002, 2014; der einzige Effekt ist
`fadeIn(129)` (kein Uebergang). Es gibt keinen `SO_ROOM_FADE`-, `SO_ROOM_TRANSFORM`-
oder `SO_ROOM_PALETTE`-Aufruf. Auszug: `logs/room30_entry_effekt.txt`.

Damit ist der Low-res-Blitz **kein** Raumwechsel-/Fade-Effekt und **kein** der
Palette-Operatoren aus LSCR 2011, sondern das SMUSH-Video aus Globalskript 416.

## Reproduktion (Kurzfassung)

```
# 1. Raum-30-Skripte dumpen (dumps/ im Arbeitsverzeichnis anlegen!)
cd reports/konform/issue64b/run && mkdir -p dumps
DISPLAY=:99 SDL_AUDIODRIVER=dummy HD_EXIT_AFTER=120 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=/opt/data/worktrees/comi-b/run/game --boot-param=30 -u comi
python3 ../scan_palette_ops.py dumps

# 2. Trace-Lauf mit erzwungenem Skript 416
#    (FIFO-Kommando "runscript 416", siehe JEV_CMD_FIFO in scumm.cpp)
grep "EFFEKT" hd_state.log | grep -E "416|startVideo|darken"
```

## Offen / Grenze

Der **Opcode-Ausloeser** ist belegt: `0xB9 o8_startVideo("zap010.san")` in
Globalskript 416, Bytecode-Offset 636, mit 36-Frame-Match zum gemeldeten 35-Frame-
Abschnitt. Der **natuerliche Spielpfad**, der Skript 416 in Raum 30 startet, wurde
nicht gefunden: kein Raum-30-Skript enthaelt einen literalen `startScript`/`jumpToScript`
auf 416; der einzige direkte Aufruf liegt in Globalskript 71 (Branch mit
`loadRoom(81)`). Der Blitz wurde daher ueber das Harness-Kommando `runscript 416`
ausgeloest, nicht durch einen nachgespielten Dialog-/Klickpfad. Ein echtes
h/r-Dump-Paar des Videos liegt deshalb nicht vor; die Zuordnung stuetzt sich auf
Raum-30-Hintergrund-Match des Melder-Videos und die 36-Frame-Länge von `ZAP010.SAN`.

Grenze: Natuerlicher Einstiegspfad zu Skript 416 in Raum 30 und ein echtes
HD/8-Bit-Dump-Paar des Blitzes bleiben offen.
