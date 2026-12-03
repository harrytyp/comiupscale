# Befund Issue #4 – 8-Bit-Akteure hinter HD-Assets

Lane `/opt/data/worktrees/comi-c`, Branch `fix/lane-c4`, Basis `main` = `d68ecd9f`.
Datum 2026-12-03. Messung mit dem Lane-Build (`build-x11/scummvm`), Display `:96`.

## Kurzfassung

- **Kein neuer Fix in diesem Lane.** Die gemessenen Reste sind entweder klein
  (Raum 9/12/44: 0,008 bis 0,079 % der Bildflaeche) oder bereits einem anderen
  bekannten Pfad zuzuordnen (Raum 25 = Banjo-Aktor mit HD-Anker ausserhalb des
  Fensters, #27).
- Die drei im Auftrag genannten Pfade decken den Fall **nicht** ab: #16 behandelt
  aufgenommene Raumobjekte (`whereIsObject()!=WIO_ROOM`), #34 Objekt-Alpha/Symlink,
  #38 PNG-Kanal-/Formatmetadaten. Der Akteurspfad ist `gfx.cpp` Schritt 2.6
  (HD-Kostuem) und 2.6b (`actorBBoxMask`).
- Ein experimenteller Fix (eigenen 8-Bit-Rest im ganzen Akteurskasten aus dem
  HD-Hintergrund zurueckholen) hatte keine belastbare Wirkung und wurde
  **zurueckgenommen**; der Arbeitsbaum enthaelt keine Code-Aenderung.

## Messaufbau

Jeder Lauf:

```
cd /opt/data/worktrees/comi-c/run
DISPLAY=:96 JEV_CMD_FIFO=/opt/data/tmp/jev_cmd_comi-c.fifo \
  HD_CAPTURE_ROOM=<RAUM> HD_DUMP_STEPS=1 HD_DUMP_FULL=1 HD_TINT_8BIT=1 \
  HD_EXIT_AFTER=60 \
  ../scummvm/fork/build-x11/scummvm --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=<RAUM> comi
```

`HD_TINT_8BIT=1` malt jede 8-Bit-Vordergrundflaeche magenta. Gezaehlt werden die
exakt magenta Pixel `(255,0,255)` je Stufe. `HD_DUMP_FULL=1` legt die Stufen in
2560x1920 ab; die Zahlen sind also HD-Punkte (1 Achtbitpunkt = 16 HD-Punkte).

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue4/measure_magenta.py <dump-ordner>
```

## Ergebnis je Kandidat (Magenta nach Schritt 4, vor 2.6b/2.8)

| Raum | 2_vordergrund | 4_kostueme | Anteil | Rest-Bbox (HD) |
|---|---:|---:|---:|---|
| 9 (2x-Dump) | 144192 | 102 | 0,008 % | (286,256)-(413,455) |
| 12 | 98416 | 2297 | 0,047 % | (917,748)-(1211,1514) |
| 44 | 187856 | 3879 | 0,079 % | (76,408)-(2167,1327) |
| 25 | 2240112 | 68592 | 1,396 % | (0,0)-(1183,1887) |
| 40 | 2069248 | 2065292 | 42,0 % | (0,0)-(1095,1887) |

Raum 40 ist der Schiffskampf mit laufender Kamera. Der Wert schwankt mit dem
Zustand der sauberen Vergleichsvorlage (zweiter Lauf mit derselben Binary:
312832 -> 153067, 3,1 %), deshalb ist Raum 40 als Einzelbild **nicht** als
Akteursrest belastbar.

## Gegenprobe: Raum 25 stammt von Akteuren

Derselbe Lauf mit `HD_NO_ACTORS=1` (Objekte und Hintergrund weiter an):

```
1_hintergrund 0   2_vordergrund 0   3_objekte 0   4_kostueme 0 Magenta-Pixel
```

Damit ist belegt: die 68592 Restpunkte in Raum 25 sind 8-Bit-Akteure. Die Flaeche
umfasst den Banjo-Koerper (akos 0146, `costume HIT actor=5 ... pos=(-1376,0)`),
dessen HD-Textur vollstaendig links ausserhalb des Fensters liegt. Das ist der
bekannte Ankerfall aus #27, nicht der Masken-/Alpha-Pfad von #16/#34/#38.

## Verworfener experimenteller Fix

In `step2.6` wurde zusaetzlich der eigene 8-Bit-Rest im **ganzen Akteurskasten**
aus dem HD-Hintergrund zurueckgeholt (`hdActorMap == ai`), nicht nur innerhalb der
HD-Textur. Ergebnis:

```
Raum 44   vorher 3879 -> nachher 3847 Magenta-Punkte
Raum 12   vorher 2297 -> nachher 2142
Raum 25   vorher 68592 -> nachher 68592 (unveraendert)
```

Die Reste liegen also ueberwiegend nicht im Kasten eines in diesem Bild
gezeichneten HD-Akteurs. Der Lauf traf zudem einen anderen Frame. Die Aenderung
wurde mit `cp /tmp/gfx_c4_before.cpp` vollstaendig zurueckgenommen; `git diff`
zeigt keine Aenderung an `gfx.cpp`.

## Sichtpruefung

`sicht.sh 4 12` liefert direkt nur Korrelation **0.018** (8bit 640x480 gegen HD
1600x1200, 54,6 % Abweichung): der HD-lose Lauf bringt den boot-param nicht in
denselben Moment. Deshalb stammt das abgelegte Paar aus **einem**
`HD_DUMP_SEQ`-Lauf Raum 12, Index `00025`:

- `h00025.ppm` (HD-Komposit, 1280x960) gegen `r00025.ppm` (8-Bit-Ebene, auf
  1280x960 skaliert), Korrelation **0.903**, MAD 6,20, Abweichung >25 in
  78419/1228800 Punkten.
- Herkunft in `reports/sicht/4/meta.json`; Dateien `8bit.png`, `hd.png`,
  `diff.png`, `messung.txt`, `ausrichtung.txt`, `index.html`.

## Dateien

- `reports/konform/issue4/measure_magenta.py` – Zaehlung je Stufe
- `reports/konform/issue4/run_candidates.sh`, `run_candidates_after.sh` – Laeufe
- `reports/konform/issue4/messung_room*.txt`, `messung_after_room*.txt`,
  `messung_noact_room25.txt` – Rohzahlen
- `reports/konform/issue4/stufen_png/` – Stufen 2/4 als PNG je Raum (before, afterexp, noact)
- `reports/sicht/4/` – Sichtpaar, meta.json, index.html

## Nachrechnen

```
cd /opt/data/worktrees/comi-c
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue4/measure_magenta.py reports/konform/issue4/stufen_png/before_room44_4_kostueme.png
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue4/measure_magenta.py reports/konform/issue4/stufen_png/noact_room25_4_kostueme.png
```
