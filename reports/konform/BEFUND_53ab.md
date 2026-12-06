# BEFUND Issue #53ab: Raum 29 – Inventar aktiv, HD-Brett nicht sichtbar

Lane `comi-c`, Branch `fix/lane-c53ab`, Basis `origin/main` = `dce0fc5a`.
Messung mit dem Lane-Build (`HD_TRACE_INVBOARD=1`, `HD_LOAD_SLOT=99`,
`HD_DUMP_SEQ=1`, Xvfb `:99`, ein ScummVM-Prozess). Kein Umbau des Zeichenwegs.

## Kurzfassung

In Raum 29 ist **Ursache 3** belegt, nicht Ursache 1: `obj114` liegt beim
Oeffnen des Inventars sehr wohl in der Blast-Queue (`idx=0`, `count=5`), aber
`hdInvBoardSurf`/`hdInvBoardDeferred` werden nicht gesetzt. Der Grund ist die
Selbstheilung der Vergleichsvorlage: sie kopiert in Raum 29 das offene Brett in
`_hdCleanBackground`, danach misst `INVBOARD obj114` `vis=0..256` statt
`> need=75520`, `inventoryActive` bleibt 0, und der Overlay in `gfx.cpp:4969`
kommt nie zum Zug.

Kontrolllauf mit `HD_HEAL_SKIP_INV=1` (kein Codefix) bestaetigt denselben Pfad:
`vis=259056 > 75520`, `invActive=1`, `INVBOARD blast obj114 idx=0 count=5`,
`INVBOARD overlay deferred=1 surf=2560x1888 pos=(0,0)`.

## Messungen (vor dem Fix, Build mit Spurzeile)

### Raum 29 ohne Heil-Skip (`room29` → `rclick 320 2`)

Belege: `reports/konform/issue53/ab/prefx_room29_noskip_trace.txt`.

```text
F=1020 INVBOARD obj114 vis=80 sw=640 sh=472 need=75520 invActive=0 invOpen=0 room=29 userPut=120
F=1020 INVBOARD blast obj114 idx=0 count=5 room=29
F=1031 INVBOARD obj114 vis=0 sw=640 sh=472 need=75520 invActive=0 invOpen=0 room=29 userPut=120
F=1031 INVBOARD blast obj114 idx=0 count=5 room=29
```

`INVBOARD overlay` in diesem Lauf: **0 Zeilen**. `INVBOARD blast obj114 idx=0`:
**84 Zeilen** (Frames mit Brett in der Blast-Queue). Damit ist Ursache 1
(Brett nicht in der Blast-Queue) fuer Raum 29 **widerlegt** und Ursache 2
(Overlay an falscher Stelle) gegenstandslos, weil gar kein Overlay gezeichnet
wird.

### Raum 29 mit `HD_HEAL_SKIP_INV=1` (Kontrolllauf, kein Codefix)

Belege: `reports/konform/issue53/ab/prefx_room29_healskip_trace.txt`.

```text
F=953 INVBOARD obj114 vis=259056 sw=640 sh=472 need=75520 invActive=1 invOpen=0 room=29 userPut=120
F=953 INVBOARD blast obj114 idx=0 count=5 room=29
F=953 INVBOARD overlay deferred=1 surf=2560x1888 pos=(0,0) room=29
```

Vor der I-Taste/Rechtsklick ist `INVBOARD obj114 vis=7344`, `invActive=0`; das
Brett erscheint erst nach dem Oeffnen. Der Heil-Skip verhindert also genau die
Kontamination der Vorlage.

## Codepfad

- 8 Bit: Die Blast-Queue wird von `ScummEngine_v6::drawBlastObjects()` /
  `drawBlastObject()` (`scummvm/fork/engines/scumm/object.cpp:1855`, `:1865`)
  gezeichnet; Objekt 114 kommt aus `superBlastObject` (`script_v8.cpp:1266`).
- HD-Spur: `gfx.cpp:3777` liest dieselbe Queue in Schritt 2.5b; die neue
  Spurzeile nach der Schleife schreibt `INVBOARD blast obj114 idx=.. count=..`.
- Sichtbarkeit/Deferred: `gfx.cpp:3425` (Trace) und `:3429ff` setzen
  `hdInvBoardSurf`/`hdInvBoardDeferred` nur, wenn `inventoryActive` und
  `visiblePixels > sw*sh/4`.
- Overlay: `gfx.cpp:4969` verlangt zusaetzlich `hdInvBoardInBlast` (#52c).
- Ursache der falschen Sichtbarkeit: Selbstheilung `gfx.cpp:2143ff`; sie nimmt
  die Vorlage aus dem Bild, wenn mehr als 60 % abweichen, und kopiert dabei das
  offene Brett mit. `HD_HEAL_SKIP_INV` schuetzte bisher nur env-gesteuert.

## Fix

Eng: Die Heilung ueberspringt das offene Inventarbrett jetzt immer, nicht mehr
nur mit `HD_HEAL_SKIP_INV`. Die Brett-Erkennung (`invVerbSlot`, Zeichenstempel,
Pixelmuster `inDiff*2 > inCnt`) bleibt unveraendert. Der #52-Gate
`hdInvBoardInBlast` in `gfx.cpp:4969` bleibt bestehen, also werden Bilder ohne
Blast-Treffer weiterhin nicht mit dem HD-Brett uebermalt.

Nachfix-Vergleichslaeufe (Raum 29 und Raum 14) folgen nach dem Rebuild und
werden unten ergaenzt.
