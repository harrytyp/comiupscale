# Befund #47y – Wird die zweite Cabana im neuen Melder-Savegame doppelt gezeichnet?

Stand 2026-12-06, Lane `comi-c`, Branch `fix/lane-c47y`, Basis `origin/main` =
`6544f6f6`. Reine Messung, kein Fix, kein Eingriff in Zeichenweg oder Assets.

Arbeitsstand: Geruest. Zahlen aus `.agent-runs/new47b/hd/hd_state.log` und
`.agent-runs/new47b/ScummVM.Status.Window.double.cabana.txt` (beide nicht
committet). Nachrechnen mit dem Skript unten.

## Kurzantwort (vorlaeufig, wird nach dem Bildlauf bestaetigt)

Die beiden in der Konsole genannten Kostueme 0129/0130 werden **je Frame
genau einmal** gezeichnet; keine Zeile derselben Cel desselben Aktors steht
doppelt in einem Frame, sobald man das Log sitzungsbewusst auswertet. Es sind
zwei **verschiedene Aktoren** (47 = Kostuem 0129, 46 = Kostuem 0130) an
nahezu derselben Weltposition (`x≈2640`, `y≈868`); ihre HD-Bilder sind
**reine schwarze Alpha-Silhouetten** (R/G/B = 0), also Schattenkostueme, keine
Huetten. Die `off-screen`-Warnung entsteht, weil `blitW` am rechten Rand
negativ abgeschnitten wird (`pos x=2644 > hdW=2560`), das Kostuem liegt dann
komplett rechts ausserhalb und wird **gar nicht** gezeichnet.

## 1. Semantik der Spurzeilen (`gfx.cpp`)

- `costume HIT` steht in `scummvm/fork/engines/scumm/gfx.cpp:4342` im
  Eintrags-Loop von Step 2.6, wird also **einmal je gezeichnetem HD-Kostuem-
  Eintrag** ausgegeben (Komplettfigur oder je Glied), und nur wenn
  `_hdFrameCount % 30 == 0` (`gfx.cpp:4341`). Sie betrifft nur die HD-Ebene.
- `off-screen` steht in `gfx.cpp:4322` und feuert nur, wenn nach dem
  Rand-Clipping `blitW <= 0 || blitH <= 0` ist (`gfx.cpp:4321`). Die
  `blit`-Breite wird in `gfx.cpp:4318` als
  `MIN(blitW - srcOffX, hdW - blitX)` berechnet; liegt der Anker `hdCX` rechts
  von `hdW`, wird `hdW - blitX` negativ. Eine negative `blit`-Breite heisst
  also **ganz ausserhalb des Fensters, kein Draw** – nicht „doppelt“ und kein
  zweiter Zeichenaufruf.
- Beide Zeilen sind reine Diagnose (`hdPrintf`/`warning`) und aendern die
  Zahl der Draws nicht.

## 2. Zaehlung im Melder-Log

Skript: `reports/konform/issue47/y/analysiere_47y.py`.

```
python3 reports/konform/issue47/y/analysiere_47y.py .agent-runs/new47b/hd/hd_state.log
```

Beide Kostueme zusammen (Aktor 46 = 0130, Aktor 47 = 0129):

| Groesse | Wert |
|---|---:|
| erkannte Sitzungen (F-Rueckspruenge) | 230 |
| Sitzungen mit Cabana-Kostuemen | 47 |
| sitzungsbewusste `(Sitzung,Frame,Aktor)`-Paare | 1802 |
| davon mit >1 HIT-Zeile | **0** |
| gleiche Cel, verschiedene Position | 0 |
| gleiche Cel, gleiche Position | 0 |
| verschiedene F-Nummern global (ohne Sitzung) | 337 |
| daraus `(F,Aktor)`-Paare | 674 |
| `(F,Aktor)`-Paare mit >1 Zeile ohne Sitzungstrennung | **480** |

Die Orchestrator-Zahlen `1802 Zeilen / 337 Frames / 480 von 674` sind damit
erklaert: `F` beginnt bei jedem der 230 Prozesslaeufe neu bei 0. Zaehlt man nur
die F-Nummer, fallen Laeufe zusammen und dieselbe Zeile erscheint scheinbar
mehrfach. Sitzungsbewusst bleibt pro Frame und Aktor **genau eine** Zeile.
Zeilenzaehlen beweist hier also nichts, wie im Auftrag vermutet.

## 3. Was die Kostueme sind

- Die HD-Bilder `hd/costumes/LFLF_0022_AKOS_0129_aframe_*.png` (31 Frames)
  und `..._0130_aframe_*.png` (10 Frames) sind **vollstaendig schwarz**
  (alle sichtbaren Pixel RGB = 0, nur Alpha variiert) – Schattenmasken.
- In Raum 22 liegen beide an derselben Weltstelle
  (`absHD x = xstart*4 + hdCX ≈ 404*4 + 1024 = 2640`, `y ≈ 860..868`) und
  werden gleichzeitig eingeblendet; es sind zwei eigene Aktoren, nicht ein
  Aktor mit zwei Aufrufen.

## 4. Vorlaeufige Einordnung der Warnung

Melder-Konsole (`ScummVM.Status.Window.double.cabana.txt`):
`costume 0129 frame 14 off-screen (pos=2644,864 ... blit=-84x20)` und
`costume 0130 frame 18 off-screen (pos=2640,860 ... blit=-80x24)`. Beide
`pos.x > hdW=2560`; die negative `blit`-Breite zeigt, dass die Schattenflaeche
am rechten Fensterrand vollstaendig abgeschnitten ist. Das ist die bekannte
Clipping-Warnung aus `gfx.cpp:4321`, kein zweiter Draw.

## Rohdaten

- Zaehlskript: `reports/konform/issue47/y/analysiere_47y.py`
- Zaehlung: `reports/konform/issue47/y/zaehlung_47y.txt`
- Laufskripte: `reports/konform/issue47/y/run_dump.sh`,
  `reports/konform/issue47/y/run_room22.sh`
