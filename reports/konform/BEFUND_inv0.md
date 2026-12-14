# BEFUND inv0 – Zielraum mit geschlossenem Inventar ab erstem Frame

**Ergebnis:** Raum 41 und Raum 58 lassen sich jetzt deterministisch so
starten, dass das Inventar ab dem ersten Frame des Zielraums geschlossen
ist: je Lauf (20 s, gleicher Aufruf wie `check_inventory_normal_start.sh`)
schreibt `hd_state.log` **ausschliesslich `invActive=0`** und der Lauf
schreibt **40 Frames** (Kriterium: ≥15). Ein Sichtpaar aus dem Raum-41-Lauf
liegt unter `reports/sicht/31/` (`inv0_8bit.png`, `inv0_hd.png`,
`inv0_diff.png`, Pixelzahl in `messung.txt` und `inv0_messung.txt`).
`harness/regress.py` Exit 0, `getenv`-Treffer in `gfx.cpp` unveraendert 21.
Kein Code angefasst, kein neuer Schalter, kein Push/Merge.

Branch `inv0-start` von `origin/main@6f7be0b0` (per `git fetch` selbst
nachgezogen), Lane-Binary `scummvm/fork/build-x11/scummvm`, Aufruf in einer
Zeile: `bash harness/start_room_inv0.sh <raum>`.

## 1. Vorher-Zahl (Fehler steht)

`check_inventory_normal_start.sh` (2×20 s, Haupt-Binary, Log in
`_measure_archive/inv0/vorher_check_inventory_normal_start.log`):

| Lauf | `invActive` (eindeutig) | Inventarobjekt 114 |
|---|---|---|
| Normal, kein Sprung | `invActive=0` | `CULL obj=114 fl=3 visible=0 invActive=0` |
| Sprung `--boot-param=40` | `invActive=0` | `CULL obj=114 fl=3 visible=71232 invActive=0` |

Die `invActive=0` des Sprunglaufs ist der bekannte Hack
`bootJumpNoUi = (_bootParam != 0)` (`gfx.cpp:3702`): das Log meldet 0,
waehrend die 8-Bit-Oberflaeche mit `visible=71232` offen ist (normal: 0).
Genau deshalb schrieb der `HD_DUMP_SEQ`-Weg fuer Raum 41 null Frames
(`BEFUND_31d.md:19,105-109`). Proben mit dem Lane-Binary (je 20 s,
`HD_AUTO_SHOTS=1`):

| Weg | `invActive` | Frames Zielraum |
|---|---|---|
| `--boot-param=41` | nur 0 (Hack, s. o.) | 99 |
| `HD_LOAD_SLOT=16` + `HD_JUMP_ROOM=41` (ohne `HD_HIDE_UI`) | 0 und **1** (2 Ereignisse) | 45 |
| `--boot-param=58` | nur 0 (Hack) | 93 |

## 2. Der Weg (Savegame-Start, alles Bestand)

`harness/start_room_inv0.sh` setzt nur vorhandene Mechanismen in
`scumm.cpp` (kein neuer `getenv`-Schalter, `gfx.cpp` unberuehrt):

- `HD_LOAD_SLOT=16` (`scumm.cpp:3366-3378`): Lane-Spielstand
  `reports/konform/issue61/raum9_run/saves/comi.s16` laden.
- `HD_JUMP_ROOM=<raum>` (`scumm.cpp:3383-3401`): Sprung per `startScene`
  (Raumskript laeuft wie im Spiel) statt `--boot-param` (Mitte des Raums,
  Skript laeuft nie, Oberflaeche bleibt an – Kommentar ebenda).
- `HD_HIDE_UI=1` (`scumm.cpp:3399-3400`, Bestand): setzt nach dem Sprung
  `_userPut=0`, also genau das `SO_USERPUT_OFF`, das das Eingangsskript
  beim Normalweg setzt und das der Sprung auslaesst.

Aufnahme wie im Vergleichslauf: `HD_AUTO_SHOTS=1`, `timeout 20`. Das
Skript prueft selbst: nur `invActive=0`, letzter Raum = Zielraum, ≥15
neue Frames des Zielraums (Marker-Mtime in `hd_scan`); sonst Exit 1.

## 3. Nachher-Zahlen (Kriterium 1)

| Lauf | Aufruf | `grep -oE 'invActive=[0-9]' hd_state.log \| sort -u` | Frames Zielraum | letzter Raum |
|---|---|---|---:|---|
| Raum 41 | `bash harness/start_room_inv0.sh 41` | `invActive=0` | **40** | `room=41 hdRoom=41` |
| Raum 58 | `bash harness/start_room_inv0.sh 58` | `invActive=0` | **40** | `room=58 hdRoom=58` |

Erster Raum-41-Frame ist Auto-Shot `s044` (Sprung bei Bild 45,
`scumm.cpp:3383`): kein Zielraum-Frame vor dem geschlossenen Zustand.
Logs: `_measure_archive/inv0/raum41/hd_state.log`,
`_measure_archive/inv0/raum58/hd_state.log`.

## 4. Sichtpaar Raum 41 (Kriterium 2)

Paar `h064.ppm`/`r064.ppm` (gleicher Frame, cam398) aus dem inv0-Lauf;
Quelle in `_measure_archive/inv0/raum41/pair/`, Builder
`reports/sicht/31/build_sicht31_inv0.py` (Verfahren wie `build_sicht28.py`),
`index.html` per `autopilot/sicht_html.py` neu gebaut (nicht von Hand):

| Messwert | Wert |
|---|---|
| Korrelation | 0.974 |
| `abweichung_pixel` (diff >25, volle Aufloesung) | **13974** |
| `diff_share` | 0.012950 |
| `mittel_diff` | 7.78 |

Gesichtete Bilder (`inv0_hd.png`/`inv0_8bit.png`): Schiff auf See ohne
Inventarbrett und ohne Bedienleiste in beiden Fassungen; einziger
HD-only-Anteil ist der Mauszeiger oben links. Das aeltere Raum-40-Paar in
`reports/sicht/31/` bleibt unveraendert (inv0-Dateien sind Zusatz,
`messung.txt` um den inv0-Abschnitt ergaenzt, nichts geloescht).

## 5. Regression und Grenzen (Kriterium 3)

- `python3 /opt/data/projects/comi-hd/harness/regress.py /opt/data/projects/comi-hd/harness/baseline.json`
  (Skript liegt im Haupt-Repo, dortige Baseline; Aufruf aus der Lane gegen
  deren `reports/sicht`): Exit 0, „33 Baseline, 38 jetzt, 5 neu
  (19, 30, 65, 66, 67), keine Regression“.
- `grep -o getenv scummvm/fork/engines/scumm/gfx.cpp | wc -l` = **21**
  vorher und nachher; an `gfx.cpp`/Zeichenweg, `hd/`, Produktionspack,
  `config/object_map.json`, `state.json` und generierten Codepfaden wurde
  nichts geaendert (kein Code-Diff, nur Harness-Skript, Befund, Sichtpaar).
- Offen bleibt der eigentliche #31-Befund selbst (doppelter Sprite,
  Raum 25/58): dieser Auftrag liefert nur den Aufnahmeweg mit `inv=0`;
  ein Fix an #31 war ausdruecklich nicht Teil des Auftrags.
- Der Weg setzt den vorhandenen Lane-Spielstand Slot 16 und das vorhandene
  `HD_HIDE_UI` voraus; beides ist Bestand auf `origin/main`, kein neuer
  Schalter wurde eingefuehrt oder umbenannt.

## 6. Dateien

```
harness/start_room_inv0.sh          der Einzeiler-Aufruf (41/58 belegt)
reports/sicht/31/inv0_8bit.png      Sichtpaar Raum 41 (inv0), aus h064/r064
reports/sicht/31/inv0_hd.png
reports/sicht/31/inv0_diff.png
reports/sicht/31/inv0_messung.txt   Pixelzahl 13974, Korrelation 0.974
reports/sicht/31/build_sicht31_inv0.py
reports/sicht/31/messung.txt        um inv0-Abschnitt ergaenzt (alt bleibt)
reports/sicht/31/meta.json          inv0-Paar + Nachtrag eingetragen
reports/sicht/31/index.html         per autopilot/sicht_html.py gebaut
_measure_archive/inv0/              Vorher-Log, Proben, Laeufe 41/58, Paar-Quelle
reports/konform/BEFUND_inv0.md      dieser Befund
```
