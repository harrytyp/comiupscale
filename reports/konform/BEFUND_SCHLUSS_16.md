# BEFUND Schluss #16

**Ergebnis:** #16 ist am 2026-12-15 mit einem englischen Kommentar (3 Saetze) geschlossen.
Der Fix liegt bereits auf `origin/main` (`8b3a592f`, Basis `e30956af`, Ancestor von
`main`), die Belege `reports/konform/BEFUND_16.md` und `reports/sicht/16/meta.json` sind
auf `main` getrackt. Die offenen Issues sinken live von **18 auf 17**. Kein Code, kein
`getenv`-Schalter (21 unveraendert) und keine Assets wurden angefasst.

## Vorher/Nachher

| Punkt | Vorher | Nachher |
|---|---|---|
| Offene Issues (GitHub, Zaehlung 2026-12-15) | 18 | **17** |
| #16 „World assets rendered incorrectly (treasure room: pouch, background after picking up diamond)“ | OPEN, 1 Kommentar EN | CLOSED (2026-12-15), 1 zusaetzlicher Kommentar EN (3 Saetze) |
| Fix auf main | `8b3a592f` (Ancestor von `main`) | unveraendert |
| Fix-Stellen | `scummvm/fork/engines/scumm/gfx.cpp:2211`, `:2857` | unveraendert |
| Belege auf main (`BEFUND_16.md`, `reports/sicht/16/meta.json`) | vorhanden | vorhanden |
| Diamant-Rechteck (vorher/nachher) | 1627/2304 Pixel (>25) | 0/2304 Pixel |
| Beutel | nicht reproduzierbar (HD Faktor 4,00, Versatz 0,0) | unveraendert |
| Raum | Issue nennt Raum 9 (Kanonenkammer); Schatzraum ist Raum 12 (`0012_treasure.png`) | unveraendert |
| Code / `getenv`-Schalter / `hd/` / `config/object_map.json` | unveraendert | unveraendert |
| Regress | Exit 0 | Exit 0 |

## Beleg in je einem Satz

Fix: Raumobjekte mit `whereIsObject() != WIO_ROOM` werden in beiden Paessen uebersprungen
(`gfx.cpp:2211` Maske, `gfx.cpp:2857` HD-Textur), sodass ein aufgenommenes Objekt weder
als 8-Bit-Maske noch als HD-Textur stehen bleibt.

Diamant: Im Rechteck `(192,328,24x24)` des Schatzraums 12 fiel die Abweichung vom
HD-Hintergrund (`bg_0012.png`) von 1627/2304 Pixeln (>25) auf 0/2304.

Beutel: Das 8-Bit-Rechteck `(168,320,64x40)` ist exakt die Roh-Cel `_0000` (MAD 0,00);
HD zeichnet bei `(672,1280)` mit `256x160`, also Faktor 4,00 mit Versatz 0,0, kein
Positions- oder Massstabsfehler reproduzierbar.

**Naechster Schritt:** Branch `schluss-16` nach Review mergen; kein Push und kein Merge in diesem Lauf.
