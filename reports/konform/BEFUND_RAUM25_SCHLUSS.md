# BEFUND Raum-25-Schluss (#27 und #46)

**Ergebnis:** Mit Koljas Entscheidung (`autopilot/decisions/pending/comi-raum25-eintritt.md`,
letzte Zeile: `Frage: #46 und #27 (damit gegenstandslos) schliessen? Ja/Nein: schliessen`)
sind #27 und #46 geschlossen; die offenen Issues sinken von 22 auf 20. Der Beleg
`reports/sicht/raum25-eintritt/BEFUND.md` liegt mit diesem Lauf als eigener Commit
`1e11b513` auf dem Branch `schluss-2746` (Basis `origin/main 9311f6d6`). Kein Code, kein
Schalter und keine Assets wurden angefasst.

## Vorher/Nachher

| Punkt | Vorher | Nachher |
|---|---|---|
| Offene Issues (GitHub, Zaehlung 2026-12-15) | 22 | **20** |
| #27 „The banjo scene (room 25) renders broken“ | OPEN | CLOSED, 1 englischer Kommentar (3 Saetze) |
| #46 „Banjo scene in room 25 is broken in the 8-bit reference as well“ | OPEN | CLOSED, 1 englischer Kommentar (3 Saetze) |
| Beleg `reports/sicht/raum25-eintritt/` | nur untracked in Lane | Commit `1e11b513` |
| Beantwortete pending-Datei | nur untracked in Lane | Commit `1e11b513` |
| Code / `getenv`-Schalter / `hd/` / `config/object_map.json` | unveraendert | unveraendert |
| Regress | Exit 0 in beiden Laeufen | Exit 0 in beiden Laeufen |

## Beleg in je einem Satz

Die Naht sitzt in beiden Eintrittswegen an derselben Raumspalte 640; die
like-for-like h-Naht liegt bei 0,459 (FIFO, Save16) gegen 0,479 (Boot-Param 25), E4 mit-HD
0,454. Die Briefing-Messung r@x296 ist in beiden Laeufen nicht messbar, weil die r-Frames
nur `640 - Kamera` Spalten breit sind. Es wurde nur der vorhandene Beleg committed, kein
Skript und kein Code geaendert.

**Naechster Schritt:** Branch `schluss-2746` nach Review mergen; kein Push und kein Merge in
diesem Lauf.
