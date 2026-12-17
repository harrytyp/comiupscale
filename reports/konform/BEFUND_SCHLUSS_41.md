# BEFUND Schluss 41 – #41 mit der dokumentierten Entscheidung geschlossen (14 -> 13 offene Issues)

**Ergebnis:** #41 "Temporary disappearance of parts of the image" ist
aufgrund der dokumentierten Entscheidung in `reports/konform/BEFUND_41huhn.md`
geschlossen. Kein neuer Lauf, keine neue Messung, kein Code. Die Zahlen wurden
fuer diesen Bericht aus den vorhandenen CSV- und Messdateien nachgezaehlt.

## Vorher/Nachher

| Merkmal | Vorher | Nachher |
|---|---|---|
| Offene Issues im Repo `harrytyp/comiupscale` | 14 | 13 |
| Issue #41 Status | OPEN | CLOSED |
| `getenv` in `scummvm/fork/engines/scumm/gfx.cpp` | 21 | 21 |
| Neues `-D` | keins | keins |
| `gfx.cpp` / Code | unveraendert | unveraendert |

Die Ausgangslage vor dem Schliessen war `gh issue view 41 --repo
harrytyp/comiupscale --json state` = OPEN und `gh issue list --state open
--limit 100 --json number -q length` = 14. Nach dem Schliessen meldete dieselbe
Abfrage 13 offene Issues.

## Nachzaehlung aus den CSV-Dateien

Quellen:
`reports/konform/issue41/huhn41/huhn41_zeit_aus_fest.csv`,
`reports/konform/issue41/huhn41/huhn41_zeit_an_fest.csv`,
`reports/konform/issue41/huhn41/huhn41_zeit_anfix_fest.csv`,
`reports/konform/issue41/huhn41/huhn41_melder_anfix_fest.csv` sowie
`reports/konform/issue41/huhn41/messung_zeit_anfix_fest.txt`.

Eigene Nachzaehlung ueber die 36 Frames mit `hen_measurable > 0` (Summenspalten
`hen_hd_fg` und `hen_r_fg`, Spalte `corr_hd_r`):

| Lauf (Zeit-Takt, feste Boxen) | henHD Summe | henR Summe | HD/R | corr Mittel / Min | Quelle |
|---|---|---|---|---|---|
| `zeit_aus` | 718935 | **144134** | 4,9880 | 0,9472 / 0,9393 | `huhn41_zeit_aus_fest.csv` |
| `zeit_an` | 1268 | **70944** | 0,0179 | 0,9753 / 0,9750 | `huhn41_zeit_an_fest.csv` |
| `zeit_anfix` | 415449 | **144465** | **2,8758** | **0,9675 / 0,9659** | `huhn41_zeit_anfix_fest.csv` |

Gegenprobe mit dem Vorlauf (feste Boxliste aus `melder_aus`):
`huhn41_melder_anfix_fest.csv` ergibt 77197 / 50767 = 1,5206. Alle Summen sind
identisch mit der Dokumentation in `reports/konform/BEFUND_41huhn.md:159-161`,
`:193` und `:194`.

## Belegstellen

- `henR` nicht deterministisch: 144134 / 70944 / 144465 bei identischem
  `frames.txt`, belegt in `reports/konform/BEFUND_41huhn.md:159-161` (Tabelle)
  und `:198-199` (Entscheidungssatz); CSV-Pfade siehe oben.
- `anfix` Flaeche: 415449 / 144465 = **2,8758** statt <= 1,2x, belegt in
  `reports/konform/BEFUND_41huhn.md:193`; CSV
  `reports/konform/issue41/huhn41/huhn41_zeit_anfix_fest.csv`.
- `corr_hd_r` Mittel/Minimum: **0,9675 / 0,9659**, belegt in
  `reports/konform/BEFUND_41huhn.md:194` und `:161`; CSV
  `reports/konform/issue41/huhn41/huhn41_zeit_anfix_fest.csv`.
- Leere/einfarbige h-Dumps: **0 von 62** (46 Shots mit h+r plus 16 mit h ohne
  r), belegt in `reports/konform/BEFUND_41huhn.md:195`; CSV
  `reports/konform/issue41/huhn41/huhn41_zeit_anfix_fest.csv` und
  `reports/konform/issue41/huhn41/messung_zeit_anfix_fest.txt`
  (`shots mit h+r: 46 (h ohne r: 16)`, `schwarze Bilder (mean<1): 0`).

## Gegenprobe auf Einwaende

`autopilot/decisions/` und `autopilot/decisions/pending/` wurden durchsucht.
Kein Einwand gegen das Schliessen von #41; die eigene Entscheidungsnotiz
`autopilot/decisions/pending/comi-huhn41.md:14` nennt "#41 mit diesen Zahlen
geschlossen (`BEFUND_41huhn.md` Abschnitt 7)". Die uebrigen Notizen betreffen
#35/#36/#46/#27/#43 und/oder Raum 69.

## Abschluss

**Archivstand:** kein Code, Patch bleibt Archiv: `scummvm/fork/engines/scumm/gfx.cpp` ist
unveraendert, `getenv` in `gfx.cpp` = 21, kein neues `-D`; der Kandidat bleibt
unter `_measure_archive/huhn41/kandidat-a0.patch` archiviert. Der
Schliesskommentar auf #41 ist Englisch, drei Saetze oder weniger, ohne
Messprotokoll und ohne Zahlenreihen.

**Waechter:** `regress.py` gegen `baseline.json`: `Faelle: 33 Baseline, 38
jetzt, 5 neu (19, 30, 65, 66, 67)`, `keine Regression`, Exit 0 (mit dem
Projekt-venv, weil das Standard-`python3` kein `numpy` hat).

**Naechster Schritt:** #41 ist geschlossen; keine weitere Messvariante oder
Code-Aenderung zu #41 in diesem Auftrag, der Patch bleibt ausschliesslich im
Archiv.
