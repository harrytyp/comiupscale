# BEFUND NULLZUGRIFF: Ungeschuetzter `actorRow8`-Zugriff beim Raumsprung (`gfx.cpp:5053`, Kandidat fuer #60)

Branch `fix/nullzugriff` von `origin/main` (`af760b5b`). Genau eine Aenderung in
`scummvm/fork/engines/scumm/gfx.cpp`, kein neuer `getenv`-Schalter.

## Ergebnis in einem Satz (#60)

Die Stelle ist latent: Die Probe zaehlte **0 Zugriffe mit `zeile8Ok=0`** – in der Det3-Szene
(Raum 9 → 14) bei 30.232.680 Durchlaeufen von `gfx.cpp:5053` und in einem zusaetzlichen
Rapid-Sprunglauf (9↔14 alle 6 Frames) bei 38.041.477 Durchlaeufen, und das Sichtpaar des
Raumsprung-Frames ist vor/nach dem Fix pixelidentisch – #60 bleibt daher offen und wird
durch diesen Fix nicht als behoben gemeldet.

## Vorher (Probe vor dem Fix, danach vollstaendig zurueckgenommen)

Temporaere Probe unmittelbar vor der `besitzer`-Zeile (`gfx.cpp:5053` im Vorher-Stand):
Kontrollzaehler fuer jeden Durchlauf der Stelle, Zaehler fuer `zeile8Ok=0` (erreicht) und
fuer die davon ausloesbare Lese-Bedingung (`ringAn && sx8 in [0,visW)`), Detail-Log der
ersten 20 Faelle mit Raum/Frame/`sy8Zeile`/Zeiger-Komponenten nach `stderr` (im
`run.log` des Laufs), Summenzeile `PROBE_TOTAL` beim geordneten Beenden. Szene, Seed und
EXTRA wie Det3 (`run_melder41_det.sh`, Seed 12345,
`HD_CAPTURE_TIME=1 HD_CAPTURE_MS=15 HD_FIXED_DELTA=5`, Raum-9-/Raum-14-Eintritt F62/F92).

| Lauf | Szene | Durchlaeufe `gfx.cpp:5053` | erreicht mit `zeile8Ok=0` | Zugriffe mit `zeile8Ok=0` |
|---|---|---:|---:|---:|
| `null60_vor1` (`_measure_archive/huhn41/null60_vor1/run.log`) | Det3: Raum 9@F62, Raum 14@F92, Exit 200, rc=0 | 30.232.680 | 0 | **0** |
| `null60_vor3` (`_measure_archive/huhn41/null60_vor3/run.log`) | zusaetzlich rapid 9↔14: F28/34/40/46/52/58, Exit 200, rc=0 | 38.041.477 | 0 | **0** |
| `null60_vor2` (`_measure_archive/huhn41/null60_vor2/run.log`) | Zusaetzlich Raum 44@F42, Raum 40@F72, zurueck Raum 14@F102 | – (Abbruch) | 0 Zeilen `PROBE` bis zum Abbruch | **0 beobachtet** |

Belegzeilen (woertlich aus den `run.log`-Dateien):

- `PROBE_TOTAL gfx.cpp:5053 gesamt=30232680 zeile8Ok0=0 zugriffe=0`
  (`_measure_archive/huhn41/null60_vor1/run.log`)
- `PROBE_TOTAL gfx.cpp:5053 gesamt=38041477 zeile8Ok0=0 zugriffe=0`
  (`_measure_archive/huhn41/null60_vor3/run.log`)

Der Lauf `null60_vor2` ist in F102 nach dem Eintritt in Raum 14 an einer fremden Stelle
abgebrochen (`object.cpp:1833`, Assertion `idx >= 0` in `enqueueObject` – Skriptzustand
nach den kuenstlichen Spruengen 44/40), nicht an `gfx.cpp:5053`: Kein einziges
`PROBE`-Detail (die Probe flusht je Treffer vor dem eigentlichen Zugriff) und keine
`PROBE_TOTAL`-Zeile bei Abbruch. Fuer die Zaehler-Aussage zaehlen die beiden sauber
beendeten Laeufe oben; der 44/40-Versuch ist der dokumentierte Zusatzsprung ohne Treffer.

Die Probe ist vollstaendig zurueckgenommen: `git diff` vor dem Commit zeigt ausschliesslich
die eine Fixzeile unten, die Probe (Zaehler und Logs) ist darin nicht enthalten.

## Aenderung (genau eine, `gfx.cpp:5053`)

```diff
-const byte besitzer = (ringAn && sx8 >= 0 && sx8 < visW) ? actorRow8[sx8] : (byte)255;
+const byte besitzer = (zeile8Ok && ringAn && sx8 >= 0 && sx8 < visW) ? actorRow8[sx8] : (byte)255;
```

`actorRow8` steht an `gfx.cpp:4891` genau wie die Nachbarzeiger (`cleanValidRow`,
`cleanRowBasis`, `src8Row`, `bgZeile`) unter `zeile8Ok`; die Bedingung liest den Zeiger
jetzt nur unter derselben Wache. Keine zweite Stelle, kein Umbau des Masken-/Layer-Modells.

## Nachher (3 frische Det3-Laeufe, `run_melder41_det.sh`, gleiche Szene/Seed/EXTRA)

Alle Laeufe: `ROOM CHANGE` F62 (Raum 9) / F92 (Raum 14), je 46 Shots mit h+r,
36 mit messbaren Hennen, Korrelation HD/8Bit min 0,9500 / mittel 0,9512 (wie Det3).

| Lauf | md5 der CSV (`_measure_archive/huhn41_det/messung/`) | schwarze Bilder |
|---|---|---:|
| `huhn41_null60_nach1.csv` | `6b899290fec36e53ea2a20176507c5c1` | 0 |
| `huhn41_null60_nach2.csv` | `6b899290fec36e53ea2a20176507c5c1` | 0 |
| `huhn41_null60_nach3.csv` | `6b899290fec36e53ea2a20176507c5c1` | 0 |

Dreimal bytegleich und identisch zum Vorher-Wert: Die Probe-Szene `null60_vor1` ergibt
dieselbe CSV (`huhn41_null60_vor1.csv`, md5 `6b899290fec36e53ea2a20176507c5c1`, 0 schwarze
Bilder) – der Fix aendert in dieser Szene nichts, weil `zeile8Ok` an der Stelle nie 0 war.

## Sichtpaar (Raumsprung-Frame F93, erster aufgenommener Frame nach dem F92-Eintritt in Raum 14)

- Vorher: `reports/konform/issue60/raum14_F93_vorher.png` (Probe-Build, Lauf `null60_vor1`, Shot 26)
- Nachher: `reports/konform/issue60/raum14_F93_nachher.png` (Fix-Build, Lauf `null60_nach1`, Shot 26)

Beide PNGs sind identisch (md5 `6b1230990ed7c6317a5c7daceb2a6f75`); auch die PPM-Quellen
sind bytegleich (md5 `0b15f690d277359f4dc632f0a95af0c5`), Pixelvergleich: 0 abweichende
Pixel, Maximumsdifferenz 0, Mittelwert 120,845 (kein schwarzes Bild). Der letzte
aufgenommene Frame vor dem Sprung (F90, Shot 25) ist vor/nach dem Fix ebenfalls
bytegleich (PPM-md5 `3481b14d34d100617b84af70c210f8a5` beidseitig).

## Zahlen / Regress

- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = **21** vor und nach dem Fix;
  kein neuer `getenv`-Schalter.
- `python3 /opt/data/projects/comi-hd/harness/regress.py /opt/data/projects/comi-hd/harness/baseline.json`
  aus der Lane: **Exit 0** („Faelle: 33 Baseline, 38 jetzt, 5 neu — keine Regression").
- `git diff --stat`: nur `gfx.cpp` (1 Zeile geaendert). Der Commit enthaelt nur
  `gfx.cpp` und diesen Befund; Messlaeufe (`_measure_archive/`) und das Sichtpaar liegen
  wie bei Det3 auf der Lane.

## #60

Die Stelle ist latent (0 Zugriffe mit `zeile8Ok=0` in der Det3-Szene und im
Rapid-Zusatzlauf, Sichtpaar identisch) – sie traegt #60 nach dieser Messung nicht, der
Fix ist eine defensive Absicherung gegen einen Nullzeiger-Lesezugriff, und #60 bleibt
offen.

## Naechster Schritt in einem Satz

#60 mit einem echten Raumsprung-Glitch-Beispiel (Szene, Frame, Sichtbeleg) erneut aufnehmen und den Eintrittsframe isoliert vergleichen, statt die latente 5053er-Stelle weiter zu verfolgen.
