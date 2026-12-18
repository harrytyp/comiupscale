# Offene Fehler aus der Sichtprüfung (Priorität, mit Fundstellen)

Diese vier Fehler hat die Einzelbild-Messung nicht gefunden. Sie brauchen Bildfolgen
und einen Vergleich der Ebenen-Offsets, nicht ein Bildpaar.

## 1. Gemischte Szene in der Banjo-Sequenz

**Status (geprueft 17.12.2026 gegen origin/main 954aeb9b): behoben** — Commit `3109d2f8` (21.10.2026) zieht die HD-Komposition bei laufender SMUSH-Zwischensequenz vor jeder HD-Ebene zurueck: `scummvm/fork/engines/scumm/gfx.cpp:2560-2563` (zusaetzlich `:2742-2743`, Begruendung `:2550-2553`).

Symptom: Banjo-Modell in HD, dahinter ein kaputter Himmel, davor eine Spielszene am
Hotel — zwei Szenen in einem Bild.

Verdacht: waehrend einer Sequenz wird der HD-Hintergrund des Raums weiter gezeichnet,
obwohl das Spiel gerade einen anderen Hintergrund zeigt (Video oder Sonderbild). Der
Hintergrund wird nur in `ScummEngine::initRoomSubBlocks`/`room.cpp:318` beim Raumwechsel
getauscht, nicht bei einem Szenenwechsel innerhalb des Raums.

Fundstellen: `room.cpp:310-340` (Laden je Raum), `gfx.cpp` `renderHDComposite` Step 1
(Hintergrund-Kopie mit `camX/camY`).

## 2. Streifen-Offsets statt einem Kamera-Offset

**Status (geprueft 17.12.2026 gegen origin/main 954aeb9b): behoben** — Commit `bb5b2032` (24.10.2026) ersetzt den festen Offset `vs->xstart * scale` durch `hdWindowLeft()` mit Pruefung von Streifenring und Kameraposition: `scummvm/fork/engines/scumm/gfx.cpp:2058-2074`, benutzt fuer `sdLeft`/`camX` in `gfx.cpp:2782-2783`; die senkrechte Achse (Raum 82) liefern `sdTop`/`camY` in `gfx.cpp:2797-2799` (Commits `70b540f3`, `39326ce3`).

Symptom: In Raum 41 fehlt der Querbalken ueber dem Wasser und die Wasserkante franst
aus; in Raum 82 scrollt das Wasser mit, waehrend es im Original stillsteht.

Ursache: ScummVM setzt den Hintergrund bei V7+ aus Streifen zusammen, die sich getrennt
verschieben koennen (`Gdi::_scrollFeedStrips`, `scrollScreen`). Die HD-Komposition nutzt
genau einen Offset fuer den gesamten Hintergrund (`vs->xstart * scale`).

## 3. Flimmern: 8-Bit-Rueckfall unter Cutscenes

**Status (geprueft 17.12.2026 gegen origin/main 954aeb9b): behoben** — Commit `3109d2f8` (21.10.2026) setzt bei fehlendem HD-Cel einer Figur mit HD-Kostuem `hdActorDrawn[ai & 0xFF] = 2` statt den 8-Bit-Rueckfall zuzulassen: `scummvm/fork/engines/scumm/gfx.cpp:4653-4654` (Begruendung `:4649-4652`, Schutz in Step 2.6b `:5550`).

Symptom: Guybrush flackert in 8 Bit unter einer Sequenz, in der er nicht sichtbar sein soll.

Ursache: der Rueckfall zeichnet die 8-Bit-Figur, wenn fuer das aktuelle Cel kein HD-Bild
vorliegt (`hdActorDrawn`, Step 2.6 in `gfx.cpp`). In einer Sequenz wechselt das Cel jedes
Bild, also hat ein Bild ein HD-Cel und das naechste nicht.

Regel: hat eine Figur ueberhaupt ein HD-Kostuem, darf kein 8-Bit-Rueckfall greifen.

## 4. Loecher innerhalb der Segel

**Status (geprueft 17.12.2026 gegen origin/main 954aeb9b): behoben** — Commit `3109d2f8` (21.10.2026) schliesst Alpha-Loecher in den Texturen (`hdFillAlphaHoles`, nur von mindestens zwei deckenden Seiten umgeben, Rand bleibt): `scummvm/fork/engines/scumm/hd_costume_manager.cpp:850` (Aufruf `:1015`) und `scummvm/fork/engines/scumm/hd_object_manager.cpp:129` (Segel sind Raumobjekte, Aufruf `:519`).

Symptom (Sichtpruefung): die Segel sind innen loechrig, nicht am Rand beschnitten.

Ursache: die Rueckholung des Hintergrunds an durchsichtigen Kostuem-Pixeln (eingebaut fuer
Raum 89, Figur unter dem grossen Hand-Kostuem) greift auch INNEN in einer zusammenhaengenden
HD-Flaeche. Ueberall dort, wo das 8-Bit-Bild an dieser Stelle keinen Vordergrund erkennt,
wird ein Loch in die HD-Flaeche gestanzt.

Richtig: die Rueckholung darf nur am AEUSSEREN Rand einer HD-Flaeche greifen. Vor dem
Stanzen pruefen, ob das Pixel von geschlossener HD-Flaeche umgeben ist ("ist es ein
Randpixel?"), und nur dann durchlassen. Das trennt "Figur unter dem Kostuem retten" von
"Loecher ins Segel stanzen".

## Was am Pruefstand fehlt

Die Werkzeuge fuer Bildfolgen, Flimmer-Mass und Ebenen-Vergleich stehen seit Merge
`b520f8a2` (Commit `23f8747e`) bereit: `harness/bildfolge.py:1-33` rechnet Flimmern und
Streifenversatz auf h/r-Bildfolgen (`:296-305`), `harness/seq_metrics.py:1-27` ist der
duenne Wrapper, der `<run-ordner>/seq_metrics.csv` und `<run-ordner>/seq_metrics.json`
schreibt; belegt in `reports/konform/BEFUND_BILDFOLGE_ZUSAMMEN.md:1-56`.
`harness/room_by_room.py` vergleicht daneben weiterhin ein Bildpaar je Raum.

Offen ist die Messung selbst: Beide Werkzeuge rechnen auf vorhandenen Bildfolgen. Ob die
zu messenden Raeume mit mindestens 30 Bildern vorliegen, ist eine separate Messung.
