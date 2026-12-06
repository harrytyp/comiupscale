# Befund Issue #54 – Raumobjekte verschwinden beim Oeffnen des Inventars

Lane C, Branch `fix/lane-c54a`, Basis `origin/main` = `343f6083`.
Auftrag: Urteil je genanntem Objekt (Raum 14 Plaque, Raum 26 Oel, Raum 22 Fass):
verschwindet es beim Inventaroeffnen auch im 8-Bit-Original (Vorlagenverhalten)
oder nur im HD-Komposit (Engine-Fehler)? Dazu Sichtseite `reports/sicht/54/`.

## Urteil

**In allen drei Faellen Verdeckung durch das Inventarbrett in HD *und* 8 Bit,
kein HD-only-Verlust, kein Objektzustandsverlust.** Das geoeffnete Brett liegt
in beiden Ebenen vor dem jeweiligen Raumobjekt; der Objektzustand bleibt
`where=1`. Damit ist #54 in den genannten Faellen Vorlagenverhalten, kein
Engine-Fehler. Es wurde kein Code geaendert.

## Ausgangslage (aus dem Auftrag, nicht neu gemessen)

- #53af (seit 14:29 auf main): Raum 14, Plaque `fortbase-elaine-plaque`
  (HD-Objekt 383) wird beim Oeffnen auch im 8-Bit-Bild zu 93,7 % ersetzt
  (`same=6,3 % chg=93,7 % mean_abs=83,49`). Rohdaten im Lane-Baum:
  `reports/konform/issue53/af/before/dumps/r00069.ppm` (geschlossen),
  `r00084.ppm` (offen), `h00084.ppm` (HD, offen), Kamera `sdX=262`.
- #47i (seit 14:32 auf main): Raum 26 = `bchclub`, Kamera x=0. Savegame-Slot 16
  unter `reports/konform/issue47i/saves/comi.s16` laedt direkt in Raum 26.
  Beleg: `reports/konform/issue47i/zaehlung_room26.csv`, `BEFUND_47i.md`.
- 8-Bit-Vorlage und HD-Komposit sind in den Huettenflaechen praktisch gleich
  (`reports/konform/issue47i/pixel_region_47i.txt`).

## Raum 14 – Plaque, ohne neuen Spielstart

Aus den vorhandenen #53af-Dumps, Rechteck `(512,376)` `48x40`, Kamera
`sdX=262 sdTop=0`:

| Ebene | Vergleich | mean_abs | pct>40 |
|---|---|---:|---:|
| HD | h00069 (zu) vs h00084 (offen) | 85,32 | 97,07 % |
| HD | h00084 (offen) vs `bg_0014.png` | 88,57 | 100,00 % |
| 8 Bit | r00069 (zu) vs r00084 (offen) | 83,49 | 93,70 % |

HD `7680` px: `2832` Objektpixel vor-vs-Bg>40, davon `2612` offen-vs-vor>40, `0`
davon nach noch Bg. 8 Bit `1920` px: `1799` Pixel offen-vs-vor>40. Mittlere RGB
HD vor `(114,7,139,2,125,0)` -> offen `(113,6,58,4,19,7)`; 8 Bit vor
`(113,5,140,5,134,0)` -> offen `(114,5,62,7,24,8)`. Also Brettfarbe in beiden
Ebenen, 8-Bit-Zahl identisch zur Ausgangslage (93,70 % / 83,49).

## Raum 26 – Oel, eigener Lauf

`run_54a.sh`: ein ScummVM, `--savepath reports/konform/issue54/saves`
(Kopie von Slot 16), `HD_LOAD_SLOT=16`, FIFO `key i`, Dumps nach
`reports/konform/issue54/run26/`. Slot 16 laedt direkt Raum 26; Inventar war
zunaechst geschlossen. Offen: Frame 154 (`h00051`/`r00051`), geschlossen:
Frame 118 (`h00039`/`r00039`), Kamera `sdX=0 sdTop=0`.

Objekt `obj=669 tanning-oil-object` und die deckungsgleiche Kopie `obj=678`
haben `pos=(272,184) sz=(24x40)`; Rechteck HD `3840` px (`48x80`), 8 Bit `960`
px (`24x40`). Beide IDs liefern dieselben Zahlen:

| Ebene | Vergleich | mean_abs | pct>40 |
|---|---|---:|---:|
| HD | vor vs offen | 55,52 | 88,36 % |
| HD | offen vs `bg_0026.png` | 51,43 | 87,50 % |
| 8 Bit | vor vs offen | 53,11 | 88,02 % |
| 8 Bit | offen vs `hd_clean_room26.ppm` | 53,11 | 88,02 % |

Brettfarbe im Rechteck HD `40,9 %` -> `94,6 %`, 8 Bit `44,6 %` -> `94,7 %`.
HD-Spur: `DRAW raumobj obj=669` bis F=121, `SKIP obj=669 verdeckt
(Treffer 15 von 54)` F=122..156, danach wieder `DRAW`. Objektzustand bei F=104
und F=146 `where=1 untouch=1`. Mittlere RGB HD vor `(131,1,98,2,72,9)` -> offen
`(132,1,64,5,40,5)`; 8 Bit vor `(127,0,96,1,75,2)` -> offen
`(133,7,65,6,40,4)`.

## Raum 22 – Fass, gleicher Lauf ohne neues Savegame

Im selben Lauf nach Schliessen des Inventars per FIFO `room 22` gewechselt
(kein neues Savegame). Objekt `obj=587 clring-a-keg-gone`,
`pos=(472,176) sz=(160x96)`, Kamera `sdX=0 sdTop=0`. Geschlossen Frame 238
(`h00079`/`r00079`), offen Frame 274 (`h00091`/`r00091`); Rechteck HD `61440`
px, 8 Bit `15360` px.

| Ebene | Vergleich | mean_abs | pct>40 |
|---|---|---:|---:|
| HD | vor vs offen | 69,29 | 86,53 % |
| HD | offen vs `bg_0022.png` | 82,40 | 88,69 % |
| 8 Bit | vor vs offen | 65,82 | 85,35 % |
| 8 Bit | offen vs `hd_clean_room22.ppm` | 65,82 | 85,35 % |

Brettfarbe HD `14,1 %` -> `84,3 %`, 8 Bit `11,5 %` -> `84,7 %`. HD-Spur: `DRAW
raumobj obj=587` bis F=239, ab F=240 `SKIP obj=587 verdeckt (Treffer 93 von
681)`. Objektzustand bei F=223 und F=265 `where=1 untouch=1`.

## Zaehlbefehl

```bash
# Raum 14 aus vorhandenen #53af-Dumps (ohne Spielstart)
cd /opt/data/worktrees/comi-c/reports/konform/issue54
/opt/data/local/comi-hd-repo/venv/bin/python run_14a_analyse.py
#   -> analysis_14a.txt

# Raum 26 + 22, eigener Lauf (Xvfb :99, kein zweites ScummVM)
bash /opt/data/worktrees/comi-c/reports/konform/issue54/run_54a.sh
/opt/data/local/comi-hd-repo/venv/bin/python run_54a_analyse.py
#   -> analysis_54a.txt
```

Die Zahlen oben stehen in `analysis_14a.txt` und `analysis_54a.txt`; die
Rohbilder in `reports/konform/issue53/af/before/dumps/` bzw.
`reports/konform/issue54/run26/dumps/` (`cam.txt`, `frames.txt`, `h*.ppm`,
`r*.ppm`).

## Sichtseite

`reports/sicht/54/` aus dem eigenen Lauf: `8bit.png`/`hd.png` = Raum 26 mit
**offenem** Inventar (Frame 154), `8bit_zu.png`/`hd_zu.png` = gleicher Lauf
geschlossen (Frame 118), `diff.png` = HD vs 8 Bit, beide offen (2x verstaerkt).
Die 8-Bit-Bilder sind zur Anzeige auf 1280x960 skaliert. `meta.json` und
`index.html` wurden erzeugt mit:

```bash
/opt/data/local/comi-hd-repo/venv/bin/python /opt/data/projects/comi-hd/autopilot/sicht_html.py reports/sicht/54
```

## Grenzen

- Nur die drei genannten Objekte (Plaque, Oel 669/678, Fass 587), je ein
  Zustandspaar; keine systematische Suche ueber alle Raeume/Objekte.
- Raum 26/Oel: nur das Oeffnen gemessen, nicht das Wiederscheinen nach dem
  Schliessen (das war #54f, auf main: deckungsgleich).
- Raum 22 wurde im selben Lauf per FIFO-Raumwechsel aus Slot 16 erreicht, nicht
  aus einem eigenen Savegame; die Kamera stand dort bei `sdX=0` (Objekt trotzdem
  voll im Bild).
- Kein Code geaendert, kein Fix noetig: das Brett verdeckt die Objekte in
  beiden Ebenen gleich.
