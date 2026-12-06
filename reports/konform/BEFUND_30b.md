# Befund 30b – Inventar beim regulaeren Betreten von Raum 14

Stand: Messung laeuft (Geruest). Branch `fix/lane-c30b`, Basis `origin/main` 44677ccd.

## Aufgabe

Genau eine Frage: Oeffnet sich das Inventar beim **regulaeren Betreten von Raum 14**
von selbst, also ohne `--boot-param`-Sprung und ohne `HD_SCROLL_TEST`-Kamerafahrt?

Ausgangspunkt aus #30: Raum 44 per `HD_SCROLL_TEST` und per `--boot-param` je 120
Frames, 0 Frames mit `inv=1`. Offen blieb der regulaere Raumeintritt, weil der
`--boot-param`-Weg das Raumeintrittsskript nicht ausfuehrt.

## Messaufbau

- Lane-Build `scummvm/fork/build-x11/scummvm`, Xvfb `:99`, LANE-Savefile via `load <slot>`.
- Regulaerer Weg: Save laden, dann per FIFO `room 14` (Harness ruft `startScene`,
  Eintrittsskript laeuft) bzw. `HD_JUMP_ROOM=14` nach dem Laden; keine Kamera-Fahrt.
- Gegenprobe: derselbe Raum mit `--boot-param=14`, gleiche Protokollierung.
- Ab dem Betreten mindestens 120 Frames `FRAMESTATE` aus `hd_state.log`;
  `inv=1` zaehlen; `step2.6c inv-board` und `INVOBJ` zaehlen, erstes `F=` nennen.

## Zahlen

### Regulaerer Eintritt Raum 14

| Messgroesse | Wert |
|---|---|
| geladener Slot | |
| Betreten ab Frame | |
| `FRAMESTATE`-Zeilen ab Betreten | |
| davon `inv=1` | |
| erstes `F=` mit `inv=1` | |
| `step2.6c inv-board` | |
| `INVOBJ` | |
| erstes `F=` mit `inv-board` / `INVOBJ` | |

### Gegenprobe `--boot-param=14`

| Messgroesse | Wert |
|---|---|
| `FRAMESTATE`-Zeilen | |
| davon `inv=1` | |
| erstes `F=` mit `inv=1` | |
| `step2.6c inv-board` | |
| `INVOBJ` | |
| erstes `F=` mit `inv-board` / `INVOBJ` | |

## Ergebnis

(wird nach der Messung ergaenzt.)

## Belege

- Logauszug: `reports/konform/issue30b/logauszug.txt`
- Rohlogs: `reports/konform/issue30b/regulaer/`, `reports/konform/issue30b/bootparam/`
