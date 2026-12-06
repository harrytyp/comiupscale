# Befund #47x – Wird Actor 24 (Kostuem 0067) im neuen Melder-Savegame doppelt gezeichnet?

Stand 2026-12-06, Lane `comi-c`, Branch `fix/lane-c47x`, Basis `origin/main` =
`258969a7`. Reine Messung, kein Fix, kein Code-/Build-Aenderung am Zeichenweg.

## Kurzantwort

**Nur einmal pro Ebene.** Das neue Savegame `comi.s15` enthaelt in Raum 14 gar
kein `actor=24 costume=0067`: Actor 24 traegt dort **Kostuem 0068** und wird
**genau einmal je Frame** in der HD-Ebene gezeichnet. `0067` liegt auf den
beiden getrennten Actor-Slots **23 und 26**; das sind zwei echte Huhn-Objekte
der Szene, keine Doppelzeichnung. Der sichtbare Schaden im Screenshot stammt
daher nicht aus einem doppelten `actor=24`-Draw; die Belege dazu unten.

## 1. Was die Spurzeile bedeutet (statisch, `gfx.cpp`)

Die Zeile steht in `scummvm/fork/engines/scumm/gfx.cpp:4341`:

```
if (_hdFrameCount % 30 == 0)
    hdPrintf("costume HIT: actor=%d costume=%04d cel=%d pos=(%d,%d) ...");
```

- Sie steht im Eintrags-Loop von Step 2.6 (`for (ei ...)` ab `gfx.cpp:4146`),
  also **einmal je gezeichnetem HD-Kostuem-Eintrag** (Komplettfigur *oder* je
  Glied), nicht einmal je Frame und nicht je Ebene.
- `actor=` ist der Actor-Index `ai`, `pos=` der HD-Anker `hdCX,hdCY`.
- Sie wird **nur alle 30 Frames** geschrieben (`_hdFrameCount % 30 == 0`).
- Sie betrifft **nur die HD-Ebene**; die 8-Bit-Ebene wird vom normalen
  ScummVM-Actor-Zeichner gemalt und taucht in dieser Zeile nicht auf.
- Mehrere Zeilen im selben Frame sind daher normal: mehrere Glieder desselben
  Actors oder mehrere Actors. Eine Doppelzeichnung ist erst belegt, wenn
  **dieselbe cel desselben Actors** zweimal mit Draw-Aufruf erscheint.

## 2. Zaehlung im Melder-Log (`hd_state.log`)

Skript: `reports/konform/issue47/x/zaehle_47x.py` (Sitzungen werden an jedem
`F=0`-Ruecksprung getrennt; das Log ist ein Append ueber 230 Prozesslaeufe).

```
python3 reports/konform/issue47/x/zaehle_47x.py .agent-runs/new47/hd_state.log
```

| Groesse | Wert |
|---|---:|
| erkannte Sitzungen | 230 |
| Sampled-Frames `(Sitzung,F)` mit mind. einer `costume HIT`-Zeile | 10456 |
| `actor=24 costume=0067`: Frames mit Treffer | 489 |
| davon 1 Zeile / 2 Zeilen | 476 / 13 |
| davon 2 Zeilen mit **gleicher cel** | **0** |
| `actor=24 costume=0070`: Frames / Mehrfachzeilen / gleiche cel | 78 / 0 / 0 |
| `actor=1 costume=0002`: Frames mit Treffer | 8958 |
| davon 2 Zeilen (zwei Glieder, verschiedene cel) | 7070 |
| davon 2 Zeilen mit gleicher cel | 0 |

Die 13 Zweifach-Zeilen von `actor=24 costume=0067` haben **immer verschiedene
cel** (Beispiel Sitzung 13 F=9240: `cel=6` und `cel=49`), das sind zwei Glieder
im per-Limb-Zeichenweg, keine zweite Zeichnung derselben Flaeche.

Die Orchestrator-Zahlen `389` / `161` entstehen, wenn man nur die F-Nummer
ohne Sitzung zaehlt: ueber das ganze Log gibt es 389 **verschiedene
F-Nummern** mit `costume HIT` (weil `F` bei jedem Prozesslauf neu bei 0
beginnt), aber 10456 `(Sitzung,F)`-Paare. Nachgerechnet:

```
grep -ac "^F=[0-9]* costume HIT" .agent-runs/new47/hd_state.log   # Zeilen gesamt
```

## 3. Messlauf mit dem neuen Savegame

`comi.s15` aus `comi.zip` wurde unveraendert in einen Lane-eigenen
Speicherpfad gelegt (`--savepath`, Produktion unberuehrt) und mit
`HD_LOAD_SLOT=15` geladen; `HD_TRACE_DRAW=1` schreibt **jeden** HD-Draw (nicht
nur jeden 30.), `HD_TRACE_ACTORS=1` zusaetzlich alle Actor-Slots.

Aufruf: `bash reports/konform/issue47/x/run_trace.sh`.

Ergebnis (Auszug, vollstaendig in `run_trace/`):

```
WARNING: hd_trace: HD_LOAD_SLOT=15 -> 0 (room 87)
F=0  ROOM CHANGE: entering room 87
F=14 ROOM CHANGE: entering room 14
```

Actor-Slots in Raum 14 direkt nach dem Laden (`HD_TRACE_ACTORS`):

```
F=14 ACTORS i=23 num=80 costume=0067 room=14 visible=1 dup=1
F=14 ACTORS i=24 num=80 costume=0068 room=14 visible=1 dup=1
F=14 ACTORS i=26 num=80 costume=0067 room=14 visible=1 dup=1
```

- **Actor 24 = Kostuem 0068**, nicht 0067.
- `0067` gehoert zu den zwei getrennten Slots 23 und 26 (`dup=1` heisst: noch
  ein anderer Slot traegt dasselbe Kostuem, also zwei echte Huehner).
- HD-Draws mit `costume=0067`: ausschliesslich `actor=26`, jeweils genau eine
  Zeile pro Frame (Actor 23 ist off-screen). Anzahl: 191 Draws ueber 191
  Frames.
- HD-Draws mit `costume=0068`: ausschliesslich `actor=24`, genau eine Zeile
  pro Frame (Komplettfigur, `sameCel`).

```
grep -a "DRAW kostuem .*costume=0067" reports/konform/issue47/x/run_trace/hd_state.log | sed -E 's/.*actor=([0-9]+).*/\1/' | sort | uniq -c
grep -a "DRAW kostuem .*costume=0068" reports/konform/issue47/x/run_trace/hd_state.log | sed -E 's/.*actor=([0-9]+).*/\1/' | sort | uniq -c
```

## 4. Woher der sichtbare Schaden kommt

_Offen bis zur Pixel-/Cel-Pruefung; wird in diesem Lauf ergaenzt._

## Rohdaten

- Zaehlskript: `reports/konform/issue47/x/zaehle_47x.py`
- Zaehlung: `reports/konform/issue47/x/zaehlung_47x.txt`
- Laufskript: `reports/konform/issue47/x/run_trace.sh`
- Melder-Belege (nicht committet): `.agent-runs/new47/hd_state.log`,
  `.agent-runs/new47/comi.s15`, `.agent-runs/new47/melder_status.txt`
