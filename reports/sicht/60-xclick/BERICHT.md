# Issue #60 Teil 6: X-Flaeche in Raum 29 vor und nach dem ersten Klick (Zwischenstand)

- Aufnahme A (vor Klick) abgeschlossen: frischer Lauf 2026-12-19, `sicht.sh 60 29 0`,
  `SICHT_CMD_FILE=vorclick.cmds` (`room 29`), `SICHT_CMD_WARTE=9`, `SICHT_FRAMES=45`.
  47 h-/r-Paare, Paar `h00012/r00012` (frame=37, nach `F=32 ROOM CHANGE: entering room 29`),
  Korrelation 0,977, `ausrichtung.txt` beginnt `sicher`, kein `ersatzpaar`.
  X-Flaeche im Fenster `128,80,360,504`: **421 px**, BBox `(194,94)-(225,131)`.
  Trace: 139x `CURSOR_HD obj=105` (F=0..138), mpos `(104,56)`.
  Vision-Gate: Exit 0 `bestanden`, beide Modelle einig `ja`.
- Aufnahme B (nach erstem Klick) folgt in diesem Branch.
