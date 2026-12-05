# BEFUND 51j – Kandidat 51i (Cel 67/57) im Engine-Lauf Raum 13

**Status:** Engine-Messung aus dem vorhandenen Lauf 51j, ausgewertet aus den Rohdaten
(`reports/konform/issue51j/dumps/`). Kein neuer Engine-Lauf, kein Build, kein Tausch
im Produktionspack `hd/`. Der Lauf wurde nach der Messung per SIGKILL beendet
(rc=137), bevor er Bericht und Commit schrieb; dieser Bericht wertet nur die
vorhandenen Dumps und Logs aus.

Nachrechnen (sechs Zeilen, Dump-Groessen, Fenster, Cel-Assets, Alpha):

```
python3 reports/konform/issue51j/engine_ab.py
```

Erzeugt/aktualisiert `reports/konform/issue51j/engine_ab.csv`. Hintergrundwert aus
dem Cel-19-Frame (F=6):

```
python3 - <<'PY'
from PIL import Image
import numpy as np
a = np.asarray(Image.open('reports/konform/issue51j/dumps/h00006.ppm').convert('RGB'), dtype=np.float64)
L = 0.299*a[...,0] + 0.587*a[...,1] + 0.114*a[...,2]
print(round(float(L[455:591, 608:736].mean()), 4))
PY
```

## 1. Messung je Frame

Fenster = `(608,455)-(736,591)` im 1280x960-Dump, Mittel-Luma
`0.299R+0.587G+0.114B`. Cel-Inhalt = Produktions- bzw. Kandidatenasset an der
DRAW-Position `hd=(x,y)` aus `run/hd_state.log` (`DRAW kostuem actor=17`, Cel aus
dem Log), komponiert und auf den deckenden Pixeln (Alpha==255) gemessen.
Vorher = `issue51f/dumps` (Produktion), nachher = `issue51j/dumps` (Kandidat 51i).
Alle sechs Dumps sind 1280x960 RGB (im Skript geprueft).

| F | Cel | hd=(x,y) | Fenster vorher | Fenster nachher | Fenster delta | Cel vorher | Cel nachher | Cel delta | Deckpixel | Alpha bitgleich |
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| 5 | 67 | (44,548) | 119,3289 | 92,7900 | -26,5389 | 138,4573 | 112,0572 | -26,4001 | 68091 | ja |
| 53 | 67 | (44,548) | 119,3289 | 92,7900 | -26,5389 | 138,4573 | 112,0572 | -26,4001 | 68091 | ja |
| 101 | 67 | (44,548) | 119,3289 | 92,7900 | -26,5389 | 138,4573 | 112,0572 | -26,4001 | 68091 | ja |
| 9 | 57 | (32,520) | 120,8813 | 93,2182 | -27,6632 | 136,4667 | 111,2008 | -25,2660 | 69897 | ja |
| 57 | 57 | (32,520) | 120,8813 | 93,2182 | -27,6632 | 136,4667 | 111,2008 | -25,2660 | 69897 | ja |
| 105 | 57 | (32,520) | 120,8813 | 93,2182 | -27,6632 | 136,4667 | 111,2008 | -25,2660 | 69897 | ja |

Kontrollwert: Die Cel-vorher-Werte reproduzieren BEFUND 51i (67: 138,457,
57: 136,467; Abweichung < 0,001 Luma). Der Alpha-Kanal von Produktion und
Kandidat ist fuer beide Cels bitgleich; die Aenderung betrifft nur RGB.
Es gibt keine Abweichung von der vorgegebenen Orchestrator-Tabelle.

## 2. Urteil (Engine-Messung)

Der +26-Luma-Aufheller der Cels 67/57 ist im Engine-Bild weg: die Fenster-Luma
faellt von 119,33/120,88 auf 92,79/93,22 und liegt damit praktisch auf dem
Hintergrund von 93,83 aus dem Cel-19-Frame (F=6); Alpha bleibt unveraendert.
Das ist eine Messung an den Engine-Dumps, kein Sichturteil. Es wurde kein
Produktionspack getauscht; `hd/` ist unveraendert.

## 3. Provenienz

Aus `reports/konform/issue51j/run/run.log`:

```
WARNING: ScummEngine: HD path from game-dir sibling: /opt/data/worktrees/comi-c/.variants/hd51jtest-run/hd!
WARNING: HDAssetManager: HD mode ENABLED at /opt/data/worktrees/comi-c/.variants/hd51jtest-run/hd!
```

Der Testpack-Link zeigt auf `.variants/hd51jtest`, die beiden Kandidaten-Symlinks
im Testpack auf die Assets aus 51i:

```
$ readlink -f .variants/hd51jtest-run/hd
/opt/data/worktrees/comi-c/.variants/hd51jtest

$ for c in 67 57; do readlink -f .variants/hd51jtest/costumes/LFLF_0013_AKOS_0063_aframe_$c.png; done
/opt/data/worktrees/comi-c/reports/konform/issue51i/kandidat/LFLF_0013_AKOS_0063_aframe_67.png
/opt/data/worktrees/comi-c/reports/konform/issue51i/kandidat/LFLF_0013_AKOS_0063_aframe_57.png
```

Das Produktionspack ist unberuehrt:

```
$ git status --short hd/
(leer)

$ ls -l hd/costumes/LFLF_0013_AKOS_0063_aframe_67.png
-rwxrwx--- 2 hermes hermes 1599709 Jun 30 17:13 hd/costumes/LFLF_0013_AKOS_0063_aframe_67.png

$ find reports/konform/issue51j/dumps -name 'h*.ppm' | wc -l
120
```

Die 338 MB `dumps/` und `run/` sind Rohdaten und bleiben ungetrackt.
