# BEFUND 53v – Fass verschwindet bei Feld 52 beim Oeffnen des HD-Bretts

Branch `fix/lane-b53v`, Basis `origin/main` = `8c09d6e7`. Ziel: nur den ersten
Teil des Melder-Befunds (George22x, 2026-12-06T01:46) messen: Bei Feld 52
verschwindet beim Oeffnen des Inventars ein Fass im Bild. Der zweite Teil
(Feld 51, keine Items) ist mit 53u erledigt.

## Frage

Aendert sich der Fassbereich bei Feld 52 zwischen "Brett zu" und "Brett offen"
im HD-Bild anders als im 8-Bit-Bild? Urteil a/b/c nach Vorgabe.

## Messort

- Feld 51: `walk 380 420` (belegt aus 53t/53u).
- Feld 52: `walk 600 380`, Nachbar rechts von Feld 51. Koordinate aus
  `run_53s2.sh`/`run_53s3.sh`/`run_53s4.sh` (dort als Feld 52 mit
  `rclick 320 2`, `inv_after=1`). Die Zuordnung "Feld 52" stammt aus dem
  Melderbild; die Gitterkoordinate ist ueber diese Laeufe belegt.
- Brett in Raum 14 mit `key i` schliessen, `room 22`, Feld anlaufen, `dump`,
  `rclick 320 2`, warten, `dump`. Danach Brett mit `key i` schliessen und
  Feld 51 als Kontrolle. `HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=2`.
- Lauf: `reports/konform/issue53/run_53v.sh`, Dumps/Logs unter
  `reports/konform/issue53/run_53v/`.

## Vorher/Nachher (wird nach dem Lauf ergaenzt)

| Feld | Zustand | Dump | Frame | inv/active |
|---|---|---|---|---|
| 52 | Brett zu | | | |
| 52 | Brett offen | | | |
| 51 | Brett zu | | | |
| 51 | Brett offen | | | |

## Messung (wird nach dem Lauf ergaenzt)

## Urteil (wird nach dem Lauf ergaenzt)

## Kontrolle Feld 51 (wird nach dem Lauf ergaenzt)

## Grenzen

- Nur ein Lauf je Zustand, ein ScummVM-Prozess.
- PPM-Dumps werden nicht committet, nur Textlogs/Befund/Bild.
