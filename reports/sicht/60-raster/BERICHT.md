# Issue #60 Teil 5: Raster-/Streifenstoerung beim Raumwechsel 30->29 (frischer Lauf 2026-12-19)

- Lane `sicht60-raster`, Raum 29, Fenster `0,0,320,240` (Streifenblock) und zweite
  Stoerflaeche `0,80,360,260` (gepunktetes Raster), Bilder `hd.png`/`8bit.png` 1280x960.
- Aufnahme wortgleich:
  `SICHT_OUT="$PWD/reports/sicht/60-raster" SICHT_CMD=$'room 30\n\n\nroom 29' SICHT_CMD_WARTE=4 SICHT_CMD_DELAY=2 bash /opt/data/projects/comi-hd/autopilot/sicht.sh 60 29`.
  Abbruch nach 17 s, rc=0, 33 h-/r-Paare (`seq/frames.txt`, Dump-Schritt 3: F=1..97).
  `sicht_cmd.log`: `room 30`, `room 29`. `run.log`:
  `ROOM 30 queued for frame 2`, `ROOM 29 queued for frame 40`.
- Frame-Serie: idx 0 (F=1, t=5) Raum 29 (Start), idx 1..13 (F=4..40, t=20..200)
  Raum 30, idx 14..32 (F=43..97, t=215..485) Raum 29. Wechsel 30->29 zwischen
  idx 13 (F=40, Raum 30) und idx 14 (F=43, Raum 29); dazwischen liegt kein
  Dump-Frame.

## Streifenblock 0,0,320,240 und Raster 0,80,360,260

- In allen 33 HD-Frames `h00000..h00032` und allen 33 8-Bit-Frames
  `r00000..r00032` sind im Fenster `0,0,320,240` keine vier senkrechten
  Bildmuell-Streifen mit schwarzen Trennlinien sichtbar. Raum 30 zeigt den roten
  Raum mit gruenem Ball/Korb, Raum 29 den Baum/Steg (auch Start-frame idx 0).
- Auch das gepunktete Raster in `0,80,360,260` ist in keinem der 33 HD- und
  keinem der 33 8-Bit-Frames sichtbar.
- Damit fehlen beide Stoerflaechen in diesem Lauf sowohl im HD-Bild als auch im
  8-Bit-Bild; es gibt keinen Frame, in dem der Streifen-/Raster-Glitch nur im
  HD-Bild auftritt.

## Sichtpaar und Gate

- Gewaehltes Paar (sicht.sh): `h00015.ppm/r00015.ppm` (idx 15, F=46, t=230,
  Raum 29). `messung.txt`: Korrelation 0,977, abweichende Pixel 228726.
  `ausrichtung.txt`: sicher, mittlere Differenz 19,14. Im Fenster
  `0,0,320,240`: mittlere Summen-Differenz 22,37 (7,46 je Kanal), 15,63 % Pixel
  ueber 25; im Fenster `0,80,360,260`: 19,82 (6,61 je Kanal), 14,00 % ueber 25.
- Vision-Gate (`harness/vision_gate.py gate --issue 60 --raum 29 --fenster
  0,0,320,240 --frage "Sind im rechten HD-Bild im Fenster oben links vier
  senkrechte Bildmuell-Streifen sichtbar?" --sicht reports/sicht/60-raster`):
  Exitcode 0, Status bestanden, beide Modelle einig `nein` (Primaer 3/3 nein,
  Gegenprobe 3/3 nein). Im rechten HD-Bild des Paares sind oben links Blaetter
  und Himmel, keine vier Streifen. Kein Nachweis eines sichtbaren Glitches in
  diesem Paar; Belege `vision_gate/ergebnis.json`, `vision_gate/montage.png`.

## Grenzen

- `sicht.sh` dumpt jeden dritten Spiel-Frame; ein 1-2 Display-Frames kurzer
  Glitch zwischen den Dumps (F=40 -> 43) koennte entgehen. Der fruehere Lauf
  `reports/sicht/60-zwischen` mit `HD_CAPTURE_STEP=1` fand in 116 lueckenlosen
  Dump-Frames ebenfalls keinen Zwischenframe. Der gemeldete 4-Streifen-Block/
  Raster ist in diesem frischen Dump-Lauf nicht reproduziert.
- Kein Code, kein Fix, kein Build, `hd/` und Saves unveraendert; `seq/` vor dem
  Commit geloescht. Issue #60 bleibt OPEN.
