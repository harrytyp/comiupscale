# Befund #25c: HD_AUTO_SHOTS-Vorlage am Fensteranfang

## Auftrag

Die 8-Bit-Vorlage von `HD_AUTO_SHOTS` lag bisher ab Pufferzeile/-spalte 0. In hohen Raeumen
(z. B. Raum 77, Puffer 640x987) ist das die Raumkante, nicht der Fensteranfang. Die Vorlage
stand deshalb still, waehrend Kamera und HD-Komposition fuhren; der gemessene `dy`-Drift war
ein Messfehler der Vorlage. Nur dieser Debug-Pfad wurde geaendert, Renderpfad, Komposition und
Assets blieben unangetastet.

## Aenderung

`scummvm/fork/engines/scumm/gfx.cpp:4992-5003` (vorher `gfx.cpp:4989-4996`):

- Fensteranfang wie in der Komposition: `refLeft = hdWindowLeft()`,
  `refTop = (_roomHeight > _screenHeight) ? CLIP(_screenTop, 0, _roomHeight - _screenHeight) : 0`.
- Groessen analog: `MIN(_screenWidth, vs->w - refLeft)`, `MIN(_screenHeight, vs->h - refTop)`.
- Gelesen wird `vs->getBasePtr(refLeft, refTop)` statt `vs->getBasePtr(0, 0)`.
- Der Pfad `HD_DUMP_SEQ` (`gfx.cpp:5123-5131`) war bereits korrekt und blieb unveraendert.

Commit: `76a0404f fix(#25c): HD_AUTO_SHOTS-Vorlage am Fensteranfang statt (0,0) lesen`.

## Build

`bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-c/scummvm/fork/build-x11`

- rc=0
- Binary: `scummvm/fork/build-x11/scummvm`, Zeitstempel `2026-12-04 16:52:26.251067774 +0000`,
  Groesse 67752544 Byte.
- Log: `reports/konform/issue25c/build.log`.

## Messung Raum 77

Lauf: `DISPLAY=:99`, `HD_SCROLL_TEST=1 HD_AUTO_SHOTS=1`, ein scummvm-Prozess,
`boot-param=77`, Timeout 25 s. Der Lauf endet zeitbedingt mit rc=124, das ist der vorgesehene
Abbruch; es entstanden 65 Paare.

- Log: `reports/konform/issue25c/lauf_77b.log`
- Bilder: `reports/konform/issue25b/room77b/hd_scan`, `.../hd_refscan`
- Neue CSV: `reports/konform/issue25b/room77b/messung.csv` (alte `room77/messung.csv` bleibt
  unveraendert).

### Vorher (alte Vorlage ab (0,0))

`reports/konform/issue25b/room77/messung.csv`:

| raum | paare | dy_abs_max | dx_abs_max | drift_y | dy_erst | dy_letzt | guete_mit |
|------|-------|-----------|-----------|---------|---------|----------|-----------|
| 77   | 65    | 232       | 0         | 232     | 0       | 232      | 4.44      |

Referenzbilder byte-identisch:

```
df337415412643a251682d63b61b7e76  r036_raum77_cam320.ppm
df337415412643a251682d63b61b7e76  r064_raum77_cam320.ppm
```

### Nachher (Vorlage ab Fensteranfang)

`reports/konform/issue25b/room77b/messung.csv`:

| raum | paare | dy_abs_max | dx_abs_max | drift_y | dy_erst | dy_letzt | guete_mit |
|------|-------|-----------|-----------|---------|---------|----------|-----------|
| 77b  | 65    | 0         | 0         | 0       | 0       | 0        | 4.40      |

Verlauf `dy` je Paar: alle 65 Werte `0` (siehe `reports/konform/issue25c/messung_77b.txt`).

Referenzbilder jetzt verschieden (die Vorlage wandert mit der Kamera):

```
23f908e5d32542ce47ccfcbdf0e73c45  r036_raum77_cam320.ppm
fda89afb11c5d54fbba0b0169e8c8624  r064_raum77_cam320.ppm
```

## Ergebnis

Die Vorlage folgt jetzt dem Fenster: `|dy|max = 0`, `drift_y = 0` ueber 65 Paare (vorher
`|dy|max = 232`, `drift_y = 232`). Die Referenzbilder `r036`/`r064` waren vorher gleich und sind
nachher verschieden, belegen also die Bewegung der Vorlage. Der frueher gemeldete `dy`-Drift war
demnach ein Messfehler der Vorlage, kein Fehler der HD-Ebene. Keine weitere Deutung ohne Messung.
