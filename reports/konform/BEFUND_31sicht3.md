# BEFUND 31sicht3 – Sichtpaar Schiffskampf Raum 40

**Ergebnis:** `sicht.sh 31 40` liefert ein sicheres Sichtpaar (59 HD-/59 8-Bit-Dumps,
Korrelation 0,863). Im sauberen Raum-40-Lauf (0040_shipcom1, Schiffskampf 1) zeigen HD und
8-Bit **genau eine grosse Schiffflaeche an derselben Stelle**. Oben rechts liegt in **keinem**
der beiden Bilder ein zweites Sprite. Das einzige HD-only-Objekt ist der Mauszeiger.

## Vorbedingungen

- `DISPLAY=:99 xdpyinfo` antwortet (rc=0), `pgrep -a scummvm` ist leer.
- Alte Dumps gesichert nach
  `/opt/data/projects/comi-hd/work/dumps/hd_seq_vor31sicht3_20261204-192228`,
  `hd_seq` danach neu und leer angelegt.

## Lauf (Versuch 1, 2026-12-04 19:22:33)

```
bash /opt/data/projects/comi-hd/autopilot/sicht.sh 31 40
rc=124 h=59 r=59
Paar h00000.ppm/r00000.ppm Korrelation 0.863 -> sicher
ende 2026-12-04 19:24:11
```

`rc=124` ist der Timeout des Spielprozesses nach 90 s; die 59 Dump-Paare waren zu diesem
Zeitpunkt bereits geschrieben und wurden vom Skript ausgewertet. Es blieb beim ersten Versuch,
weitere Raeume (41, 9) waren nicht noetig. Raum 40 ist laut `run.log`
`HD: loaded bg for room 40 (4800x4800) scale=4 (room 1200x1200)`; der Hintergrund ist
`hd/backgrounds/0040_shipcom1.png`, also der Schiffskampf.

## Zahlen (Frame h00000/r00000, 1230x960 = 1.180.800 Pixel)

Nachrechnen:

```
/opt/data/local/comi-hd-repo/venv/bin/python \
  reports/konform/issue31sicht3/measure31.py
```

- Mittlere Abweichung 8-Bit gegen HD: **3,92 pro Kanal** (RGB-Summe **11,75**).
- Flaeche mit RGB-Summe>40: **26.963 Pixel = 2,28 %**; >25: 31.846 Pixel = 2,70 %.
- Oben rechts (Box `x=922..1229, y=0..479`, 147.840 Pixel): maximale Differenz **12**,
  kein Pixel >40 (**0,00 %**). Vordergrundmaske gegen den Hintergrund: in HD **0** und in
  8-Bit **0** Pixel. Also kein zweites, kleineres Sprite oben rechts.
- Groesster Differenzzusammenhang: **Mauszeiger** Box `(140,62)-(299,173)`, **160x112 Pixel**,
  17.920 Pixel = **1,52 %** des Bildes, RGB-Summe>40 auf 100 % der Box. Nur im HD-Bild; in der
  8-Bit-Referenz ist diese Stelle Hintergrund. Kein Spiel-Sprite.
- Schiff: **eine** grosse Vordergrundflaeche in beiden Bildern.
  HD `area=32.182 px`, Box `(562,274)-(719,593)`, **158x320**;
  8-Bit `area=32.044 px`, Box `(562,274)-(720,593)`, **159x320**. Gleiche Position und Groesse,
  keine zweite Schiffflaeche an anderer Stelle.
- Zweite kleinere Vordergrundflaeche: `112x82 px`, Box `(138,650)-(249,731)`, in HD
  4.981 Pixel und in 8-Bit 4.958 Pixel, ebenfalls an identischer Stelle, nicht doppelt.
- Restdifferenzen innerhalb der Schiffbox (MAD 24,11; 15,54 % >40) sind Kanten-/
  Upscale-Unterschiede, keine zusaetzliche Zeichnung.

## Was das Bild zeigt

Das HD-Bild und die 8-Bit-Referenz desselben Frames sind deckungsgleich bis auf
Upscale-Kanten und den Mauszeiger. Die im Issue beschriebene Dopplung ("Schiffe erscheinen
doppelt an verschiedenen Positionen") ist in diesem sauberen Raum-40-Paar **nicht**
reproduzierbar. Das deckt sich mit `BEFUND_31d.md` fuer Raum 41, dort mit dem Vorbehalt eines
offenen Inventars; dieser Lauf ist dagegen sauber (kein `HD_CAPTURE_INV`, Aufnahme nur bei
geschlossenem Inventar).

Abgrenzung: Raum 25 (Banjo) ist ueber den Normalweg nicht erreichbar (Befund #46) und taugt
nicht als Sichtpaar; der Banjo-Teil von #31 bleibt damit offen.

## Dateien (Lane `fix/lane-c31sicht3`)

```
reports/sicht/31/8bit.png, hd.png, diff.png, meta.json, index.html, messung.txt,
                 ausrichtung.txt, 8bit_nativ.png
reports/konform/BEFUND_31sicht3.md
reports/konform/issue31sicht3/measure31.py, messung31.txt, versuche.txt
```

Nicht mitkopiert: `run.log`, `run/`, `serie/` (gross, im Hauptbaum).
