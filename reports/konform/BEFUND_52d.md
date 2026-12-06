# BEFUND 52d – Melder-Log 06.12. 09:17Z (Raum 14 nach Laden) gegen 52c-Fix

Status: **ausgewertet; Urteil (a)** – der 52c-Fix deckt den neuen Melder-Log ab.

- Lane: `/opt/data/worktrees/comi-b`, Branch `fix/lane-b52d`
- Basis: `origin/main` = `75613a47` (enthält 52c-Fix `b705a6c8`)
- Neuer Melder-Log: `.agent-runs/new52/hd_state.log` (203,8 MB, 2.533.832 Zeilen,
  aufgenommen 09:14Z, also **vor** dem 52c-Fix-Build 09:20Z), nicht committet.
- Rohauszuege/Skripte: `reports/konform/issue52d/`
  (`counts.txt`, `openings.txt`, `excerpts_52d.txt`, `analyze_52d.py`, `openings_52d.py`).
- Methode: ein Python-Durchlauf, Frames blockweise über `^F=<n>` (Session neu bei
  F-Rücksprung), Brett-Zeile und `INV-BLAST obj=114` über die Frame-Identität
  `(session,F)` korreliert. `INVOPEN`/var 336 und `INVBOARD` kommen im Log **nicht**
  vor (Trace beim Melder aus), daher wird die Oeffnung über `MOUSE RCLICK`,
  `FRAMESTATE inv=` und die `INV-BLAST obj=114`-Serie belegt.

## 1. Log-Zaehlung (selbst erhoben)

Gesamt: **1.235** `step2.6c inv-board`-Zeilen. Mit `INV-BLAST obj=114` im selben
Frame: **103**; ohne: **1.132**.

| Brett-Zeilen | `INV-BLAST obj=114` | `INVTICK count` | inv | Raum | Deutung |
|---:|---|---:|---:|---:|---|
| 850 | nein | 0 | 1 | 92 | Lade-Menue, Inventar leer – **Phantom** |
| 168 | nein | 5 | 1 | 14 | nach Laden/vor Oeffnung – **Phantom** |
| 69 | nein | 5 | 1 | 15 | nach Raumwechsel – **Phantom** |
| 35 | nein | 1 | 1 | 92 | Lade-Menue – **Phantom** |
| 4 | nein | 5 | 1 | 22 | transient – Phantom |
| 4 | nein | 5 | 1 | 92 | Phantom |
| 2 | nein | 4 | 1 | 92 | Phantom |
| 66 | **ja** | 5 | 1 | 22 | offen – **echt** |
| 29 | **ja** | 4 | 1 | 22 | offen – **echt** |
| **7** | **ja** | **5** | **1** | **14** | offen – **echt** |
| 1 | **ja** | 4 | 1 | 15 | offen – echt |

Summe ohne Blast = **1.132 Phantome**, mit Blast = **103 echte Zeichnungen**
(alle mit `inv=1` und `count>=4`). Die eigene Zaehlung liegt bei „mit Blast“ um 2
niedriger als die Vorab-Zaehlung (105); die 2 Zeilen liegen in Raum 22 und aendern
am Raum-14-Befund nichts (die 7 Raum-14-Treffer stimmen exakt).

## 2. Die 7 Raum-14-Treffer mit Blast sind echte Oeffnungen

Fuer jeden Treffer: letzter `MOUSE RCLICK` davor, Beginn der zusammenhaengenden
`INV-BLAST obj=114`-Serie, und Frame-Zustand.

| Brett-Zeile | Session | F | letzter RCLICK | Blast-114-Serie | count | inv |
|---|---:|---:|---:|---|---:|---:|
| L2097168 | 181 | 330 | F=323 | F=323..330 (8 Frames) | 5 | 1 |
| L2097463 | 181 | 360 | F=352 | F=352..360 (9) | 5 | 1 |
| L2097946 | 181 | 420 | F=416 | F=416..420 (5) | 5 | 1 |
| L2098160 | 181 | 450 | F=447 | F=447..450 (4) | 5 | 1 |
| L2519405 | 219 | 510 | F=509 | F=509..510 (2) | 5 | 1 |
| L2531556 | 221 | 450 | F=427 | F=427..450 (24) | 5 | 1 |
| L2531935 | 221 | 480 | F=427 | F=427..480 (54) | 5 | 1 |

In jedem dieser Frames stehen **6** `INV-BLAST`-Eintraege (obj 114 + 5 Items) und
`INVTICK: count=5 objs=100,283,336,343,707`; `FRAMESTATE inv=` ist 1. Das ist eine
echte, vom Spieler per Rechtsklick ausgeloeste Inventaroeffnung, keine
Einzelframe-Anomalie. Auszug: `excerpts_52d.txt` B/C/D.

## 3. Gegenprobe Raum 14 ohne Blast

Der Lade-Abschnitt `ROOM CHANGE entering room 14` **L2078258** bis zum naechsten
`ROOM CHANGE` **L2095006** (F=268..4110) enthaelt **129** Brett-Zeilen
(erste `L2078394 F=270`, letzte `L2094905 F=4110`) und **0**
`INV-BLAST obj=114`-Zeilen. Die ersten Brett-Zeilen nach dem Laden
(`L2078394 F=270`, `L2078551 F=300`, `L2078699 F=330`, ...) laufen alle mit
`FRAMESTATE inv=1`, aber ohne Blast – genau das Phantom, das 52c unterdrueckt.

Die restlichen 39 Raum-14-Zeilen ohne Blast liegen in spaeteren Besuchen **vor**
der jeweiligen echten Oeffnung, jeweils ohne jeden Blast-114-Eintrag in ihrem
Frame:
- Sess 181: `L2096376..L2096846` (F=210..300, 4 Zeilen), danach RCLICK F=302.
- Sess 192: `L2140182..L2140773` (F=120..240, 5 Zeilen); Abschnitt
  `L2139960..L2141625` hat 0 Blast-114.
- Sess 194: `L2156220`, `L2156356` (2 Zeilen).
- Sess 219: `L2517557..L2519229` (F=90..480, 14 Zeilen), danach RCLICK F=509.
- Sess 221: `L2529589..L2531224` (F=30..420, 14 Zeilen), danach RCLICK F=427.

## 4. Urteil

**(a) Ja – der 52c-Fix deckt den neuen Melder-Log ab.** Alle Raum-14-Bretter nach
dem Laden sind Phantome **ohne** `INV-BLAST obj=114` (129 Zeilen im Lade-Abschnitt,
0 Blast im ganzen Abschnitt) und werden von 52c nicht mehr gezeichnet; die 7
Raum-14-Zeilen **mit** Blast sind echte Oeffnungen (Rechtsklick, 4–54 Frames
andauernde 114-Blast-Serie, `count=5`, `inv=1`) und bleiben korrekt sichtbar.
Die 8-Bit-Engine legt obj 114 beim Laden **nicht** in die Blast-Queue, es ist also
kein engine-eigener Brett-Zeichenfall.

## 5. Codestelle

Nicht einschlaegig: Urteil (a), kein Zusatz-Guard noetig.
