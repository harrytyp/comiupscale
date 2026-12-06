# Befund #47y – Wird die zweite Cabana im neuen Melder-Savegame doppelt gezeichnet?

Stand 2026-12-06, Lane `comi-c`, Branch `fix/lane-c47y`, Basis `origin/main` =
`6544f6f6`. Reine Messung, kein Fix, kein Eingriff in Zeichenweg oder Assets.

## Kurzantwort

**Antwortform 3: Nur einmal pro Ebene – es gibt keinen doppelten Cabana-Draw.**
Der HD-Zeichenweg zeichnet im Melder-Savegame `comi.s16` (Raum 26, „bchclub“)
**gar kein Cabana-Kostuem und kein Cabana-Raumobjekt**; die im Screenshot
sichtbaren Huetten sind fester Bestandteil des HD-Hintergrunds
`hd/backgrounds/0026_bchclub.png` (identisch zu `bg_0026.png`), der einmal
gezeichnet wird. Die beiden `off-screen`-Warnungen zu den Kostuemen 0129/0130
gehoeren zu **Raum 22** (schwarze Schattenmasken, am rechten Fensterrand
abgeschnitten) und sind **nicht** die Cabana aus dem Screenshot.

## 1. Welcher Moment ist der Screenshot?

Das angehaengte PNG „double cabana“ (2580x1929, Issue-Anhang
`f2afa3b9-1e2e-4a39-a9f0-852e4e6fda2a`, Download-URL im Skript
`match_screenshot.py`) wurde auf 2560x1920 gebracht und gegen alle
HD-Hintergruende gematcht (Grauwert, 1/8-Aufloesung, bester x-Offset):

```
14.681  0026_bchclub.png   x=0
14.681  bg_0026.png        x=0
46.649  0065_gestroom.png  x=0   (naechster anderer Raum, Abstand 31.97)
```

Nachrechnen: `cat reports/konform/issue47/y/screenshot_match.txt`. Der
Screenshot ist also **Raum 26 bei Kamerax=0**, exakt der Ladezustand von
`comi.s16` (`F=14 ROOM CHANGE: entering room 26`). Die Cabana-Warnungen der
Konsole stammen dagegen aus Raum 22, das der Melder in derselben Sitzung
vorher durchlaufen hat (Session 229, F≈23190–23370).

## 2. Semantik der Spurzeilen (`gfx.cpp`)

- `costume HIT` steht in `scummvm/fork/engines/scumm/gfx.cpp:4342` im
  Eintrags-Loop von Step 2.6: **einmal je gezeichnetem HD-Kostuem-Eintrag**
  (Komplettfigur oder je Glied), nur wenn `_hdFrameCount % 30 == 0`
  (`gfx.cpp:4341`). Betrifft nur die HD-Ebene.
- `off-screen` steht in `gfx.cpp:4322` und feuert nur, wenn nach dem
  Rand-Clipping `blitW <= 0 || blitH <= 0` (`gfx.cpp:4321`). `blitW` ist in
  `gfx.cpp:4318` `MIN(blitW - srcOffX, hdW - blitX)`; liegt `blitX = hdCX`
  rechts von `hdW`, wird `hdW - blitX` negativ. Eine negative `blit`-Breite
  heisst **ganz ausserhalb, kein Draw** – nicht „doppelt“.
- Beides sind reine Diagnosezeilen (`hdPrintf`/`warning`) und aendern die
  Zahl der Draws nicht.

## 3. Die Kostueme 0129/0130 im Melder-Log

Skript: `reports/konform/issue47/y/analysiere_47y.py` (sitzungsbewusst; `F`
springt bei jedem der 230 Prozesslaeufe auf 0 zurueck).

```
python3 reports/konform/issue47/y/analysiere_47y.py .agent-runs/new47b/hd/hd_state.log
```

| Groesse | Wert |
|---|---:|
| Sitzungen mit 0129/0130 | 47 von 230 |
| sitzungsbewusste `(Sitzung,Frame,Aktor)`-Paare | 1802 |
| davon mit >1 HIT-Zeile | **0** |
| gleiche Cel, verschiedene Position | 0 |
| verschiedene F-Nummern global (ohne Sitzung) | 337 |
| daraus `(F,Aktor)`-Paare | 674 |
| `(F,Aktor)`-Paare mit >1 Zeile ohne Sitzungstrennung | **480** |

Die Orchestrator-Zahlen `1802 / 337 / 480 von 674` sind damit erklaert: zaehlt
man nur die F-Nummer, fallen die 230 Laeufe zusammen und dieselbe Zeile
erscheint scheinbar mehrfach. Sitzungsbewusst steht pro Frame und Aktor
**genau eine** Zeile. Es sind zwei **verschiedene Aktoren** (47 = 0129,
46 = 0130) an derselben Weltstelle (`absHD x = xstart*4 + hdCX ≈ 2640`,
`y ≈ 860..868`); die `ACTORS`-Spur zeigt sie als zwei getrennte Slots mit
`dup=0`. Ihre HD-Bilder sind **vollstaendig schwarz** (RGB = 0, nur Alpha),
also Schattenmasken, keine Huetten.

Die Konsolenzeilen `pos=2644,864 blit=-84x20` (0129) und
`pos=2640,860 blit=-80x24` (0130) liegen mit `pos.x > hdW=2560` komplett
rechts ausserhalb des Fensters; die negative `blit`-Breite ist genau das
Clipping aus `gfx.cpp:4321`. Das ist die bekannte Randwarnung, kein zweiter
Draw.

## 4. Raum 26 mit `comi.s16`: kein Cabana-Draw

Lauf: `bash reports/konform/issue47/y/run_room26.sh`
(`HD_LOAD_SLOT=16`, `HD_TRACE_DRAW=1`, `HD_TRACE_ACTORS=1`,
`HD_CAPTURE_ROOM=26`, 26 HD-Bilder + 26 Referenzbilder).

Alle HD-Draws in Raum 26 (F=14..89, 76 Frames):

| Typ | Zeilen | Objekt |
|---|---:|---|
| Kostuem | 152 | `actor=1 costume=0002` (Guybrush, 2 Glieder/Frame) |
| Kostuem | 121 | `actor=2 costume=0154` (mehrgliedrig) |
| Raumobjekt | 76 | `obj=669` `tanning-oil-object` |
| Raumobjekt | 76 | `obj=678` `untouchable-tanning-oil-object` |

`obj=669` und `obj=678` sind zwei **verschiedene** Objekte (Oel-Flasche plus
nicht-anfassbare Kopie) an derselben Stelle; sie sind keine Cabana. Ein
Cabana-Kostuem oder ein Cabana-Raumobjekt kommt im gesamten Raum-26-Trace
**nicht** vor. Damit kann der Zeichenweg keine Cabana doppelt malen.

Der Raum-26-Hintergrund ist `hd/backgrounds/0026_bchclub.png`
(2560x1920, pixelidentisch zu `bg_0026.png`); die Huetten des Screenshots
stecken in diesem einen Hintergrundbild. Belege: `room26_befund.txt`,
`run_room26/hd_state.log`.

## 5. Einordnung / Grenzen

- Der Screenshot zeigt Raum 26; die Warnkostueme 0129/0130 sind
  Raum-22-Schatten. Eine Verbindung „Huhn-Fehler → doppelte Cabana“ laesst
  sich aus diesen Zeilen nicht belegen.
- Ob das Hintergrundbild `0026_bchclub.png` inhaltlich ein oder zwei Huetten
  enthalten soll, ist eine **Asset-/Inhaltsfrage**, keine Doppelzeichnung im
  Zeichenweg; ohne Asset-Tausch (hier nicht erlaubt) nicht entscheidbar.
- Die hellen Huettenflaechen rechts stimmen zwischen HD-Render und
  8-Bit-Referenz ueberein (Summe |RGB|, `h00000` vs `r00000`):
  rechts-oben mean 11.48, rechts-unten 10.44, global 16.51, dagegen
  Guybrush-Bereich 38.91 und Tanning-Oil 26.13. Der HD-Weg fuegt dort also
  nichts gegenueber der 8-Bit-Ebene hinzu (Nachrechnen:
  `python3 reports/konform/issue47/y/raum26_regiondiff.py`).
- Der 8-Bit-Pixelvergleich fuer Raum 26 liegt als `r*.ppm` vor (640x480,
  Kamerax=0); fuer Raum 22 war die Referenz wie in #47x beschnitten.

## Rohdaten / Nachrechnen

- Zaehlskript: `reports/konform/issue47/y/analysiere_47y.py`
- Zaehlung: `reports/konform/issue47/y/zaehlung_47y.txt`
- Screenshot-Match: `reports/konform/issue47/y/screenshot_match.txt`
  (`python3 match_screenshot.py`, Screenshot vorher per curl aus dem
  Issue-Anhang laden – URL steht im Skriptkopf)
- Raum-26-Trace-Zusammenfassung: `reports/konform/issue47/y/room26_befund.txt`
  (`bash zaehle_room26.sh` nach `run_room26.sh`)
- Regionsvergleich HD vs 8 Bit: `reports/konform/issue47/y/raum26_regiondiff.py`
- Laufskripte: `reports/konform/issue47/y/run_room26.sh`,
  `run_room22.sh`, `run_dump.sh`
- Melder-Belege (nicht committet): `.agent-runs/new47b/hd/hd_state.log`,
  `.agent-runs/new47b/comi/comi.s16`,
  `.agent-runs/new47b/ScummVM.Status.Window.double.cabana.txt`
