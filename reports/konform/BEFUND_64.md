# Befund #64 - Kessel-Blitz faellt im Melder-Video auf 8 Bit zurueck

Lane `comi-b`, Branch `fix/lane-b64`. Kein HD-Asset und kein `hd/`-Pfad geaendert.
Reporter-Video (untracked): `reports/konform/issue64/video_frames/f0001.png` .. `f0385.png`,
Inhalt 1400x1050 = 640x480 * 2.1875 bei x=140..1539 (1680x1050 gesamt, schwarze Seitenbalken).

## Messung: welcher Frame ist 8 Bit?

Kriterium: ein 8-Bit-Frame ist die Hochskalierung eines 640x480-Bildes. Also Spielbereich
auf 640x480 verkleinern und mit NEAREST zurueck auf 1400x1050; die mittlere Abweichung
(`recon`) sinkt, wenn das Bild aus 640x480 stammt. Zusaetzlich kontrastnormierte Schaerfe
(Median `|Gradient| / Standardabweichung` je 175x175-Kachel). Genau ein Sprungpaar:

```
$ python3 reports/konform/issue64/measure_flash.py
f0238 recon=4.59 d_recon=-1.30 normsharp=0.1196 d_sharp=-0.0082
f0273 recon=5.86 d_recon=+1.31 normsharp=0.1280 d_sharp=+0.0086
```

Vorher (f0237) `recon=5.90 normsharp=0.1278`, nachher (f0273) `recon=5.86 normsharp=0.1280`.
Damit ist **f0238 bis f0272 (35 Videoframes) durchgehend 8-Bit**, ab f0273 wieder HD.
Die Aenderung betrifft das ganze Spielfenster, nicht nur Kessel/Flammen: die
Schaerfe sinkt in allen strukturierten Kacheln, die Rand-/UI-Kacheln bleiben gleich
(vollstaendige Matrix in der Messausgabe des Laufs). Der sprunghafte Beginn faellt mit
dem Blitz zusammen (Mittelluma f0237 64.01 -> f0238 65.31, +1.3).

Reproduzierbar mit obigem Befehl; Ausgabe zusaetzlich in
`reports/konform/issue64/measure_flash.txt`.

## Mechanismus im Code

`renderHDComposite()` wird **nur** aus `ScummEngine::drawDirtyScreenParts()` aufgerufen
(`gfx.cpp:614`) und schreibt dort das HD-Komposit in den Systempuffer. Die
Uebergangs-/Effektspur zeichnet dagegen direkt am Komposit vorbei:

- `transitionEffect()` setzt nur Dirty-Strips und ruft `updateDirtyScreen(kMainVirtScreen)`
  (`gfx.cpp:9678` und `gfx.cpp:9785`).
- `updateDirtyScreen()` -> `drawStripToScreen()` -> `_system->copyRectToScreen(...)`
  (`gfx.cpp:930`) blittet die **8-Bit**-VirtScreen hochskaliert auf den Schirm.
- `dissolveEffect()` kopiert die 8-Bit-Bytes ebenfalls direkt
  (`gfx.cpp:9936`), `scrollEffect()` ab `gfx.cpp:10018` ebenso.

Solange ein solcher Effekt laeuft, wird `drawDirtyScreenParts()` nicht erreicht; das
fertige HD-Komposit bleibt unbenutzt, und das komplette Spielfenster erscheint als
640x480-Hochskalierung. Das deckt sich exakt mit der Messung (ganzes Fenster, nicht nur
ein Objekt). Das Ausblenden des HD-Bildes fuer einen Sonderfall ist dagegen nur fuer
vollbilddeckende Hintergrundobjekte implementiert (`object.cpp:689-700`), nicht fuer
den Kessel.

Die Palette-Operatoren des Blitzes liegen in `script_v8.cpp:753` (`SO_ROOM_PALETTE`) und
`script_v8.cpp:777-782` (`SO_ROOM_TRANSFORM` -> `palManipulateInit`); welche der beiden
den Kessel-Blitz im Skript ausloest, ist mit dem Video allein nicht zu trennen (offen).

## In-Game-Versuch (kein Dump-Paar)

Raum 30 laesst sich laden (`--boot-param=30`, Lauf `reports/konform/issue64/run64/`):

```
F=0 ROOM CHANGE: entering room 30, 200 objects:
F=0 ROOM OBJ: oi=13 obj=712 fl=0 state=1 pos=(272,16) sz=(368x304)
F=0 step2.5 SKIP: obj=712() state=0 pos=(272,16) sz=(368,304) room=30
F=36 JEV OBJSTATE: obj=712 name= pos=(272,16) sz=(368x304) where=1 untouch=1
F=48 ROOM CHANGE: entering room 29, 200 objects:
```

Die Klickversuche auf den grossen Raumteil (obj 712, Mitte 456/168) und die Voodoo-Lady
haben den Blitz nicht ausgeloest, sondern nach Raum 29 gefuehrt. Ein h/r-Dump-Paar des
Blitzframes existiert daher nicht. HD_DUMP_SEQ lief mit `HD_CAPTURE_STEP=1` und
`HD_DUMP_REF=1`; die 402 PPM-Paare liegen ungetrackt unter `dumps/issue64_run64/`
(623 MB, bewusst nicht committet). Logauszug: `reports/konform/issue64/logs/room30_entry.txt`.

## Offen

- Ausloesender Skript-Opcode des Kessel-Blitzes (Palette vs. Fade/Transition) durch
  Skript-Dump von Raum 30 belegen und danach entweder den Effektpfad durch
  `renderHDComposite()` fuehren oder den Blitz als HD-Overlay zeichnen.
- Ohne Dump-Paar keine Pixel-Diff-Gegenprobe HD vs. 8 Bit im selben Spielstand.
