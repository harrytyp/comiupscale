# BEFUND 31inv0sicht – Schiffsansicht Raum 41 mit geschlossenem Inventar

**Ergebnis:** In Raum 41 (Schiffskampf 2, `0041_shipcom2`) zeigt ein Sichtpaar mit
geschlossenem Inventar (`harness/start_room_inv0.sh 41`, Frame F60) genau **eine**
grosse Schiffflaeche je Bild an derselben Box: HD 1 gegen 8-Bit 1 (**1/1**). Die im
Issue beschriebene zweite Schiffflaeche ist damit auch in Raum 41 mit `invActive=0`
**nicht reproduzierbar** – wie schon in Raum 40 (`BEFUND_31sicht3.md`). Kein Code
geaendert, kein neuer `getenv`-Schalter, kein Push/Merge.

Branch `c31-inv0sicht` von `origin/main@343484f7` (per `git fetch` selbst
nachgezogen), Lane-Binary `scummvm/fork/build-x11/scummvm`.

## 1. Vorher-Zahlen (uebernommen, nicht neu gesucht)

| Quelle | Lauf / Bild | Schiff | Rest |
|---|---|---|---|
| `BEFUND_31.md` Abschnitt 6 (`:170-187`) | Raum 41, Log `before_room41` (400 Frames) | **offen**: „braucht einen eigenen Vorher/Nachher-Beleg mit Bildvergleich”; Behauptung „nicht mehr doppelt” zurueckgezogen | 400 `DRAW objekt`-Zeilen (1 je Frame), 14 `BLAST_DUMP`-Stichproben (F=0,30,…,390), je 1 Eintrag |
| `BEFUND_31sicht3.md` (`:47-54`) | Raum 40, Paar h00000/r00000, korr. 0,863 | **1 gegen 1**: HD `area=32.182 px`, Box `(562,274)-(719,593)`; 8-Bit `area=32.044 px`, Box `(562,274)-(720,593)` | oben rechts Box `x=922..1229, y=0..479`: max. Diff. 12, 0 Pixel >40; zweiter kleiner Vordergrund (112x82) in beiden identisch |
| `BEFUND_inv0.md` Abschnitte 3–4 | Raum 41 inv0, Paar h064/r064 (cam398) | **keine Schiffflaechen-Zahl** (nur korr./Diff.) – genau diese Luecke schliesst dieser Lauf | nur `invActive=0`, 40 Frames; korr. 0,974, `abweichung_pixel=13974` |
| `BEFUND_31.md` Abschnitt 2 (`:49-58`) | Issue-Fenster **Bildschirm** `x=560..640, y=40..160` = h `x=1120..1280, y=80..320` | – | Fensterdefinition fuer die Messung unten |

## 2. Lauf (Kriterium: nur `invActive=0`, >= 20 Frames, nicht schwarz)

```
bash harness/start_room_inv0.sh 41
--- Raum 41: rc=124 (124 = timeout wie im Vergleichslauf) ---
  invActive: invActive=0
  Raum (letzte Meldung): room=41 hdRoom=41
  Frames Raum 41: 21
INV0_OK raum=41 frames=21
```

- `grep -oE 'invActive=[0-9]' _measure_archive/inv0/raum41/hd_state.log | sort -u`
  = nur `invActive=0` (Kriterium im Skript `harness/start_room_inv0.sh:43`).
- 21 Frames Raum 41 (`s044..s064_raum41_cam320.ppm` in `hd_scan`, Gegenstuecke
  `r044..r064` in `hd_refscan`; geschrieben in `gfx.cpp:6151` bzw. `:6166`).
  Der Sprung erfolgt bei Frame 44 (`scumm.cpp:3366-3378` `HD_LOAD_SLOT=16`,
  `:3383-3401` `HD_JUMP_ROOM` per `startScene`, `:3399-3400` `HD_HIDE_UI`).
- `grep -c 'DRAW objekt' _measure_archive/inv0/raum41/hd_state.log` = **0**
  (dieser AUTO_SHOTS-Log fuehrt keine `DRAW objekt`-Zeilen; die 400 aus
  Abschnitt 1 stammen aus dem `HD_DUMP_SEQ`-Log von `BEFUND_31.md`).
- Genau eine `BLAST_DUMP`-Zeile: `F=60 BLAST_DUMP[0] obj=837 mode=0 pos=(8,639) img=8`
  (Stichprobe alle 30 Frames wie in `BEFUND_31.md`); je Frame genau ein
  `INV-BLAST obj=837`-Eintrag (F44–F64). Kein zweiter Blast-Eintrag.
- Gewaehltes Paar: **h060/r060** (Shot 60 = Frame F60, `hdgeom` im Log:
  `scale=4 camX=0 camY=1020 xstart=0`, Raum 1200x1200, Hintergrund
  `0041_shipcom2.png` 4800x4800). Alle 21 Paare korrelieren 0,974–0,978.
- Bild nicht schwarz: 99,97 % der h-Pixel >10 (Mittel RGB 37,2/49,4/115,2).

## 3. Messung (Frame h060/r060, gleicher Frame, h = 2x Bildschirm)

Nachrechnen (Muster `build_sicht31_inv0.py` + `measure31.py`):

```
/opt/data/local/comi-hd-repo/venv/bin/python \
  reports/sicht/31/build_sicht31_inv0schiff.py
```

| Messwert | Wert |
|---|---|
| Korrelation (h gegen r, r per NEAREST 2x) | **0,9749** (>= 0,9) |
| Pixel RGB-Summe >25, ganzes Bild | **11.806** von 1.228.800 (0,961 %); >40: 8.411 (0,684 %); Mittel 7,57 |
| Issue-Fenster h `x=1120..1280, y=80..320` | >25: **0** von 38.400, max. 16, Mittel 6,40 |
| Oben rechts h `x=922..1279, y=0..479` (Raum-40-Box) | max. 16, >40: **0**, Vordergrund HD 0 px / 8-Bit 0 px |
| **Schiff HD** (Vordergrund >60 gegen `0041_shipcom2`, >2000 px) | **area=32.251, Box `(58,273)-(215,593)`, 158x321** |
| **Schiff 8-Bit** (Vordergrund >60 gegen `0041_bg`, >500 r-Px = >2000 h-Px) | **area=7.909, Box_r `(29,137)-(107,296)`, 79x160** = h-Box `(58,274)-(215,593)` |
| **Schiffflaechen >2000 px** | **HD 1 gegen 8-Bit 1 an gleicher Box = 1/1** |

Zweite Vordergrundflaeche >2000 px je Bild ist in beiden Fassungen dieselbe
Figur (Ego, nicht das Schiff): HD `area=3.949`, Box `(40,796)-(125,913)`;
8-Bit `area=972`, Box_r `(20,399)-(62,456)` = h `(40,798)-(125,913)`.
Groesste Differenz-Zusammenhaenge (>40, >=200 px) liegen innerhalb der
Schiffbox (Kanten/Upscale, z. B. 1.815 px Box `(101,481)-(210,593)`) oder auf
dem Mauszeiger (810 px Box `(194,94)-(225,131)`); oben rechts kein Eintrag.

## 4. Vorher/Nachher

| | Vorher (Abschnitt 1) | Nachher (dieser Lauf) |
|---|---|---|
| Raum-41-Schiffszahl mit `invActive=0` | offen (kein Bildvergleich) | **1 gegen 1**, gleiche Box (s. o.) |
| Raum-40-Schiffszahl (Vergleich) | 1 gegen 1, HD 32.182 / 8-Bit 32.044 px | unveraendert (Raum 40 hier nicht neu aufgenommen) |
| Issue-Fenster >25 | Raum 25 (Banjo), `BEFUND_31.md` Abs. 2 | Raum 41: **0** (max. 16) |
| Log Raum 41 | 400 `DRAW objekt`, 14 Blast-Stichproben | 0 `DRAW objekt`, 1 Blast-Stichprobe (F60, obj=837) – anderes Aufnahmeverfahren (`HD_AUTO_SHOTS` statt `HD_DUMP_SEQ`) |

Da das Ergebnis **1/1** ist, greift Schritt 4 des Auftrags nicht: keine Zeile
hinter einem bestehenden Schalter geaendert, kein Umbau, keine Rueckfrage.
Raum 25/Banjo ist nicht Gegenstand (liegt bei Kolja,
`decisions/pending/comi-raum25-eintritt.md`).

## 5. Regression und Grenzen

- `python3 /opt/data/projects/comi-hd/harness/regress.py /opt/data/projects/comi-hd/harness/baseline.json`
  (Haupt-Repo gegen Lane-`reports/sicht`): Exit 0, „33 Baseline, 38 jetzt,
  5 neu (19, 30, 65, 66, 67), keine Regression“ – wie in `BEFUND_inv0.md`.
- `grep -o getenv scummvm/fork/engines/scumm/gfx.cpp | wc -l` = **21** vorher
  und nachher; kein Code-Diff (nur Harness-Messung, Sichtpaar, Befund).
  `docs/RENDER-RULES.md` eingehalten (Regel 1/2 nicht beruehrt, nichts neu
  erfunden); `hd/`-Assets, Produktionspack, `config/object_map.json`,
  `state.json`, generierte Codepfade unangetastet.
- Grenze: ein Frame (F60) eines Laufs; Ego-Start/Kamera (`cam320`, `xstart=0`)
  weicht vom inv0-Lauf in `BEFUND_inv0.md` (`cam398`, `xstart=78`) ab – beide
  Laeufe sind `invActive=0` und zeigen dasselbe Schiff; alle 21 Paare dieses
  Laufs haben Korrelation >= 0,974 und 0 Pixel >25 im Issue-Fenster.
- Alte Paare in `reports/sicht/31/` (Raum 40 und inv0/cam398) unveraendert;
  `messung.txt` nur um den `inv0schiff`-Abschnitt ergaenzt, nichts geloescht.
  Vorheriger inv0-Lauf vor dem Neustart nach
  `_measure_archive/inv0/backup-vor-c31inv0sicht/` gesichert.

## 6. Dateien

```
reports/sicht/31/inv0schiff/h060.ppm, r060.ppm   Dumps F60 (Kopie aus hd_scan/hd_refscan)
reports/sicht/31/inv0schiff/hd.png, 8bit.png, diff.png
reports/sicht/31/inv0schiff/messung.txt          alle Zahlen oben
reports/sicht/31/build_sicht31_inv0schiff.py     Mess-/Builder-Muster
reports/sicht/31/messung.txt                     um inv0schiff-Abschnitt ergaenzt
reports/sicht/31/meta.json                       inv0schiff-Paar + Finding angehaengt
reports/sicht/31/index.html                      per autopilot/sicht_html.py gebaut
_measure_archive/inv0/raum41/pair60_cam320/      Logs + Paar-Kopie (lokal, wie BEFUND_inv0)
reports/konform/BEFUND_31inv0sicht.md            dieser Befund
```
