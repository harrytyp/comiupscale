# BEFUND 41huhn – Kandidat am Alpha-0-Zweig ehrlich entschieden: nicht bestanden, zurueckgenommen

**Ergebnis:** Der uncommittete 16-Zeilen-Kandidat besteht die boxfeste Messung
nicht. `henR` wandert auch mit fester Boxliste, und die Huhn-HD-Flaeche blaeht
gegenueber der 8-Bit-Flaeche auf (Verhaeltnis 1,5206 statt erlaubt <= 1,2).
Der Kandidat ist als Patch gesichert und aus `gfx.cpp` zurueckgenommen
(`git checkout -- scummvm/fork/engines/scumm/gfx.cpp`); kein Code in diesem
Commit, kein zweiter Ansatz in diesem Auftrag. Offene Frage:
`autopilot/decisions/pending/comi-huhn41.md`.

## 1. Kandidat (Ausgangslage, unveraendert uebernommen)

- Datei: `scummvm/fork/engines/scumm/gfx.cpp`, im Kandidatenstand
  `gfx.cpp:5126` bis `gfx.cpp:5141`, `else if (maske8 == 255 && besitzer == (byte)ai)`
  im `else if (layerModel)`-Zweig (`gfx.cpp:5115` im unveraenderten Stand),
  also hinter dem bestehenden Schalter `HD_LAYER_MODEL`
  (`gfx.cpp:220`, Bit 52). Kein neuer `getenv`-Schalter: `getenv` in
  `gfx.cpp` = 21 vor und nach (s. Abschnitt 5).
- Idee des Kandidaten: Wo die 8-Bit-Ebene die eigene Figur zeigt
  (`maske8 == 255`, Besitzer = eigener Akteur) und die HD-Textur Alpha 0 hat,
  den 8-Bit-Palettenpunkt stehen lassen und maskieren
  (`gfx.cpp` Kandidatenstand `:5137`-`:5141`), statt den HD-Hintergrund
  (`else`-Zweig, `gfx.cpp:5126` im unveraenderten Stand) zu holen.
- Gesicherter Diff: `_measure_archive/huhn41/kandidat-a0.patch`
  (27 Zeilen, vor dem `git checkout` aus `git diff` geschrieben).

## 2. Messung mit fester Boxliste (Kriterium 1)

Das Skript musste nicht geaendert werden: `measure_huhn41.py:95` nimmt
`--hd-state` getrennt von `--dump` entgegen (`measure_huhn41.py:104`
`draws = read_hen_draws(a.hd_state)`, Boxen aus `read_hen_draws`,
`measure_huhn41.py:68`). Fuer alle drei Laeufe wurde dieselbe feste Liste
verwendet, naemlich `_measure_archive/huhn41/melder_aus/hd_state.log`
(Schalter aus). Keine neue Dump-Ausfuehrung; die Dumps liegen vor
(je Lauf 62 h- und 46 r-Dateien; `frames.txt` je Lauf identisch,
`cam.txt` je Shot mit gleichem Fenster `856 0 640 480` am Anfang und
`sdX=183` ab Shot 26, nur die `fg=`-Werte weichen ab):

```
python3 reports/konform/issue41/huhn41/measure_huhn41.py \
  --dump _measure_archive/huhn41/<lauf>/dumps \
  --hd-state _measure_archive/huhn41/melder_aus/hd_state.log \
  --label <lauf>_fest
```

Ergebnis-Dateien: `reports/konform/issue41/huhn41/huhn41_melder_<lauf>_fest.csv`
und `messung_melder_<lauf>_fest.txt` (`<lauf>` = aus/an/anfix). Die alten
Dateien ohne `_fest` (wandernde Boxen aus dem jeweiligen Lauf) bleiben
unberuehrt liegen.

**Kriterium 1 ist verletzt:** `henR` ist mit fester Boxliste nicht identisch:

| Lauf (feste Boxen aus `melder_aus`) | henHD Summe (36 Frames) | henR Summe (36 Frames) | 0070-HD Summe | corr Mittel (36) | corr min (36) |
|---|---|---|---|---|---|
| `melder_aus` | 16854 | **40319** | 4784 | 0.9508 | 0.9497 |
| `melder_an` | 11191 | **39076** | 5180 | 0.9703 | 0.9676 |
| `melder_anfix` | 77197 | **50767** | 42198 | 0.9725 | 0.9721 |

"Drei Summen, eine Zahl" wird nicht erreicht (40319 / 39076 / 50767).
Die Boxen sind jetzt gleich; die r-Bilder selbst unterscheiden sich
zwischen den Laeufen (z. B. Shot 30: aus/an/anfix `henR` gesamt
1102 / 1062 / 1409; 0070-`r` in der festen Box 609 / 608 / 779).
Damit ist auch der Abbruch-Fall des Auftrags eingetreten
(s. offene Frage in `autopilot/decisions/pending/comi-huhn41.md`).

## 3. Die vier Zahlen fuer `anfix` (feste Boxen, 36 messbare Frames)

Bezug Shot 30 (`aus a21/c0070/cel7:h=150,r=609`, Frame 105):

| Kriterium | Gefordert | `anfix` fest gemessen | Urteil |
|---|---|---|---|
| (a) `0070_hd` Shot 30 | >= 400 (von 609) | **1216** (`hen070_r_fg` in derselben festen Box: 779) | bestanden |
| (b) Summe Huhn-HD <= 1,2 x Summe Huhn-8-Bit (36 Frames) | <= 1,2 | 77197 / 50767 = **1,5206** (gegen `aus`-Referenz 40319: 1,9142) | **nicht bestanden** |
| (c) `corr_hd_r` Mittel / Minimum (36 Frames) | >= 0,9700 / kein Frame < 0,9600 | **0,9725 / 0,9721** (0 Frames < 0,9600) | bestanden |
| (d) einfarbiger/leerer h-Dump | keiner | **0** von 62 h-Dumps (kein `mean<1`, kein `std=0`; kleinstes Mittel 40,206) | bestanden |

Shot 30 im Detail (feste Boxen, `anfix`):
`a28/c0067/cel6:h=168,r=51; a26/c0068/cel6:h=877,r=579; a21/c0070/cel7:h=1216,r=779`
(`hen_hd_fg=2261`, `hen_r_fg=1409`, `corr_hd_r=0.9724`).
Zum Vergleich `an` ohne Fix, feste Boxen, Shot 30:
`a21/c0070/cel7:h=142,r=608`, gesamt `hen_hd_fg=312`, `hen_r_fg=1062`.

Anmerkung zu (c): Mittel/Min ueber die 36 messbaren Frames (dieselbe
Abgrenzung wie im Aggregat des Vorlaufs und in
`messung_melder_anfix_fest.txt`). Ueber alle 46 h+r-Shots ist das Mittel
0,9692 (Minimum 0,9571); das aendert das Urteil nicht – (b) und
Kriterium 1 fallen schon eigenstaendig durch.

## 4. Vorher/Nachher (Aggregat ueber 36 Frames, in Klammern: alte,
   wandernde Boxmessung des Vorlaufs zum Vergleich)

| Lauf | henHD | henR | 0070HD | corr |
|---|---|---|---|---|
| `aus` (Schalter aus) | 16854 (16854) | 40319 (40319) | 4784 (4784) | 0.9508 (0.9508) |
| `an` (Schalter an, ohne Fix) | 11191 (38584) | 39076 (25575) | 5180 (5180) | 0.9703 (0.9703) |
| `anfix` (Schalter an, mit Fix) | 77197 (695430) | 50767 (191662) | 42198 (0) | 0.9725 (0.9725) |

Die festen Boxen entfernen die grobe Aufblaehung der alten `anfix`-Zahl
(695430), nicht aber die Aufblaehung an sich: 77197 HD-Pixel gegen
50767 eigene bzw. 40319 `aus`-8-Bit-Pixel in denselben Boxen.

## 5. Waechter

- `python3 /opt/data/projects/comi-hd/harness/regress.py /opt/data/projects/comi-hd/harness/baseline.json`
  (vom Worktree aus, weil `reports/sicht` relativ gelesen wird):
  `Faelle: 33 Baseline, 38 jetzt, 5 neu` / `keine Regression`, Exit 0.
- `grep -o getenv scummvm/fork/engines/scumm/gfx.cpp | wc -l` = **21**
  vor Messung (mit Kandidat), nach `git checkout` und im Commit.
- `python3 reports/konform/abdeckung/abdeckung.py`: `Fehlende Dateien
  insgesamt: 790`, `hd/objects Dateien: 982` – unveraendert, keine
  Datei unter `reports/konform/abdeckung/` durch diesen Lauf geaendert.
- `git diff` auf `gfx.cpp` nach dem Checkout: leer. Der Kandidat steht
  nur noch in `_measure_archive/huhn41/kandidat-a0.patch`.

## 6. Was offen bleibt

Nicht entschieden ist nicht die Flaeche (die ist mit 1,5206 zu gross),
sondern die Messbasis: warum die r-Bilder der drei Laeufe bei gleichem
Szenario und gleichen Frames (`frames.txt` je Lauf identisch,
Hash `fb2e9864f6c6`) unterschiedliche Hennen-Inhalte zeigen
(`gfx.cpp:6326` schreibt `r` aus der 8-Bit-`vs`-Flaeche ab
`sdX`), und ob der Kandidat in einer deterministischen Aufnahmefolge
(HD_FIXED_DELTA / Zeit-Takt, `gfx.cpp:6208`-`:6221`) doch innerhalb
1,2x bleibt. Kein zweiter Umbau in diesem Auftrag; Sicht-HTML ist
Teil des Bestanden-Pfades und faellt hier weg.

## 7. Nachtrag: Zeit-Takt-Messung, Determinismus nicht erreicht, #41 entschieden

Dieser Nachtrag erledigt die in Abschnitt 6 offene Frage. Es wurde genau
eine neue Messvariante gefahren (keine dritte), danach kein Code committet.

**Variante (nur vorhandene Variablen, kein neuer `getenv`-Schalter):**
`HD_CAPTURE_TIME=1 HD_CAPTURE_MS=15 HD_FIXED_DELTA=5`, bei `an`/`anfix`
zusaetzlich `HD_LAYER_MODEL=1`, Szenario unveraendert
(`run_melder41.sh`: Save `comi.s14`, `room 9` nach F=60, `room 14` nach
F=90, Ende F=200). `HD_CAPTURE_TIME` waehlt den Zeit-Zweig
(`gfx.cpp:6240`, `t = _hdGameMs - _hdCaptureArmTime` in `gfx.cpp:6246`,
Abschnitt `k = t / hdCapMs` in `gfx.cpp:6257`; Variablen
`gfx.cpp:331`-`:339`); Anker ist der erste Raum-14-Eintritt
(`room.cpp:382`-`:384`). `HD_FIXED_DELTA=5` setzt den Zeitschritt fest
(`scumm.cpp:3230`-`:3234`, `_hdGameMs += delta` in `scumm.cpp:3460`)
und haelt die alte Kadenz von 15 ms je 3 Frames. Laeufe:
`_measure_archive/huhn41/zeit_aus`, `zeit_an`, `zeit_anfix` (je 62
h- und 46 r-Dateien). Messung wie in Abschnitt 2 fest, aber mit der
Boxliste des `zeit_aus`-Laufs (`measure_huhn41.py:95`,`:104`,
`--hd-state _measure_archive/huhn41/zeit_aus/hd_state.log`), Labels
`zeit_aus_fest`/`zeit_an_fest`/`zeit_anfix_fest`
(`reports/konform/issue41/huhn41/huhn41_zeit_*_fest.csv`,
`messung_zeit_*_fest.txt`). `frames.txt` ist in allen drei Laeufen
identisch (md5 `3f8b22e5ef6806a2a196e14d958941eb`, wie im Vorlauf:
Frame 15+3k, `t`=15k, `arm=14`).

**Kriterium 1 verletzt – `henR` ist auch im Zeit-Takt nicht eine Zahl**
(36 messbare Frames; Summen der Vorlauf-Basis in Klammern, andere
Boxliste, daher nur innerhalb einer Basis vergleichbar):

| Lauf (Zeit-Takt, feste Boxen) | henHD | henR | corr Mittel/Min |
|---|---|---|---|
| `zeit_aus` | 718935 | **144134** (40319) | 0.9472 / 0.9393 |
| `zeit_an` | 1268 | **70944** (39076) | 0.9753 / 0.9750 |
| `zeit_anfix` | 415449 | **144465** (50767) | 0.9675 / 0.9659 |

`an` weicht um den Faktor ~2 von `aus`/`anfix` ab, obwohl `frames.txt`
identisch ist. Belegt an den eigenen DRAW-Zeilen bei Frame 105
(`hd_state.log` je Lauf): `zeit_aus` 9 Hennen (u. a. `a30/c0069/cel3`
bei `hd=(712,428)` sort=186, `a20/c0067/cel0` bei `hd=(548,432)`
sort=108), `zeit_an` nur 6 (keine Zeichnung an diesen beiden
Positionen), `zeit_anfix` 8 (`a29/c0069/cel3` an derselben
sort=186-Position wie `aus`, `a20/c0067/cel3` bei `hd=(464,188)`).
Kein Kostuem 0070 bei Frame 105 in einem der drei Zeit-Laeufe
(Vorlauf `melder_aus`: `a21/c0070/cel7` `hd=(936,496)`). Auch der
zweite Raum-14-Eintritt schwankt: `ROOM CHANGE` F=92 bei `aus`,
F=91 bei `an`/`anfix` (FIFO-Steuerung in `run_melder41.sh` per
Polling auf `F=`, JEV `room` in `scumm.cpp:3556`-`:3564`), der
Aufnahmeanker bleibt aber der erste Eintritt (`arm=14`). Als
Zufallsquelle kommt die zeitbasiert geseedete Skript-Zufallszahl in
Frage (`scummvm/fork/common/random.cpp:42`-`:53`,
`generateNewSeed` aus Systemzeit + Millisekunden, solange kein
`random_seed` in der Config steht; Aufruf u. a.
`script_v6.cpp:1728`-`:1770`) – ob die Hennen-Zuordnung daraus kommt,
ist hier nicht dekompiliert bewiesen; belegt ist die
Laufabhaengigkeit der DRAW-Zeilen bei identischem `frames.txt`/`t`.
Keine weitere Variante (kein `random_seed`-Config-Versuch, keine
dritte Aufnahmeart) gefahren. `r` kommt weiterhin aus der
8-Bit-`vs`-Flaeche ab `sdX` (`gfx.cpp:6310`-`:6314`).

**Die vier Zahlen fuer `anfix` auf dieser Zeit-Basis** (36 messbare
Frames, feste Boxen aus `zeit_aus`):

| Kriterium | Gefordert | `zeit_anfix` gemessen | Urteil |
|---|---|---|---|
| (a) `0070_hd` Shot 30 | >= 400 (von 609) | **0** (kein 0070 in der `zeit_aus`-Boxliste bei Frame 105; die 609 stammten aus `melder_aus` `a21/c0070`) | nicht bestanden / auf dieser Basis nicht vorhanden |
| (b) Summe Huhn-HD <= 1,2 x Summe Huhn-8-Bit | <= 1,2 | **415449 / 144465 = 2,8758** (Vorlauf fest: 77197 / 50767 = 1,5206) | nicht bestanden |
| (c) `corr_hd_r` Mittel / Minimum | >= 0,9700 / kein Frame < 0,9600 | **0,9675 / 0,9659**, 0 Frames < 0,9600 | Mittel nicht bestanden |
| (d) einfarbiger/leerer h-Dump | keiner | **0** von 62 (kein `mean<1`, kein `std=0`; kleinstes Mittel 40,206) | bestanden |

**Entscheidung, ein Satz zum Schliessen von #41:** #41 wird geschlossen:
Der Zeit-Takt macht `henR` nicht deterministisch (144134 / 70944 /
144465 bei identischem `frames.txt`), und `anfix` bleibt mit 2,8758x
(Vorlauf fest-boxig 1,5206x) statt <= 1,2x, `corr` 0,9675/0,9659,
`0070` Shot 30 auf Zeit-Basis 0 und 0 leeren h-Dumps – kein Code,
der Patch bleibt Archiv.

**Code/Waechter:** Der Kandidat wurde fuer `zeit_anfix` genau einmal
unveraendert aus `_measure_archive/huhn41/kandidat-a0.patch`
angewendet (hinter `HD_LAYER_MODEL`, `gfx.cpp:220` Bit 52), danach
mit `git checkout` zurueckgenommen; `git diff` auf `gfx.cpp` ist
leer, die Binary wurde auf HEAD zurueckgebaut. `grep -o getenv
scummvm/fork/engines/scumm/gfx.cpp | wc -l` = **21** vor und nach.
`python3 /opt/data/projects/comi-hd/harness/regress.py
/opt/data/projects/comi-hd/harness/baseline.json`: `Faelle: 33
Baseline, 38 jetzt, 5 neu` / `keine Regression`, Exit 0.
`abdeckung.py`: 790 fehlend bei 982 `hd/objects`, unveraendert.
Sicht-HTML faellt im Nicht-bestanden-Pfad weg (Abschnitt 6); der
Score bewegt sich nur um #41, `hd_objekte`/`luecken` bleiben.
