# BEFUND 51n – maskenbewusster Export fuer alle 84 Frames von AKOS 0063

**Status:** Vollstaendig. **84 von 84 Frames** sind gebaut und gemessen
(Cel 0–83), keine fehlenden Cels. Kein Engine-Eingriff, kein Build, kein
Schreibzugriff auf `hd/`. Kandidaten unter
`reports/konform/issue51n/kandidat/`, Messung in
`reports/konform/issue51n/messung_frames.csv`/`.json`, Laufzeiten in
`reports/konform/issue51n/progress.csv`. Nachrechnen:

```
/opt/data/local/comi-hd-repo/.venv-upscale/bin/python \
  reports/konform/issue51n/build_all.py --resume
python3 reports/konform/issue51n/measure_all.py
```

## 1. Ziel und Weg

Fuer alle 84 Frames von `LFLF_0013_AKOS_0063` denselben maskenbewussten Weg wie
in BEFUND_51i fuer Cel 67/57: 8-Bit-Cel direkt aus `game/COMI.LA0` dekodieren
(Decoder/Alpha-Regeln aus `scripts/extract_costumes_fixed.py`), Fuellindex vor
dem Skalieren auffuellen, mit demselben Modell
(`RealESRGAN_x4plus_anime_6B`) x4 hochskalieren und die Alpha-Silhouette der
Produktion unveraendert uebernehmen. `build_all.py` schreibt je Frame
`kandidat/LFLF_0013_AKOS_0063_aframe_<cel>.png` und eine Zeile
`cel,dauer_s,ok` nach `progress.csv`; die grossen Zwischen-PNGs liegen nur in
`reports/konform/issue51n/work/` und sind nicht committet.

## 2. Messvorschrift (aus 51i/51k uebernommen)

- **Messflaeche:** echte SD-Deckflaeche (`SD-Alpha == 255`), per NEAREST auf die
  4x-Groesse von Produktion/Kandidat – genau die Flaeche, auf der BEFUND_51i
  Cel 67 gemessen hat.
- **Luma:** `0.299R + 0.587G + 0.114B`.
- **Nebel-Rechteck:** BEFUND_51k nennt fuer die HD-Bildflaeche
  `(608,455)-(736,591)` im 1280x960-Dump. Ohne die Engine-DRAW-Position jedes
  der 84 Cels ist dieses Bildschirm-Rechteck nicht als Frame-Rechteck
  verfuegbar; die per-Frame-Entsprechung ist die SD-Deckflaeche aus 51i (das
  Nebel-Overlay selbst).
- **Schwellwert:** `25,0 Luma` „ausreissen“ – der in 51i/51h fuer Cel 67
  belegte Sprung (Produktion − 8-Bit = +25,04; 51h zaehlt `|Abw.|>25`).
  Zusaetzlich ausgewiesen: `|Abw.| > 2` (51h-Treuegrenze) und `> 20`
  (51m-Grenze „zu hell“). Nichts davon neu erfunden.

## 3. Zahlen (84 gebaute Frames, Cel 0–83)

Auf der SD-Deckflaeche, Produktion bzw. Kandidat minus 8-Bit-Quelle:

| Reihe | Median | Max | Max \|Abw.\| | Min | > 25 | > 20 | \|Abw.\| > 2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Produktion − SD | **+41,74** | +151,10 | +151,10 | −4,81 | **82** | 82 | 84 |
| Kandidat − SD | **−0,77** | +4,31 | +9,75 | −9,75 | **0** | **0** | 16 |

Die 16 Frames mit `|Abw.|>2` beim Kandidaten sind winzige Cels mit wenigen
deckenden Pixeln (z. B. Cel 8 mit 8 SD-Pixeln, ohne aufzufuellende Maske:
−9,75). Auf den grossen Nebel-Cels (SD-Deckflaeche >= 3.000 px, n = 48) liegt
der Kandidat bei Median **−0,71**, Max **−0,57**, `|Abw.|` max **0,95** und
**0/48** ueber 25 Luma; die Produktion liegt dort bei Median +45,54 / Max
+60,41.

Die beiden urspruenglich gemeldeten Cels:

| Cel | SD (8-Bit) | Produktion | Prod − SD | Kandidat | Kand − SD |
|---:|---:|---:|---:|---:|---:|
| 57 | 109,316 | 158,348 | +49,032 | 108,700 | **−0,616** |
| 67 | 110,414 | 160,266 | +49,852 | 109,704 | **−0,710** |

Damit ist die Helligkeit im Nebel gegenueber der 8-Bit-Quelle nicht mehr
ausgerissen: keiner der 84 Frames ueberschreitet 25 Luma, der groesste
Kandidatenfehler auf den grossen Cels ist 0,95 Luma. Die Produktionswerte hier
liegen – wie in 51m – auf der SD-Flaeche und enthalten den teildeckenden weissen
Saum; auf dem eigenen Produktions-Alpha reproduzieren sie die 51i-Werte
(138,46 / 136,47).

## 4. Zeitbudget

Gemessen: **84 Frames in 1.234,4 s**, im Mittel **14,70 s/Frame** (Median
15,70 s, Maximum 53,51 s). Der erste Lauf (Cel 0–68) brauchte 919,4 s; der
zweite Lauf mit `--max-seconds 540` baute die fehlenden **15 Frames (Cel
69–83)** in **315,0 s** (Mittel 21,00 s/Frame, Minimum 13,49 s, Maximum
31,18 s) und blieb damit klar unter dem 540-s-Budget. Alle 84 Cels sind in
`kandidat/` vorhanden und in der Messung enthalten; es fehlt kein Cel. `hd/`
ist unveraendert.
