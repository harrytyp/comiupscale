# BEFUND Schluss #20 und #31

**Ergebnis:** #31 ist am 2026-12-15 mit einem englischen Kommentar (3 Saetze) geschlossen.
#20 war bei der Live-Abfrage bereits seit 2026-12-13T22:02:56Z `CLOSED` (Schliesskommentar
mit `closes #20` aus `f4329242`); es wurde mit einem kurzen englischen Verifikationskommentar
(3 Saetze) bestaetigt und nicht erneut geschlossen. Die offenen Issues sinken damit live von
**20 auf 19** (nicht auf 18, weil #20 vor diesem Lauf nicht mehr offen war). Die Belege
`reports/konform/BEFUND_20.md`, `BEFUND_31sicht3.md`, `BEFUND_31d.md` und
`BEFUND_31inv0sicht.md` liegen auf `origin/main` (`git ls-files`). Kein Code, kein Schalter
und keine Assets wurden angefasst.

## Vorher/Nachher

| Punkt | Vorher | Nachher |
|---|---|---|
| Offene Issues (GitHub, Zaehlung 2026-12-15) | 20 | **19** |
| #20 „First scrolling room (Melee Island beach) renders everything too large“ | CLOSED seit 2026-12-13 | CLOSED, 1 zusaetzlicher Kommentar EN (3 Saetze) |
| #31 „Sprites are drawn a second time, small, in the upper right, and ships appear twice“ | OPEN | CLOSED (2026-12-15), 1 Kommentar EN (3 Saetze) |
| Belege auf main (`BEFUND_20`, `BEFUND_31sicht3`, `BEFUND_31d`, `BEFUND_31inv0sicht`) | vorhanden | vorhanden |
| Code / `getenv`-Schalter / `hd/` / `config/object_map.json` | unveraendert | unveraendert |
| Regress | Exit 0 | Exit 0 |

## Beleg in je einem Satz

#20: Raum 33 (`danjrbch`) nutzt `scale=4` (Hintergrund 4800x1920 bei Quelle 1200x480,
Komposit 2560x1920), Korrelation 0,948 (Mitteldiff 12,43, 93002 abweichende Pixel); die alte
Formel `bg.w / _screenWidth` (4800/640 = 7) ist durch `bg/room` in `a969258c` ersetzt.

#31: Raum 40 zeigt im sauberen Lauf 59/59 Dumps mit Korrelation 0,863 und genau eine grosse
Schiffflaeche an derselben Stelle, Raum 41 mit `invActive=0` (Frame 60) zeigt 1/1 an
derselben Box, und 120 Frame-Paare enthalten kein Frame mit zusaetzlicher Schiffsflaeche.

**Naechster Schritt:** Branch `schluss-20-31` nach Review mergen; kein Push und kein Merge in
diesem Lauf.
