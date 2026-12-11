# Objekt-Batch: welche der 790 fehlenden Dateien sind zeichenbare Objekte?

Reine Auswertung der Spieldaten (`COMI.LA0`-DOBJ/OBIM gegen `hd/objects`) plus ein dokumentierter 20-s-Engine-Lauf (nur Logs gelesen), kein Build, keine Aenderung an `hd/` oder an `config/object_map.json`, keine neuen PNGs. Basis: Branch `fix/lane-b-objektbatch` von `origin/main` (`411a0d30`). Nur dieses Verzeichnis (`objektbatch.py`, `objektbatch.csv`, `OBJEKTBATCH.md`, `run_<raum>/`) gehoert zum Ergebnis.

## Reproduzierbarer Befehl

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/objektbatch/objektbatch.py
```

Genutzte Datei in diesem Lauf: `/opt/data/local/comi-hd-repo/release/linux/game/COMI.LA0`.
Das Skript braucht `parse`/`numpy` aus dem Repo-venv und startet sich sonst einmal damit neu. Es liest die DOBJ-Paarliste primaer aus `reports/konform/objektliste/objektliste.csv`, die OBIM-
Namen/`IMAG`-Flags mit `read_obim` aus `reports/konform/objektquelle/objektquelle.py` (dort die Aufrufe aus `scripts/obim_liste.py:16-18,29-37`: `open_game_resource`, `get_rooms`, `read_imhd_v8`, `sputm.findall('OBIM', ...)`) und das DOBJ frisch mit `read_dobj` aus `reports/konform/objektliste/objektliste.py` (Aufrufe aus `scripts/build_object_map.py`: `load_resource`, `read_dobj_v8`, `find_dobj_in_elements`) zur Gegenprobe. Keine zweite Parser-Implementierung. Gegengeprueft werden zusaetzlich `objektquelle.csv` (Klasse A/B je Raum und Dateiname) und `abdeckung.csv` (Summen: erwartet 1772, vorhanden 982, fehlend 790, 28 Raeume mit vorhanden=0).

Ausgabe (Kopfzahlen, genau diese acht Zeilen zuerst):

```
dobj_paare: 1301
dobj_vorhanden: 511
dobj_fehlend: 790
klasse_a: 49
klasse_b: 741
klasse_c: 0
a_plus_b_plus_c: 790
abweichung: 0
```

Dieselben Zahlen stehen in `objektbatch.csv` (genau 93 Zeilen, Raeume 1..93): Summe `dobj_paare` ist 1301, Summe `dobj_vorhanden` ist 511, Summe `dobj_fehlend` ist 790, Summe `klasse_a` ist 49, Summe `klasse_b` ist 741, Summe `klasse_c` ist 0.

## Klassen A/B/C (Kriterium 1)

- Klasse A: Datei fehlt, aber ein OBIM mit `IMAG` gibt es in denselben Raum und unter demselben Namen (Name aus `read_imhd_v8`, Kind-Tags wie in `scripts/obim_liste.py:36`).
- Klasse B: Datei fehlt, ein OBIM mit dem Namen existiert im Raum, traegt aber nur `IMHD` (kein `IMAG`).
- Klasse C: Datei fehlt, gar kein OBIM mit dem Namen im Raum.

| | Zahl |
|---|---|
| `dobj_paare` | 1301 |
| `dobj_vorhanden` | 511 |
| `dobj_fehlend` | 790 |
| Klasse A (`klasse_a`) | 49 |
| Klasse B (`klasse_b`) | 741 |
| Klasse C (`klasse_c`) | 0 |
| `A + B + C` | 790 |
| Abweichung zu `dobj_fehlend` | 0 |

Die gemessenen Zahlen zaehlen (nicht die Erwartung A=49, B=741, C=0 uebernommen): A = 49, B = 741, C = 0, Summe 790, Abweichung 0.
Gegenprobe zur frischen DOBJ-Lesung: 0 Raeume mit abweichender Paarmenge gegen `objektliste.csv` (keine); gegen `objektquelle.csv`: Klasse A abweichend in 0 Raeumen (keine), Klasse B abweichend in 0 Raeumen (keine); gegen die echte `hd/objects`-Liste: 0 Abweichungen der CSV-`vorhanden`-Klassifikation (keine). Lesefehler OBIM: 0. Namensmengen OBIM gegen DOBJ je Raum abweichend in 0 Raeumen.

Warum Klasse B nicht gezeichnet wird (Engine-Code, nur zitiert, nicht geaendert): `getObjectImage` (`scummvm/fork/engines/scumm/object.cpp:1470-1494`) holt `IMAG`, dann `WRAP`, dann `OFFS` und gibt `nullptr` zurueck, sobald `IMAG` fehlt (`:1480-1482`). Der Maskenpfad ueberspringt solche Objekte ausdruecklich (`scummvm/fork/engines/scumm/gfx.cpp:2598-2603`, Kommentar zum Raum-44-obj-849-Fall). Der Zeichenpfad zeichnet nur, wenn `_hdObjectManager->hasObject(...)` eine Datei findet, sonst `step25_skipped++` und `continue` (`gfx.cpp:3303-3321`), und meldet bei fehlender Ladung `MISS obj=` (`gfx.cpp:3338-3343`). Klasse-B-Objekte haben kein `IMAG`, also weder 8-Bit- noch HD-Bild an dieser Stelle.

## Waisen (Kriterium 2)

Waisen sind distinkte OBIM-Namen mit `IMAG` je Raum, deren Name in der DOBJ-Namenmenge desselben Raums nicht vorkommt. Dateinamen wie dort: `{raum:04d}_{name}_{state:04d}.png`. Gezaehlt getrennt je Raum (CSV-Spalte `waisen_imag_namen`) und als Summe: **0**. Davon haben -- irgendein Zustand liegt in `hd/objects`: **0** Namen; die `_0000.png` liegt in `hd/objects`: **0** Namen. Diese beiden Zahlen sind der Gegencheck, ob die DOBJ-Liste die Bildmenge verfehlt: eine Waise mit liegender Datei waere ein Bild, das die DOBJ-Erwartung nicht sieht.

- (keine: in allen 93 Raeumen ist die IMAG-Namenmenge eine Teilmenge der DOBJ-Namenmenge)

## Batch-Zielzahl in einem Satz (Kriterium 3)

Batch-Zielzahl: **0** Paare haben ein `IMAG`, ihre HD-Datei fehlt und ihre `_0000.png` fehlt auch (keine).

## Ein Lauf als Gegenprobe (Kriterium 4)

Raum aus `reports/konform/objektquelle/objektquelle.csv` mit den meisten `fehlend_ohne_bild` bei `hd_vorhanden = 0`: **Raum 11** (bei Gleichstand kleinste Raumzahl). Seine Klasse-B-Namen (aus den fehlenden Dateinamen ohne Raum/Zustand): cutlass-object; skeleton-arm-object; waterline-cannon-door; waterline-cannon-muzzle; waterline-debris-object; waterline-window; waterln-porthole-1; waterln-porthole-2; waterln-skull-object.

Aufruf wie in `reports/konform/BEFUND_38.md` Abschnitt 4/6, 20 s, Arbeitsverzeichnis `run_11/` mit Symlinks `game`, `hd`, `release` auf die bekannten Ablagen:

```
DISPLAY=:99 HD_TRACE_MISSING=1 HD_TRACE_DRAW=1 timeout -k 5 20 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=release/linux/scummvm_video.ini --path=game --boot-param=11 comi > run.log 2>&1
```

Der Lauf endet per `timeout` (RC 124 erwartet). `MASKE?`- und `MISS`-Zeilen schreibt `hdPrintf` nach `hd_state.log` im Arbeitsverzeichnis; gezaehlt wird ueber `run.log` und `hd_state.log` zusammen. Dies ist kein Beweis fuer Laufzeitverhalten, nur ein Zeichnen/Vergessen-Gegenprobenlauf.

Verzeichnis `reports/konform/objektbatch/run_11/` mit `run.log` und `hd_state.log` (/opt/data/worktrees/comi-b/reports/konform/objektbatch/run_11/run.log, /opt/data/worktrees/comi-b/reports/konform/objektbatch/run_11/hd_state.log, 5837 Zeilen gelesen).

| Messwert (20 s, `HD_TRACE_MISSING=1`, `HD_TRACE_DRAW=1`) | Zahl |
|---|---|
| `MASKE?` gesamt | 2595 |
| `MASKE? ... bild=0` | 1557 |
| `MASKE? ... bild=0`, distinkte `obj=` | 9 (333, 334, 335, 336, 337, 338, 339, 340, 341) |
| `MISS obj=` gesamt | 0 |
| `MISS obj=`-Zeilen mit einem Namen aus Klasse B des Raums 11 | 0 |

Namen aus Klasse B mit `MISS obj=`-Zeile: (keine).

- (keine)

Die Zahl ist **0** (erwartet 0): keine `MISS obj=`-Zeile nennt einen Namen aus Klasse B dieses Raums.

## Unberuehrt (Kriterium 5)

| Pruefung | vorher | nachher |
|---|---|---|
| `hd/objects` Dateien | 982 | 982 |
| `hd/objects` md5 ueber sortierte Dateiliste | `51b63ba105d9e34841e07b3e0d139cdb` | `51b63ba105d9e34841e07b3e0d139cdb` |
| `config/object_map.json` md5 | `81529b1cdd684cce53345546c2718e93` | `81529b1cdd684cce53345546c2718e93` |

Die beiden md5-Werte sind vorher/nachher identisch (ja): `hd/objects` 982 Dateien, md5 `51b63ba105d9e34841e07b3e0d139cdb`; `config/object_map.json` md5 `81529b1cdd684cce53345546c2718e93`.

## Tabelle je Raum

| Raum | dobj_paare | vorhanden | fehlend | A | B | C | Waisen | Batch-Ziel |
|---|---|---|---|---|---|---|---|---|
| 1 | 5 | 4 | 1 | 0 | 1 | 0 | 0 | 0 |
| 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 3 | 170 | 170 | 0 | 0 | 0 | 0 | 0 | 0 |
| 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 9 | 15 | 2 | 13 | 2 | 11 | 0 | 0 | 0 |
| 10 | 43 | 42 | 1 | 0 | 1 | 0 | 0 | 0 |
| 11 | 9 | 0 | 9 | 0 | 9 | 0 | 0 | 0 |
| 12 | 24 | 4 | 20 | 0 | 20 | 0 | 0 | 0 |
| 13 | 9 | 1 | 8 | 0 | 8 | 0 | 0 | 0 |
| 14 | 22 | 4 | 18 | 1 | 17 | 0 | 0 | 0 |
| 15 | 43 | 14 | 29 | 5 | 24 | 0 | 0 | 0 |
| 16 | 29 | 6 | 23 | 3 | 20 | 0 | 0 | 0 |
| 17 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 18 | 23 | 6 | 17 | 1 | 16 | 0 | 0 | 0 |
| 19 | 25 | 9 | 16 | 0 | 16 | 0 | 0 | 0 |
| 20 | 27 | 15 | 12 | 9 | 3 | 0 | 0 | 0 |
| 21 | 38 | 6 | 32 | 5 | 27 | 0 | 0 | 0 |
| 22 | 43 | 17 | 26 | 0 | 26 | 0 | 0 | 0 |
| 23 | 21 | 11 | 10 | 1 | 9 | 0 | 0 | 0 |
| 24 | 18 | 1 | 17 | 0 | 17 | 0 | 0 | 0 |
| 25 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 26 | 15 | 3 | 12 | 0 | 12 | 0 | 0 | 0 |
| 27 | 5 | 0 | 5 | 0 | 5 | 0 | 0 | 0 |
| 28 | 17 | 6 | 11 | 1 | 10 | 0 | 0 | 0 |
| 29 | 5 | 0 | 5 | 0 | 5 | 0 | 0 | 0 |
| 30 | 14 | 5 | 9 | 0 | 9 | 0 | 0 | 0 |
| 31 | 29 | 1 | 28 | 0 | 28 | 0 | 0 | 0 |
| 32 | 18 | 5 | 13 | 0 | 13 | 0 | 0 | 0 |
| 33 | 10 | 3 | 7 | 0 | 7 | 0 | 0 | 0 |
| 34 | 4 | 1 | 3 | 0 | 3 | 0 | 0 | 0 |
| 35 | 10 | 5 | 5 | 0 | 5 | 0 | 0 | 0 |
| 36 | 28 | 3 | 25 | 0 | 25 | 0 | 0 | 0 |
| 37 | 8 | 6 | 2 | 1 | 1 | 0 | 0 | 0 |
| 38 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 39 | 20 | 15 | 5 | 0 | 5 | 0 | 0 | 0 |
| 40 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 41 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 42 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 43 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 44 | 3 | 0 | 3 | 0 | 3 | 0 | 0 | 0 |
| 45 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 46 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 47 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 48 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 49 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 50 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 51 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| 52 | 20 | 13 | 7 | 0 | 7 | 0 | 0 | 0 |
| 53 | 14 | 4 | 10 | 0 | 10 | 0 | 0 | 0 |
| 54 | 9 | 2 | 7 | 1 | 6 | 0 | 0 | 0 |
| 55 | 18 | 1 | 17 | 2 | 15 | 0 | 0 | 0 |
| 56 | 4 | 1 | 3 | 0 | 3 | 0 | 0 | 0 |
| 57 | 4 | 0 | 4 | 0 | 4 | 0 | 0 | 0 |
| 58 | 8 | 2 | 6 | 1 | 5 | 0 | 0 | 0 |
| 59 | 7 | 2 | 5 | 1 | 4 | 0 | 0 | 0 |
| 60 | 34 | 4 | 30 | 0 | 30 | 0 | 0 | 0 |
| 61 | 37 | 10 | 27 | 3 | 24 | 0 | 0 | 0 |
| 62 | 4 | 1 | 3 | 0 | 3 | 0 | 0 | 0 |
| 63 | 9 | 4 | 5 | 0 | 5 | 0 | 0 | 0 |
| 64 | 16 | 8 | 8 | 0 | 8 | 0 | 0 | 0 |
| 65 | 21 | 7 | 14 | 0 | 14 | 0 | 0 | 0 |
| 66 | 6 | 1 | 5 | 1 | 4 | 0 | 0 | 0 |
| 67 | 16 | 7 | 9 | 0 | 9 | 0 | 0 | 0 |
| 68 | 24 | 2 | 22 | 4 | 18 | 0 | 0 | 0 |
| 69 | 64 | 12 | 52 | 1 | 51 | 0 | 0 | 0 |
| 70 | 10 | 4 | 6 | 0 | 6 | 0 | 0 | 0 |
| 71 | 16 | 2 | 14 | 1 | 13 | 0 | 0 | 0 |
| 72 | 18 | 2 | 16 | 1 | 15 | 0 | 0 | 0 |
| 73 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| 74 | 7 | 4 | 3 | 0 | 3 | 0 | 0 | 0 |
| 75 | 18 | 5 | 13 | 1 | 12 | 0 | 0 | 0 |
| 76 | 11 | 2 | 9 | 0 | 9 | 0 | 0 | 0 |
| 77 | 6 | 3 | 3 | 0 | 3 | 0 | 0 | 0 |
| 78 | 6 | 1 | 5 | 0 | 5 | 0 | 0 | 0 |
| 79 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 80 | 31 | 10 | 21 | 0 | 21 | 0 | 0 | 0 |
| 81 | 3 | 1 | 2 | 0 | 2 | 0 | 0 | 0 |
| 82 | 9 | 3 | 6 | 1 | 5 | 0 | 0 | 0 |
| 83 | 9 | 1 | 8 | 0 | 8 | 0 | 0 | 0 |
| 84 | 11 | 2 | 9 | 1 | 8 | 0 | 0 | 0 |
| 85 | 10 | 3 | 7 | 0 | 7 | 0 | 0 | 0 |
| 86 | 29 | 4 | 25 | 1 | 24 | 0 | 0 | 0 |
| 87 | 4 | 2 | 2 | 0 | 2 | 0 | 0 | 0 |
| 88 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 89 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 90 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 91 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| 92 | 28 | 6 | 22 | 0 | 22 | 0 | 0 | 0 |
| 93 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Dateinamen je Klasse und je Waise stehen in `objektbatch.csv` (`klasse_a_dateinamen`, `klasse_b_dateinamen`, `klasse_c_dateinamen`, `batch_ziel_dateinamen`, `waisen_namen`).

## Offene Frage (nicht geraten)

Gemessen sind 790 fehlende Dateien in 28 Raeumen ohne HD-Datei (aus `abdeckung.csv`: erwartet 1772, vorhanden 982, fehlend 790, 28 Raeume mit vorhanden=0; `hd_vorhanden = 0` in dieser Auswertung: 28 Raeume). Woertlich aus dem Auftrag zu `ZIEL.md`:

> 29 von 93 Raeumen ohne HD-Objekt, rund 400 fehlende Dateien

Eine Datei `ZIEL.md` liegt in diesem Checkout nicht vor (vgl. `ABDECKUNG.md:31-33`); die Zeile wird hier zitiert, nicht editiert. Ob die Zahl in `ZIEL.md` ersetzt wird, entscheidet Kolja, nicht dieser Lauf.

## Ausgaben

- `objektbatch.py` (dieses Verzeichnis): ein Befehl, keine Parameter noetig ausser optional einem COMI.LA0-Pfad.
- `objektbatch.csv`: genau 93 Zeilen (Raeume 1..93) mit `raum,dobj_paare,dobj_vorhanden,dobj_fehlend,klasse_a,klasse_b,klasse_c,batch_ziel_anzahl,waisen_imag_namen,waisen_imag_mit_datei,waisen_imag_mit_0000_datei` sowie Zusatzspalten (distinkte Namen, Dateinamen je Klasse).
- `OBJEKTBATCH.md`: dieser Bericht (vom Skript erzeugt).
- `run_11/run.log` und `run_11/hd_state.log`: Logs des 20-s-Gegenprobenlaufs (Symlinks `game`/`hd`/`release` im Laufverzeichnis sind nicht Teil des Commits).

## Folge fuer den Objekt-Batch

Zielzahl: **0** -- 0 Paare haben ein `IMAG`, ihre HD-Datei fehlt und ihre `_0000.png` fehlt auch. Fuer den Objekt-Batch bleibt von den 790 fehlenden Dateien keine zu zeichnende HD-Datei als Arbeitsliste uebrig, die 49 Klasse-A-Dateien haben ihre `_0000.png` bereits im Pack und die 741 Klasse-B-Dateien sind reine DOBJ-Erwartung ohne Bild.
