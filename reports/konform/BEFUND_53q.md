# BEFUND 53q – Belege zu 53p nachrechenbar, Schalter auf Slots 00/03/04/05

Branch `fix/lane-b53q`, Basis `fix/lane-b53p` = `5609b6e3`. Korrektur der
53p-Belege in Commit `489bd876`; Code unveraendert, `HD_HEAL_SKIP_INV` bleibt
nicht-Default.

## Korrekturen an BEFUND_53p.md (nachgerechnet)

1. Vorher-Block jetzt aus der committeten
   `run_53p_slot60/window.txt`: `F=142 vis=31008`, `F=143 vis=29712`,
   `F=144 vis=0`, `F=145 vis=1680`, `F=146 vis=2848`. Maximum ueber alle 31
   `INVBOARD`-Frames ist **31008** bei F=142
   (`grep -o 'INVBOARD obj114 vis=[0-9]*' window.txt | sort -n | tail -1`),
   `need=75520` wird nie erreicht. Die alte Angabe `F=143 vis=1712`,
   `F=144 vis=3488` war falsch.
2. Heilzeile: `anders=4162 (86.7 %)`; 86,4 % sind `anders=4146`
   (`grep -an 'anders=41(46|62) ' hd_heal.log`). Pixelbeleg ist jetzt mit
   `reports/konform/issue53/pixels_diff.py` nachrechenbar (siehe unten).
3. Slot 99: nur `pixdiff`/`sdpixdiff` sind identisch zur 53m-Baseline
   (1135984 / 152815). `invactive`/`overlay` sind **18** statt **21**.
4. Zusatz: die nicht belegte Klausel „naechstes Bild 0.7 %“ nach der
   89.2-%-Skipzeile entfernt; die direkt folgenden Heilzeilen des Laufs bleiben
   bei 86–89 %.

## Pixelvergleich nachrechenbar

`reports/konform/issue53/pixels_diff.py` vergleicht zwei PPMs und gibt
`mean_abs` sowie `pixels_gt40` aus (bei ungleicher Groesse wird das zweite Bild
auf die Groesse des ersten skaliert). Nachher-Paar aus
`run_53p_slot60_on/dumps/frames.txt`: Testtaste `frame=101`, letzter Dump
danach `00043 frame=132`:

```text
$ python3 reports/konform/issue53/pixels_diff.py \
    reports/konform/issue53/run_53p_slot60_on/dumps/r00043.ppm \
    reports/konform/issue53/run_53p_slot60_on/dumps/h00043.ppm
ref=.../r00043.ppm size=640x480 mean_abs=4.03 pixels_gt40=2.0%
```

## Schalterpruefung HD_HEAL_SKIP_INV=1

Aufruf je Slot:

```text
HD_HEAL_SKIP_INV=1 bash reports/konform/issue53/run_53p.sh <slot>
```

Vergleich gegen `run_53m_slot##/summary.txt` (ohne Schalter):

| Slot | Raum | board | invactive 53q / 53m | pixdiff 53q / 53m | max. Heilabweichung | Skip >60 % |
|------|------|-------|---------------------|-------------------|---------------------|------------|
| 00   | 25   | yes   | 25 / 26             | 0 / 46            | 0,0 %               | 0          |
| 03   | 9    | no    | 0 / 0               | 142083 / 0        | 12,0 %              | 0          |
| 04   | 9    | no    | 0 / 0               | 142478 / 28090    | 12,0 %              | 0          |
| 05   | 84   | no    | 0 / 0               | 258161 / 292929   | 21,9 %              | 0          |

Die Heilzeilen stammen aus `run_53p_slot##_on/hd_heal_slot##.log` (neu
angehaengter Teil der festen `hd_heal.log`); das Maximum ist
`max_anders / 4800`. In keinem der vier Laeufe gibt es eine Zeile mit
`anders > 60 %` (und damit auch keinen Skip, `skipEnv=1` steht nur fuer den
gesetzten Schalter). Auch `grep -ran 'HEAL skip' run_53p_slot{00,03,04,05}_on/`
findet nichts.

## Urteil

Schalter sauber in den Slots 00/03/04/05: kein Skip ohne offenes Brett, aber
der Skip-Pfad wurde in diesen vier Laeufen mangels Bild ueber 60 % nicht
ausgeloest – belegt ist hier nur die Falschtreffer-Richtung.

## Offene Punkte

- Positivkontrolle fehlt in diesem Lauf: Slot 60 (`run_53p_slot60_on`, board=yes)
  zeigt den Skip (`anders=4283 (89.2 %) in=4225/4720 out=58/80 skipEnv=1`),
  wurde fuer 53q aber nicht erneut gefahren.
- `pixdiff` ist nicht reproduzierbar stabil (Auswahl letzter Dump vor/nach der
  Taste, Zeitverhalten); die grossen Abweichungen bei 03/04/05 sind daher nicht
  als Brett-Effekt belegt.
- Alter, nicht committeter `run_53m_pixels.py` liegt weiter nur untracked im
  Lane-Verzeichnis; der nachrechenbare Ersatz ist `pixels_diff.py`.
