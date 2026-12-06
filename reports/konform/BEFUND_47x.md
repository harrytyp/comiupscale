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
beginnt), aber 10456 `(Sitzung,F)`-Paare. Die `161` liess sich mit dem
gelieferten Log nicht reproduzieren; nach Zaehlung des Skripts erscheint
`actor=24 costume=0067` in 208 verschiedenen F-Nummern, aber in 489
`(Sitzung,F)`-Paaren. Nachrechnen:

```
grep -aoE "^F=[0-9]+ costume HIT" .agent-runs/new47/hd_state.log | grep -oE "[0-9]+" | sort -un | wc -l          # 389
grep -a "^F=[0-9]* costume HIT" .agent-runs/new47/hd_state.log | wc -l                                          # Zeilen
python3 reports/konform/issue47/x/zaehle_47x.py .agent-runs/new47/hd_state.log                                  # 10456 (Sitzung,F)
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

- **Actor 24 = Kostuem 0068**, nicht 0067. Es gibt genau **einen** Slot mit
  `number=24` (`grep -a '^F=14 ACTORS .* number=24 ' ... | wc -l` = 1), also
  auch in der 8-Bit-Ebene nur diesen einen Actor.
- `0067` gehoert zu den zwei getrennten Slots 23 und 26 (`dup=1` heisst: noch
  ein anderer Slot traegt dasselbe Kostuem, also zwei echte Huehner).
- HD-Draws mit `costume=0067`: ausschliesslich `actor=26`, jeweils genau eine
  Zeile pro Frame; Actor 23 wird nie gezeichnet (`DRAWHC ... skip=offscreen`).
  Anzahl: 191 Draws ueber 191 Frames.
- HD-Draws mit `costume=0068`: ausschliesslich `actor=24`, genau eine Zeile
  pro Frame (Komplettfigur, `sameCel`). Der Actor hat `nLimb=1`, also laeuft
  der Complete-Character-Zweig (`gfx.cpp:4040..4062`) und erzeugt **genau einen**
  Eintrag; 1186 Draws auf 1186 Frames, nie zwei.

```
grep -a "DRAW kostuem .*costume=0067" reports/konform/issue47/x/run_trace/hd_state.log | sed -E 's/.*actor=([0-9]+).*/\1/' | sort | uniq -c
grep -a "DRAW kostuem .*costume=0068" reports/konform/issue47/x/run_trace/hd_state.log | sed -E 's/.*actor=([0-9]+).*/\1/' | sort | uniq -c
```

## 4. Woher der sichtbare Schaden kommt

Der sichtbare Unterschied ist **kein zweiter Draw**, sondern ein
**Kostuemwechsel mit Skalierungssprung** von Actor 24 beim Verlassen und
erneuten Betreten von Raum 14. Im Melder-Log (Sitzung 229, letzter
Prozesslauf) ist der Uebergang reproduzierbar:

| Frame | Ereignis | Actor 24 |
|---:|---|---|
| 120–480 | erster Raum-14-Aufenthalt | `costume=0067`, `scl=25`, `blit=41x45`, `hd=(1996,596)` |
| 490 | Raum 13 betreten | – |
| 561 | Raum 14 erneut betreten | – |
| 570+ | nach Rueckkehr | `costume=0068`, `scl=170`, `blit=285x256`, `hd=(1848,1300)` |
| 5400 | **neues Savegame** (`comi.s15`) | `costume=0068`, `cel=3`, `hd=(1848,1300)`, `nLimb=1` |

Das neue Savegame steht also exakt im Zustand nach dem Wechsel
(`F=5400`-Zustand aus Sitzung 229) und wird vom eigenen Lauf identisch
geladen (`F=30 ACTOR: id=24 costume=0068 ... scale=(170,170) ... nLimb=1`).
Der Wechsel 0067 -> 0068 und 25 -> 170 wird von **Skript 88** beim
Raum-14-Wiedereintritt gesetzt (bereits in `BEFUND_47d.md` belegt:
`engines/scumm/script_v8.cpp:830`, `SO_COSTUME`). Das ist Engine-/Skriptzustand,
kein HD-Zeichenfehler.

Die einzelne HD-Flaeche selbst ist ausserdem nicht konstant: Actor 24 wechselt
ueber die cels und damit ueber unterschiedlich grosse, unterschiedlich
verankerte Vollbilder, z. B. `cel=3` surf `428x384` @ `(1848,1300)`,
`cel=7` surf `428x360` @ `(1852,1320)`, `cel=20` surf `536x316` @
`(1928,1364)`. Der Anker springt dabei bis `(4,20)` HD-Punkte und die
Blit-Hoehe zwischen `256` und `210`. Ein solcher Cel-/Skalierungssprung kann
im Einzelbild wie eine Verzerrung wirken; es ist aber immer **dieselbe eine**
Flaeche pro Frame.

Zum frueheren #47b-Befund (Actor 24 mit 0067 im **alten** Zustand): Dort gibt
es tatsaechlich Frames mit **zwei** `actor=24 costume=0067`-Zeilen, aber immer
mit **verschiedener cel** und im per-Limb-Zweig (z. B. Sitzung 170 F=10440:
`cel=6` surf `428x468` @ `(524,592)` und `cel=10` surf `428x436` @
`(520,588)`; beide Dateien sind volle Huhn-Cels). Das ist der einzige
Doppel-Eintrag fuer Actor 24 und 0067 im ganzen Log (13 von 489
`(Sitzung,F)`-Frames), und er tritt **nicht** im neuen Savegame auf:
`comi.s15` laedt Actor 24 bereits als `0068` mit `nLimb=1`. Ein Fix am
Zeichenweg ist durch diesen Lauf nicht belegt.

## 5. Grenzen

- Der 8-Bit-Pixelvergleich fehlt: `HD_DUMP_REF=1` schrieb in Raum 14
  (`xstart=856`, breites Scroll-Bild) **0** `r*.ppm`; das ist derselbe
  bekannte Referenzbreiten-Effekt wie in `BEFUND_47.md`. Die 8-Bit-Seite ist
  hier nur ueber den Engine-Zustand (`nLimb=1`, ein Actor-Slot) belegt, nicht
  ueber Pixel.
- Ein Upstream-Build war nicht Teil dieses Laufs (wie im Auftrag).

## Rohdaten

- Zaehlskript: `reports/konform/issue47/x/zaehle_47x.py`
- Zaehlung: `reports/konform/issue47/x/zaehlung_47x.txt`
- Laufskript Trace: `reports/konform/issue47/x/run_trace.sh`
- Laufskript Bildfolge: `reports/konform/issue47/x/run_dump.sh`
- Spurzeilen: `reports/konform/issue47/x/run_trace/auszug.txt`
- Kostuemwechsel-Belege: `reports/konform/issue47/x/kostuemwechsel.txt`
- Melder-Belege (nicht committet): `.agent-runs/new47/hd_state.log`,
  `.agent-runs/new47/comi.s15`, `.agent-runs/new47/melder_status.txt`
