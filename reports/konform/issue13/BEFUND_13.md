# Befund #13 – renderHDComposite(): Vollbild-Scan und Heap-Churn pro Frame

Basis: `b0a3ed7a` (main), Branch `fix/lane-b13`.
Raum: 44, `HD_EXIT_AFTER=400`, ohne Dumps.

## Baseline (vor jeder Aenderung)

Lauf: `reports/konform/issue13/run_baseline/` (Symlinks `game`, `hd`), Logs:
`hd_state_baseline_room44.log`, `run_baseline_room44.log`.

Nachrechnen:

```
cd /opt/data/worktrees/comi-b/reports/konform/issue13
grep 'hdperf: komposition gesamt' hd_state_baseline_room44.log
grep 'hdperf: bildzeit' hd_state_baseline_room44.log | tail -3
grep -c CURSORBLIT run_baseline_room44.log
```

Erreichte Bilder: 400 (`grep -c CURSORBLIT`).
Letzte 30er-Meldung (F=390) der Komposition:
**146 ms im Schnitt, max 413 ms**. Ueber alle 13 Meldungen (F=30..390)
liegt die mittlere Batch-Zeit zwischen 138 und 278 ms, der groesste
Einzel-Maximalwert bei 798 ms (F=30, Einschwingen). Bildzeit F=390:
**219 ms im Schnitt, max 534 ms, 4,6 FPS**.

| Groesse (F=390, 30 Bilder) | Baseline |
|---|---|
| Komposition gesamt | 146 ms im Schnitt, max 413 ms |
| Bildzeit | 219 ms im Schnitt, max 534 ms (4,6 FPS) |
| Hintergrund (Schritt 1) | 3 ms im Schnitt, max 8 ms |
| Vordergrund (Schritt 2) | 2 ms im Schnitt, max 6 ms |
| Objekte+Kostueme+Schrift | 132 ms im Schnitt, max 390 ms |
| davon Step 2.6 Kostueme | 125 ms |
| Step 2.5 Objekte | 0 ms |

## Stand des Codes zu den drei Issue-Hotspots

Der Issue-Text beschreibt den Stand vor Commit `36584f11`
("P1+P2+P4: Optimize Step 2.6b — 8-bit scan, static bbox mask,
pre-computed palette"), der bereits in `b0a3ed7a` enthalten ist:

1. Schritt 2.6b scannt bereits nur die 8-Bit-Ebene und nur Pixel, die von der
   sauberen Vorlage abweichen; gemessene Treffer ~110–141 Pixel je Bild
   (`step2.6b ui-overlay: pixels=...`).
2. `actorBBoxMask` ist bereits ein statischer, per `realloc` wiederverwendeter
   Puffer (gfx.cpp:4368-4376), kein `calloc`/`free` pro Frame.
3. Die verbleibende dominante Zeit liegt nicht in 2.6b, sondern in Step 2.6
   (Kostuemdekode/-zeichnen), das nicht Gegenstand dieses Issues ist.

Damit ist Kandidat (a) aus dem Auftrag bereits umgesetzt. Die Baseline wird
hier festgehalten; die naechste Aenderung wird gegen diese Zahlen gemessen.
