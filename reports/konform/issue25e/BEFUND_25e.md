# Issue #25, Befund 3: Raeume 79 und 82 nach dem Vorlagen-Fix

Lauf `comi-c_20261204-170954` (Lane C, Binary gebaut 16:52:26 aus dem Stand von
`76a0404f`; der Merge `4df1429e` bringt danach keinen Code mehr). Der Lauf hat die
Messung vollstaendig erzeugt, danach hat der Wrapper ihn mit rc=143 beendet, ohne
Commit. Diese Datei holt den Befund nach. Die Zeilen in `messung_79_82.csv` stammen
aus dem Lauf; der Orchestrator hat sie am 2026-12-04 mit `issue25b/measure_y.py` auf
den committeten Dumps unabhaengig nachgerechnet und zeilengleiche Werte erhalten.

## Aufbau

Pro Raum ein Lauf mit `HD_SCROLL_TEST=1 HD_AUTO_SHOTS=1`, Skript
`issue25e/run_one_25e.sh <raum> 60`, Timeout greift bei 60 s (rc=124, erwartet, das
Spiel laeuft bis zum Timeout weiter). Dumps liegen unter
`issue25c/room<N>/hd_scan` (8-Bit, 1280x960) und `issue25c/room<N>/hd_refscan`
(Vorlage, 640x480), benannt `s<n>` / `r<n>` mit gleicher Bildnummer.

Auswertung mit `issue25b/measure_y.py` (Best-Shift aus `harness/ab_scroll.py`,
dx/dy getrennt). Der Orchestrator hat beide Raeume mit demselben Skript neu
gerechnet, Ergebnis zeilengleich zum Lauf.

## Ergebnis

| Raum | Paare | dy max | dx max | drift_y | Guete Mittel |
|---|---|---|---|---|---|
| 79 | 117 | 0 | 2 | 0 | 7,78 |
| 82 | 66 | 0 | 0 | 0 | 12,85 |

Zum Vergleich Raum 77 nach dem Fix: 65 Paare, dy 0, dx 0.

* dy ist in beiden Raeumen in jeder einzelnen Bildnummer 0. Der senkrechte Versatz
  aus Befund 3 tritt nach `76a0404f` (Vorlage am Fensteranfang statt (0,0)) nicht
  mehr auf.
* Raum 79 zeigt ab Bildnummer 74 einen waagerechten Versatz von 2 px, der bis zum
  Ende konstant bleibt (Bild 72: 1, Bild 73: 1, ab 74: 2). Ursache nicht gemessen.
  Kandidaten sind ein Kameraschritt von 2 px zwischen Scan- und Vorlagenaufnahme,
  also ein Aufnahmeartefakt, oder eine echte 2-px-Verschiebung der HD-Ebene. Die
  Vorlagenaufnahme und der Scan werden im selben Frame gezogen, deshalb ist der
  Frame-Versatz nur plausibel, nicht belegt.
* Guete 7,78 in Raum 79 gegen 12,85 in Raum 82 heisst: die Paare in Raum 79 passen
  schlechter zusammen. Das ist kein Widerspruch zu dy=0 (die Best-Shift-Suche findet
  auch bei unaehnlichen Bildern eine Nullverschiebung), senkt aber die Aussagekraft
  fuer Raum 79.

## Grenzen

* Nur drei Raeume gemessen (77, 79, 82), nicht die 86 aus Befund 4.
* Die 2 px in Raum 79 sind offen und werden nicht als behoben gefuehrt.
* Die PPM-Dumps sind rund 400 MB und bleiben im Lane-Worktree, nicht im Repo
  (`reports/konform/issue25c/room79`, `room82`). Reproduzierbar ueber
  `issue25e/run_one_25e.sh` mit dem Binary aus main.
