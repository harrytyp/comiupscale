# BEFUND 51n – maskenbewusster Export fuer alle 84 Frames von AKOS 0063

**Status:** Geruest / Messplan. Dieser Abschnitt enthaelt bewusst noch keine
Messzahlen; die Zahlen folgen nach dem Batchlauf in `progress.csv` und im
Messabschnitt. Produktionspack `hd/` wird nur gelesen, nie geschrieben.

## 1. Ziel und Weg

Fuer alle 84 Frames von `LFLF_0013_AKOS_0063` denselben maskenbewussten Weg
gehen, der in BEFUND_51i fuer Cel 67/57 belegt ist: 8-Bit-Cel direkt aus
`game/COMI.LA0` dekodieren, Fuellindex vor dem Skalieren auffuellen, mit
demselben Modell (`RealESRGAN_x4plus_anime_6B`) x4 hochskalieren und die
Alpha-Silhouette der Produktion unveraendert uebernehmen. Ergebnis ist ein
Kandidatenpack unter `reports/konform/issue51n/kandidat/`; kein Engine-Eingriff,
kein Build, kein Tausch in `hd/`.

## 2. Werkzeuge

- `reports/konform/issue51n/build_all.py` – Batchlauf ueber alle Frames.
  Dekoder/Alpha-Regeln aus `scripts/extract_costumes_fixed.py`, Upscale aus
  `scripts/upscale_esrgan.py`, Kandidatenaufbau wie
  `reports/konform/issue51i/build_candidate.py`.
- `reports/konform/issue51n/progress.csv` – je Frame `cel,dauer_s,ok`.
- Zwischenbilder liegen in `reports/konform/issue51n/work/` und werden nicht
  committet.

## 3. Messvorschrift (folgt)

Messflaeche, Schwellwert und Rechteck werden aus BEFUND_51i/51k uebernommen
und im Messabschnitt benannt, nicht neu erfunden. Kandidat wird pro Frame gegen
die 8-Bit-Quelle und gegen die aktuelle Produktionsdatei gemessen; Aggregat
ueber alle Frames: Median, Maximum und Anzahl der Frames ueber dem Schwellwert.

## 4. Ergebnis (folgt nach dem Lauf)
