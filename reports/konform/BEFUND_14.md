# Befund Issue #14 — Erster Asset-Auftritt ruckelt

Status: Messung laeuft (Geruest und Messcode committet).

## Aufbau der Messung

- `HDAssetManager::loadBackground`: loggt `hdperf: lade hintergrund room=… ms=… w=… h=… cache=kalt`.
- `HdObjectManager::loadObject` / `getObjectSurface`: loggt `hdperf: lade objekt obj=… room=… state=… ms=… call=<Aufrufstelle> cache=kalt`.
- `HdCostumeManager::loadCostume`: loggt `hdperf: lade kostuem akos=… frame=… ms=… call=<Aufrufstelle> cache=kalt`.
- Frame-Zeit: bestehende Zeile `hdperf: bildzeit … max … ms …` (30 Runden) plus `hdperf: komposition gesamt …`.
- Logs: `reports/konform/issue14/`.

## Baseline Raum 10 (Kanonen-Szene, Skelett-Boote)

Erster Auftritt (Cache kalt):
- Frame-Zeit betroffener Frame: TBD
- Summe Dekode-ms im Renderpfad: TBD

Zweiter Auftritt (Cache warm):
- Frame-Zeit betroffener Frame: TBD
- Summe Dekode-ms im Renderpfad: TBD

## Fix

TBD

## Vorher/Nachher

TBD

## Nachrechnen

Befehle und Logdateien: TBD
