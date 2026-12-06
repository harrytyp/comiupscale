# BEFUND 52e3 – eigener Lauf zu #52 (Brett beim Laden, Raum 14)

Status: **gemessen; Urteil: Lade-Fall abgedeckt (ja), echte Oeffnung per Taste i nicht
gezeichnet (Fix zu streng fuer diesen Spielstand).**

- Lane: `/opt/data/worktrees/comi-b`, Branch `fix/lane-b52e3`
- Basis: `origin/main` = `712f5f36` (enthaelt Fix `b705a6c8`)
- Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11` lief durch, `make` hatte nichts
  zu tun (Binary aktuell, keine Codeaenderung).
- Savegame: `reports/konform/issue47/savegame/comi.s14` (Raum 14)
- Lauf: `reports/konform/issue52e3/run_52e3.sh`; Log
  `reports/konform/issue52e3/run/hd_state.log`; Snapshots
  `reports/konform/issue52e3/run/counts.txt`.
- Auswertung (ein Python-Durchlauf, kein grep-Salat):
  `reports/konform/issue52e3/analyze_52e3.py`.
- Roh-Nachweis: `reports/konform/issue52e3/nachweis_52e3.txt` (das volle
  `hd_state.log` ist per `.gitignore` ausgeschlossen und mit `run_52e3.sh`
  reproduzierbar).

## Ablauf

`DISPLAY=:99`, genau ein ScummVM-Prozess, `HD_STATE_LOG=1 HD_TRACE_INVKEY=1
HD_TRACE_INVBOARD=1`, `HD_LOAD_SLOT=14`. Raum 14 laden -> 8 s -> Marker/Snapshot
`nach_laden` -> `key i` ueber die FIFO bis zu 4 Versuche -> Marker `offen` -> `key i`
-> Marker `zu`. Der Lauf endete in ~90 s, kein Haenger.

Die Abschnitte werden ueber FIFO-Marker `var 336/337/338` (Frame-Grenzen im Log) und
`ROOM CHANGE entering room 14` bestimmt. Brett-Zeile = `INVBOARD overlay deferred=1`.
Blast-114-Nachweis: `INV-BLAST obj=114` **oder** `INVBOARD blast obj114 idx>=0`
(Objekt 114 liegt in der 8-Bit-Blast-Queue).

## Zahlen

```
python3 reports/konform/issue52e3/analyze_52e3.py \
  reports/konform/issue52e3/run/hd_state.log
```

```
abschnitt, brett_zeilen, davon_mit_blast, davon_ohne_blast
load, 0, 0, 0
offen, 0, 0, 0
zu, 0, 0, 0

INVTICK count= Zeilen: 28 (davon count=0: 0)
FRAMESTATE inv= Zeilen: 869 (davon inv=1: 0)
key-i-Frames (INVKEY input path=key): [139, 270, 414, 559]
Raum-14-Eintritte: [(0, 14)]
Frames mit 8-Bit-Blast obj114 (INVBOARD blast idx>=0): 276
Frames mit INV-BLAST obj=114-Zeile: 0
davon je Abschnitt (Blast-Queue): {'offen': 276}
Frames mit INVBOARD obj114 invActive=1 je Abschnitt: {'load': 112, 'offen': 13}
Frames mit Brett-Zeile: 0
Frames mit Brett UND Blast-Queue-114: 0
```

Zusatz aus demselben Log (`INVBOARD blast` / `INVBOARD obj114`):

- 8-Bit-Blast-Queue enthaelt Objekt 114 in **zwei Fenstern**: `F=139-269` und
  `F=414-558` (nach den Tasten `i`; Schluss bei `F=270` bzw. `F=570`).
- Pixel-Gate `inventoryActive=1` (Objekt 114) nur in **einem** Fenster:
  `F=14-138`, also im Ladeabschnitt, mit **0** Blast-114-Frames. Das ist das
  gemeldete Phantom.
- Die beiden Fenster ueberschneiden sich **nicht**; es gibt keinen Frame mit
  gleichzeitig `inventoryActive=1` und Blast-114. Deshalb 0 Brett-Zeilen.
- `INV-BLAST obj=114` wird 0-mal geloggt, weil der Druck hinter dem Inventar-Gate
  `if (inventar && !hdInventoryActiveThisFrame) continue;` steht; die Queue selbst
  enthaelt 114 aber (siehe `INVBOARD blast obj114 idx=0 count=6`).

Snapshots (`counts.txt`): `nach_laden`, `offen`, `zu` alle `room=14 inv=0 overlay=0
blast114=0 step26c=0`; `FRAMESTATE inv=1` kommt im ganzen Lauf **nicht** vor.

## Urteil

**Deckt der Fix den Lade-Fall ab? Ja.** Im Ladeabschnitt gibt es 112 Frames mit dem
falschen Pixel-Signal `inventoryActive=1` und keinen Blast-114; es wird **keine**
Brett-Zeile gezeichnet (0). Die leeren Bretter aus dem Melder-Log sind damit
unterdrueckt.

**Zeichnet eine echte Oeffnung per Taste i das Brett weiterhin? Nein, in diesem
Lauf nicht.** Die Taste `i` erreicht den Spielpfad (4x `INVKEY input ... path=key`,
`F=139/270/414/559`) und legt Objekt 114 tatsaechlich in die 8-Bit-Blast-Queue
(276 Frames). Trotzdem entstehen 0 Brett-Zeilen, weil im selben Fenster das
Pixel-Gate `inventoryActive` auf 0 steht (`INVBOARD obj114 ... vis=0`,
0 sichtbare Pixel, obwohl der Blast-Eintrag da ist). Damit ist der Fix fuer diesen Spielstand
**zu streng**: das zweite, weiterhin pixelabhaengige Kriterium
`hdInvBoardDeferred` wird nie wahr, wenn der Blast-Eintrag da ist.

## Codestelle

`scummvm/fork/engines/scumm/gfx.cpp`:

- `hdInvBoardInBlast = true` – **`:3786`** (vor dem Inventar-Gate `:3803`).
- `hdInvBoardDeferred = true` nur unter `inventoryActive && visiblePixels > ...` –
  **`:3400-3441`**.
- Zeichnen nur bei `hdInvBoardDeferred && hdInvBoardSurf && hdInvBoardInBlast` –
  **`:4980`**.
- `INV-BLAST obj=%d` – **`:3912`**, hinter dem Gate `:3803`.

Der Fix `b705a6c8` prueft zwar den echten 8-Bit-Zeicheneintrag (`hdInvBoardInBlast`),
aber das Brett bleibt an `hdInvBoardDeferred` aus derselben Pixelzaehlung gebunden,
die im Lade- und Oeffnungsfall falsch liegt.
