# Befund Luecke 790: fehlende HD-Objektdateien der fuenf kleinsten Luecken

Branch `luecke790` von `origin/main` (`50f00c9a`), Lane `/opt/data/worktrees/comi-b`.
Geprueft wurden die fuenf Raeume mit der kleinsten Luecke laut
`reports/konform/abdeckung/abdeckung.csv`: Raum 1 (1), Raum 10 (1), Raum 37 (2),
Raum 81 (2), Raum 87 (2), zusammen 8 fehlende Dateinamen.

## Ergebnis

**Alle 8 Namen haben keine 1x-Quelle in den Spieldaten.** Es wurden keine PNGs
erzeugt und keine Datei unter `hd/objects` (bzw. `scummvm/fork/hd/objects`, gleiches
Verzeichnis) geschrieben oder ueberschrieben. Die Zahl der HD-Objekte bleibt 982.

Nachmessung vor und nach dem Lauf mit
`python3 reports/konform/abdeckung/abdeckung.py`:

```
Raeume geprueft: 93
Raeume mit 0 HD-Datei: 28
Raeume mit mindestens einer Luecke: 65
Fehlende Dateien insgesamt: 790
hd/objects Dateien: 982; erwartete eindeutige state_files-Dateinamen: 982; davon vorhanden: 982; Dateien in hd/objects ohne state_files-Nennung: 0
```

Also vorher 790 fehlend / 982 vorhanden, nachher 790 fehlend / 982 vorhanden.
`issues` bleibt bei 22 (keine Code- oder Asset-Aenderung, kein Issue beruehrt).

## Extraktion

Befehl (nur in Wegwerfordner, nicht ins Repo):

```
python3 scripts/extract_all_raw.py game -o /opt/data/tmp/comi_luecke790/extract
```

Volllauf mit `scripts/extract_all_raw.py`: 301 s, 29.048 Dateien gesamt
(57 backgrounds, 1365 objects, 633 objects_layers, 5 fonts, 26.988 costumes).
Die fuenf Zielraeume liegen in den Ressourcen `COMI.LA1`/`COMI.LA2`; die
Rohstruktur der OBIM-Bloecke wurde direkt aus demselben `open_game_resource`
gelesen. Es wurde kein Upscale gestartet, weil keine Quelle vorlag.

## Tabelle der 8 fehlenden Dateien

| Name (Ziel, exakt aus `abdeckung.csv`) | Raum | 1x-Quelle | Pfad bzw. Grund | Extraktion [s] | Upscale [s] | Zielgroesse / Alpha |
|---|---:|---|---|---:|---:|---|
| `0001_string-balloon-object_0000.png` | 1 | nein | OBIM 0100 in `COMI.LA1`/`COMI.LA2`, nur `IMHD` (8x8), `IMAG`=0, `IMxx`=0; `read_objects` liefert kein Bild (`tools/nutcracker/sputm/room/pproom.py:141-142`) | 301 (Gesamtlauf) | 0 (nicht gestartet) | — (nichts geschrieben) |
| `0010_cannon-view-cannon-door_0000.png` | 10 | nein | OBIM 0290 in `COMI.LA1`, nur `IMHD` (640x40), `IMAG`=0, `IMxx`=0; kein Bild | 301 (Gesamtlauf) | 0 (nicht gestartet) | — (nichts geschrieben) |
| `0037_lc-plank-lc-deck-door_0000.png` | 37 | nein | OBIM 0819 in `COMI.LA1`, nur `IMHD` (136x200), `IMAG`=0, `IMxx`=0; kein Bild | 301 (Gesamtlauf) | 0 (nicht gestartet) | — (nichts geschrieben) |
| `0037_lc-plank-rowboat_0001.png` | 37 | nein | OBIM 0821 in `COMI.LA1` hat `IMAG` mit `WRAP` aus `OFFS` + genau einem `SMAP_0001` = nur Zustand 0 (`/opt/data/tmp/comi_luecke790/extract/objects/0000_lc-plank-rowboat_0000.png`, 3349 Bytes); Zustand 1 hat kein Bild | 301 (Gesamtlauf) | 0 (nicht gestartet) | — (nichts geschrieben) |
| `0081_gondola-carnival-door_0000.png` | 81 | nein | OBIM 1295 in `COMI.LA2`, nur `IMHD` (88x480), `IMAG`=0, `IMxx`=0; kein Bild | 301 (Gesamtlauf) | 0 (nicht gestartet) | — (nichts geschrieben) |
| `0081_gondola-gondola-door_0000.png` | 81 | nein | OBIM 1293 in `COMI.LA2`, nur `IMHD` (80x104), `IMAG`=0, `IMxx`=0; kein Bild | 301 (Gesamtlauf) | 0 (nicht gestartet) | — (nichts geschrieben) |
| `0087_easyhard-easy-button-object_0000.png` | 87 | nein | OBIM 1365 in `COMI.LA1`, nur `IMHD` (512x80), `IMAG`=0, `IMxx`=0; kein Bild | 301 (Gesamtlauf) | 0 (nicht gestartet) | — (nichts geschrieben) |
| `0087_easyhard-hard-button-object_0000.png` | 87 | nein | OBIM 1364 in `COMI.LA1`, nur `IMHD` (512x96), `IMAG`=0, `IMxx`=0; kein Bild | 301 (Gesamtlauf) | 0 (nicht gestartet) | — (nichts geschrieben) |

Hinweis zur Extraktion: `scripts/extract_all_raw.py:87` liest die Objekte ueber
`read_objects(header, room, 8)`. Bei Objekten mit nur `IMHD` fallen sie durch die
`IMAG`-/`IMxx`-Zweige in `pproom.py:141-196` und liefern kein Bild; bei
`lc-plank-rowboat` liefert der eine `SMAP` nur `..._0000`. Die Extraktion selbst
war erfolgreich (Room-1-Objekte, Room-81-Animation usw. liegen vor), nur die
8 Zielnamen haben keine Bilddaten. Die Datei `0000_lc-plank-rowboat_0000.png` traegt
das Praefix 0000, weil fuer die LOFF-Raeume aus `COMI.LA1` ohne `gid` im
Extraktor `room_id = 0` gesetzt wird; das ist unabhaengig vom fehlenden Zustand 1.

## Formvergleich

Es wurden keine neuen Dateien geschrieben, daher gibt es keinen Vergleich mit
einer geschriebenen Datei. Die vorhandenen Referenzdateien derselben Raeume
unveraendert (nur zur Einordnung, nicht als Ersatzquelle verwendet):

| Raum | vorhandene Referenz | Groesse | Alpha-Anteil |
|---:|---|---|---:|
| 1 | `0001_logo-bear-mouth_0000.png` | 192x224 | 49,92 % |
| 10 | `0010_fort-turret-1_0000.png` | 96x256 | 84,71 % |
| 37 | `0037_lc-plank-rowboat_0000.png` | 896x416 | 27,90 % |
| 81 | `0081_gondola-door-animation-object_0000.png` | 480x1088 | 99,10 % |
| 87 | `0087_easyhard-choice-object_0000.png` | 1440x256 | 97,85 % |

## Hochrechnung und Folge

Da 0 von 8 Zielnamen eine 1x-Quelle haben, gibt es keine gemessene
Sekunden-je-Datei fuer Extraktion/Upscale dieser Luecke; eine Hochrechnung
`Sekunden/Datei x 790` ist aus diesem Lauf nicht ableitbar (die Extraktion des
gesamten Ressourcenbestands dauerte 301 s, der Upscale-Anteil war 0 s, erzeugt
wurden 0 Dateien).

Daraus folgt: Die fuenf kleinsten Luecken sind keine Extraktions- oder
Upscale-Luecke, sondern Zielnamen fuer DOBJ-Zustaende, zu denen die Spieldaten
kein eigenes Bitmap enthalten (OBIM nur mit `IMHD` bzw. `rowboat` nur mit einem
Frame); sie koennen aus `COMI.LA1`/`COMI.LA2` nicht erzeugt werden und muessen
bei einer Fortsetzung als "keine Quelle" behandelt oder mit einer anderen Regel
(z. B. Zustand ohne Bitmap) bewertet werden.
