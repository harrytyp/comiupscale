# Befund 30b – Inventar beim regulaeren Betreten von Raum 14

Stand: abgeschlossen. Branch `fix/lane-c30b`, Basis `origin/main` 44677ccd.
Kein Code geaendert, kein Build noetig (nur Messung und Befund).

## Aufgabe

Genau eine Frage: Oeffnet sich das Inventar beim **regulaeren Betreten von Raum 14**
von selbst, also ohne `--boot-param`-Sprung und ohne `HD_SCROLL_TEST`-Kamerafahrt?

Ausgangspunkt aus #30: Raum 44 per `HD_SCROLL_TEST` und per `--boot-param` je 120
Frames, 0 Frames mit `inv=1`. Offen blieb der regulaere Raumeintritt, weil der
`--boot-param`-Weg das Raumeintrittsskript nicht ausfuehrt.

## Messaufbau

- Lane-Build `scummvm/fork/build-x11/scummvm`, Xvfb `:99`, Savepath
  `/opt/data/local/comi-hd-repo/release/linux/saves`.
- Regulaerer Weg (Hauptlauf): `HD_LOAD_SLOT=99` (`comi.s99`), kein `--boot-param`,
  kein `HD_SCROLL_TEST`, kein Harness-`room`-Befehl. Nach dem Laden fuehrt das
  Spiel selbst per Skript von Raum 5 nach Raum 14 (`ROOM CHANGE: entering room 14`
  bei `F=87`). `HD_CAPTURE_ROOM=14`, `HD_EXIT_AFTER=320`, `HD_TRACE_INVBOARD=1`.
- Zusatzlauf ohne Spiel-Skriptwechsel: `HD_LOAD_SLOT=0` und `HD_JUMP_ROOM=14`
  (Harness ruft `startScene(14)`; Eintritt `F=44`), gleiche Protokollierung.
- Gegenprobe: `--boot-param=14`, kein Save, kein `HD_SCROLL_TEST`,
  `HD_EXIT_AFTER=160`, gleiche Protokollierung.
- Ab dem Betreten jeder `FRAMESTATE`-Zeile aus `hd_state.log`; `inv=1` zaehlen;
  `step2.6c inv-board` und `INVOBJ` zaehlen, erstes `F=` nennen.

Hinweis zur Auswertung: `INVOBJ` allein ist kein Beweis fuer ein sichtbares Brett.
Das Brett wird nur gezeichnet, wenn Objekt 114 in der 8-Bit-Blast-Queue liegt
(`hdInvBoardInBlast`, `gfx.cpp:3794`, Zeichnen `gfx.cpp:5014`). Genau diese
Blast-Bedingung ist der 52c-Fix gegen Phantombretter nach Laden/Raumwechsel
(`reports/konform/BEFUND_52c.md`, `BEFUND_52d.md`).

## Zahlen

### Regulaerer Eintritt Raum 14 (Hauptlauf, Save 99)

| Messgroesse | Wert |
|---|---|
| geladener Slot | 99 (`comi.s99`) |
| Betreten ab Frame | `F=87` (Spiel-Skript Raum 5 -> 14) |
| `FRAMESTATE`-Zeilen ab Betreten | 232 |
| davon `inv=1` | **0** |
| erstes `F=` mit `inv=1` | keiner |
| `step2.6c inv-board` | **0** |
| `INVOBJ` | 28, alle bei `F=129` |
| erstes `F=` mit `inv-board` / `INVOBJ` | kein `inv-board`; `INVOBJ` bei `F=129` |
| `INV-BLAST obj=114` | **0** |
| `INVBOARD blast obj114` | `idx=-1 count=0` (F=90/120/150/.../300) |

Die 28 `INVOBJ`-Zeilen bei `F=129` sind das bekannte Phantom aus der
Pixelzaehlung: `INVBOARD obj114 ... invActive=1` meldet eine grosse Flaeche, aber
Objekt 114 steht nicht in der Blast-Queue (`INV-BLAST obj=114` = 0). Das HD-Brett
wird deshalb nicht gezeichnet (`step2.6c inv-board` = 0) und `_hdInventoryOpen`
bleibt 0. Es ist **keine** echte Inventaroeffnung.

### Zusatzlauf: `HD_LOAD_SLOT=0` + `HD_JUMP_ROOM=14` (startScene)

| Messgroesse | Wert |
|---|---|
| Betreten ab Frame | `F=44` |
| `FRAMESTATE`-Zeilen ab Betreten | 175 |
| davon `inv=1` | **0** |
| erstes `F=` mit `inv=1` | keiner |
| `step2.6c inv-board` | 0 |
| `INVOBJ` | 0 |
| erstes `F=` mit `inv-board` / `INVOBJ` | keiner |

### Gegenprobe `--boot-param=14`

| Messgroesse | Wert |
|---|---|
| `FRAMESTATE`-Zeilen | 160 (159 nach Eintritt `F=0`) |
| davon `inv=1` | **0** |
| erstes `F=` mit `inv=1` | keiner |
| `step2.6c inv-board` | 0 |
| `INVOBJ` | 0 |
| erstes `F=` mit `inv-board` / `INVOBJ` | keiner |

## Ergebnis

**Nein. Das Inventar geht beim regulaeren Betreten von Raum 14 nicht von selbst
auf.** Beide regulaeren Wege liefern in mindestens 120 Frames nach dem Eintritt
0 Frames mit `inv=1`, 0 `step2.6c inv-board` und 0 echte Brett-Zeichnungen
(`INV-BLAST obj=114` = 0). Der Hauptlauf hat 232 Frames nach `F=87`, der
startScene-Zusatzlauf 175 Frames nach `F=44`; die Gegenprobe mit
`--boot-param=14` hat 160 Frames und ebenfalls 0.

Damit ist der alte Satz aus #30 ("der Raumwechsel oeffnet das Inventar") mit dem
aktuellen Stand nicht mehr haltbar: Die damals gezaehlten `inv-board`-Zeilen
stammen aus der Zeit vor der 52c-Blast-Pruefung. BEFUND_52c/52d hat fuer Raum 14
nach Laden 129 solcher Zeilen ohne `INV-BLAST obj=114` als Phantome belegt. Im
hiesigen Lauf tritt nur noch die `INVOBJ`-Phantomzeile bei `F=129` auf, das
Brett selbst wird nicht gezeichnet.

Ein Ursachenbeleg im Raumeintrittsskript entfaellt, weil sich das Inventar nicht
oeffnet. Kein Fix gebaut, kein Renderer umgebaut.

## Ungeprueft verbleibende Kandidaten

- **Eingabepfad**: Rechtsklick bzw. Inventartaste wurde in diesem Lauf nicht
  ausgeloest; ob ein Eingabepfad das Brett oeffnet, ist hier nicht gemessen.
- **Verb-Leiste**: Das Verhalten der Verbflaeche beim Raumeintritt wurde nicht
  separat ausgewertet.

## Belege

- Logauszug mit den `FRAMESTATE`-Zeilen beider Wege:
  `reports/konform/issue30b/logauszug.txt`
- Rohlogs: `reports/konform/issue30b/regulaer99/hd_state.log`,
  `reports/konform/issue30b/regulaer/` (startScene-Zusatzlauf),
  `reports/konform/issue30b/bootparam/hd_state.log`
- Laufskripte: `reports/konform/issue30b/run_regulaer99.sh`,
  `run_regulaer.sh`, `run_bootparam.sh`
