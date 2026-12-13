# COMI E5 — #66: Einzelfall-Schalter raus, obj 114 über die bestehende Regel

Branch `e5-schalter66` von `fix/lane-issues4` (`aacaed09`), Lane
`/opt/data/worktrees/comi-b`. Keine Issues geschlossen, keine Kommentare
gepostet. Kein Push.

| | Frames | SD-Hintergrund-Frames (`diffHR_bg<0.1`, x8–120/y8–72) | `66MASK obj=114` |
|---|---|---|---|
| vorher (E4, ohne Guard) | 900 | 456 | 456 |
| nachher (E5, Default-Build, ohne Umgebungsvariable) | 872 | **0** | **0** |

Messung nachher: `reports/konform/issue66/measure66.py run_e5 --all` →
`frames=872 sd_bg_frames(diffHR_bg<0.1)=0`, kleinstes `diffHR_bg` aller
Frames 3.42 (kein SD-Frame). Sequenz wie E4 unverändert
(`reports/konform/issue66/run_seq.sh`, neuer Ordner `run_e5/`; das Skript
setzt `HD_66_FIX=0` in der Umgebung, der Code liest die Variable nicht
mehr). Die 872 statt ~910 Frames sind Zeitablauf-Varianz desselben
170-s-Laufs.

## Was geändert wurde

- Der `HD_66_FIX`-Guard (`obj_nr == 114`) aus `aacaed09` ist entfernt;
  `git grep -c HD_66_FIX scummvm/` = 0 (keine Treffer, auch Kommentare
  nicht). Kein neuer Schalter, auch nicht hinter `HD_EBENEN_FIX`.
- Obj 114 wird jetzt erfasst von der Alt-Raum-Prüfung in der
  Maskenschleife, `scummvm/fork/engines/scumm/gfx.cpp:2620`:
  FLOBJs (`fl_object_index != 0`), deren HD-Bild unter einem anderen
  Raum liegt (`findObjectRoom` + `hasObject`,packed state mit Fallback
  state 0), bekommen keine SD-Maske — genau die Alternativraum-Suche,
  die Schritt 2.5 (`gfx.cpp:3330`-Block) für dieselben Objekte schon
  fährt. Für obj 114: `findObjectRoom(114)=3`, `hasObject(114,3,0)=true`
  (`config/object_map.json`: `inventory-bg-object`, nur Raum 3, state 0).

## Warum obj 114 durchrutschte (vor dem Fix)

- `66MASK`-Logs und State-Logs: `obj=114 fl=3 state=0`, 640×472 an (0,0).
  Die Raumzugehörigkeits-Regel (`gfx.cpp:2604`,
  `fl_object_index == 0 && whereIsObject(...) != WIO_ROOM`) greift bei
  `fl=3` nicht. Auch die FLOBJ-Hälfte aus Schritt 2.5
  (`whereIsObject == WIO_INVENTORY`, `gfx.cpp:3310`) greift nicht:
  114 ist weder in der Inventarliste noch `WIO_ROOM`.
- Die HD-Abfrage der Maskenschleife fragte nur den aktuellen Raum
  (`getObjectSurface(114, 30, 0)` = null, weil das Bild in Raum 3
  liegt) — die Stalltür war das fehlende Alt-Raum-Glied, das Schritt
  2.5 für FLOBJs bereits hat.
- Geschlossenes Inventar verwirft die >25%-Sichtbarkeits-Sonde
  normalerweise; im Dialogende Raum 30 (Stuhl) lag die Bilddifferenz
  dauerhaft darüber, das Brett füllte als Vollbild-Maske Schritt 2 und
  zog den Hintergrund auf SD (Figuren blieben HD).

Die engeren Stellen (Inventar-Flag/`_userPut`, `object_map.json`)
wurden nicht angefasst; die Alt-Raum-Prüfung reicht, eine zweite
Messung war nicht nötig.

## Regression

- `harness/regress.py` (Haupt-Repo `/opt/data/projects/comi-hd`,
  Baseline `harness/baseline.json`, Lauf gegen `reports/sicht` dieser
  Lane): Exit 0, „keine Regression" (33 Baseline-Fälle, 36 jetzt, neu
  65/66/67).
- `harness/audit.py` über den neuen Ordner `run_e5`: keine
  Sichtpaare (`hd.png`/`8bit.png`) in Dumps — die Messzahl dieses
  Ordners ist `measure66.py` oben; `audit.py` über `reports/sicht`
  lief oben als Teil von `regress.py`.
- Offen: nichts zu #66. E2s Gegenbefund (Guard ohne Wirkung an seiner
  Messstelle, BEFUND_EBENEN2) bleibt davon unberührt — E4s Sequenz ist
  die hier gefahrene.
