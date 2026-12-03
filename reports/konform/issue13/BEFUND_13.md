# Befund #13 – renderHDComposite(): Vollbild-Scan und Heap-Churn pro Frame

Basis: `b0a3ed7a` (main), Branch `fix/lane-b13`.
Raum: 44, `HD_EXIT_AFTER=400`, ohne Dumps, Display `:95`.
Erster Commit (`20f2b6cd`) enthaelt nur die Baseline.

## Baseline

Lauf: `reports/konform/issue13/run_baseline/` (Symlinks `game`, `hd`).
Logs: `hd_state_baseline_room44.log`, `run_baseline_room44.log`.

Erreichte Bilder: 400 (`grep -c CURSORBLIT run_baseline_room44.log`).
Letzte 30er-Meldung (F=390) der Komposition:
**146 ms im Schnitt, max 413 ms**. Ueber alle 13 Meldungen (F=30..390):
Mittel 169,2 ms, Median 165 ms, groesster Einzel-Maximalwert 798 ms
(F=30, Einschwingen). Bildzeit F=390: **219 ms im Schnitt, max 534 ms, 4,6 FPS**.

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
   sauberen Vorlage abweichen; gemessene Treffer ~110–144 Pixel je Bild
   (`step2.6b ui-overlay: pixels=...`).
2. `actorBBoxMask` ist bereits ein statischer, per `realloc` wiederverwendeter
   Puffer (gfx.cpp:4368-4376), kein `calloc`/`free` pro Frame. Kandidat (a)
   ist damit bereits umgesetzt; es gibt dort keinen Heap-Churn mehr.
3. Die verbleibende dominante Zeit liegt nicht in 2.6b, sondern in Step 2.6
   (Kostuemdekode/-zeichnen), das nicht Gegenstand dieses Issues ist.

Instrumentierter Vorlauf (`run_instr`, nur Zeitmessung um 2.6b, sonst Baseline):
`hd_state_baseline_instr_room44.log`. Ergebnis: 2.6b kostet dort 3–4 ms im
Schnitt, max 18 ms je 30 Bilder.

## Aenderung: Kandidat (b), zeilenweiser Schnellpfad in Schritt 2.6b

`scummvm/fork/engines/scumm/gfx.cpp`, Schritt 2.6b: Vor der pixelweisen
8-Bit-Schleife wird die ganze Zeile per `memcmp` gegen die saubere Vorlage
verglichen. Ist sie gleich, wird die Zeile uebersprungen. Nur abweichende
Zeilen laufen durch die bisherige Pixelpruefung.

Begruendung aus der Baseline: Pro Bild sind nur ~110–144 Pixel geaendert
(`step2.6b ui-overlay: pixels=...`), aber 472 Zeilen x 640 Spalten werden
komplett geprueft. Die allermeisten Zeilen sind unveraendert. Der Schnellpfad
ist verhaltensgleich: Bei `curPix == cleanPix` schreibt die alte Schleife
nichts, und bei ungueltiger Reinposition ueberspringt sie ebenfalls. Eine
komplett gleiche Zeile kann daher gefahrlos ausgelassen werden.

Zusaetzlich traegt die bestehende `step2.6b`-Meldung jetzt ihre eigene Zeit
(Summe/Max je 30 Bilder), damit die Aenderung direkt nachrechenbar ist.

## Vorher/Nachher, gleicher Lauf und gleiche Auswertung

Fairer Paarlauf ohne weiteren ScummVM-Prozess (der erste Baseline-Lauf lief
noch neben einem fremden Prozess und ist oben separat dokumentiert):

| Groesse, F=30..390 | Vorher (`run_baseline_final`) | Nachher (`run_after_final`) |
|---|---|---|
| Step 2.6b, Mittel der 30er-Batches | 2,00 ms | 1,00 ms |
| Step 2.6b, Median der 30er-Batches | 2 ms | 1 ms |
| Step 2.6b, groesster Batch-Maximalwert | 15 ms | 3 ms |
| Komposition gesamt, Mittel | 91,5 ms | 86,8 ms |
| Komposition gesamt, Median | 85 ms | 82 ms |
| Bildzeit, Mittel | 137,1 ms | 130,6 ms |
| Bildzeit, Median | 128 ms | 125 ms |
| Bilder | 400 | 400 |

Die Einsparung liegt eindeutig im adressierten Posten: 2.6b halbiert sich und
der Ausreisser sinkt von 15 auf 3 ms. Der Gesamtdurchsatz sinkt im selben
Paarlauf um rund 3–5 ms (Median 85 -> 82 ms Komposition, 128 -> 125 ms
Bildzeit). Der grosse Rest ist Step 2.6 (Kostueme), das hier nicht angefasst
wurde.

Logs:
`hd_state_baseline_final_room44.log`, `run_baseline_final_room44.log`,
`hd_state_after_final_room44.log`, `run_after_final_room44.log`.

## Bildgleichheit

Ein fester Frame reicht fuer die Kontrolle. `HD_DUMP_AT` nimmt bei gesetzter
Spielzeit `VAR_TIMER_TOTAL`; Laeufe zu verschiedenen realen Zeitpunkten sind
deshalb nicht bildgleich (Baseline gegen Baseline bei `HD_DUMP_AT=60` ergab
Unterschiede in Schritt 2–4, weil die Szene weiterlief). Deshalb wurde der
deterministische erste Frame (`HD_DUMP_AT=0`) verglichen:

```
# vorher: Baseline-Binary, nachher: Binary mit Aenderung
HD_DUMP_STEPS=1 HD_DUMP_FULL=1 HD_DUMP_AT=0 HD_EXIT_AFTER=10 ...
```

Alle vier Composite-Stufen sind pixelgleich:

```
sha256sum run_shot0_a/dumps/hd_step_*.ppm run_shot0_after/dumps/hd_step_*.ppm
cmp run_shot0_a/dumps/hd_step_4_kostueme.ppm run_shot0_after/dumps/hd_step_4_kostueme.ppm
```

| Stufe | SHA-256 vorher = nachher |
|---|---|
| 1_hintergrund | `f38c682d32500763086a5518bf843ba4ce7ac8343445b1de8cb6d2903a8c8851` |
| 2_vordergrund | `62afbbf11ab9a8964d22f2358cb560ec55a4abbb27024ca01d746dd32da8ef4a` |
| 3_objekte | `62afbbf11ab9a8964d22f2358cb560ec55a4abbb27024ca01d746dd32da8ef4a` |
| 4_kostueme (Endstand vor Verb-Overlay) | `60370bcd9f820909a5def3cfeaeba36c627716f25827b4802aefbfe6ceb886ed` |

`cmp` liefert fuer alle vier Stufen keine Ausgabe (Exit 0). Die vollen
PPM-Dumps liegen ungetrackt unter `run_shot0_a/dumps/` und
`run_shot0_after/dumps/`; die Hashzeilen stehen zusaetzlich in
`bildgleichheit_hashes.txt`.

Hinweis: Ein Alternativlauf in Raum 10 wurde verworfen, weil der Prozess nach
F=390 mit SIGSEGV endete; er ist nicht in die Auswertung eingegangen.

## Nachrechenbefehle

```
cd /opt/data/worktrees/comi-b/reports/konform/issue13
python3 - <<'PY'
import re, statistics
for name, path in [("vorher", "hd_state_baseline_final_room44.log"),
                   ("nachher", "hd_state_after_final_room44.log")]:
    b, c, z = [], [], []
    for l in open(path):
        m = re.search(r"step2\.6b ui-overlay: .*zeit (\d+) ms im Schnitt, max (\d+) ms \((\d+) Bilder\)", l)
        if m and int(m.group(3)) == 30:
            b.append((int(m.group(1)), int(m.group(2))))
        m = re.search(r"hdperf: komposition gesamt (\d+) ms im Schnitt, max (\d+) ms", l)
        if m:
            c.append(int(m.group(1)))
        m = re.search(r"hdperf: bildzeit (\d+) ms im Schnitt, max (\d+) ms", l)
        if m:
            z.append(int(m.group(1)))
    print(name, "2.6b mean/median/max", round(sum(x[0] for x in b)/len(b), 2),
          statistics.median(x[0] for x in b), max(x[1] for x in b),
          "| komp mean/median", round(sum(c)/len(c), 1), statistics.median(c),
          "| bild mean/median", round(sum(z)/len(z), 1), statistics.median(z))
PY

grep -c CURSORBLIT run_baseline_final_room44.log   # 400
grep -c CURSORBLIT run_after_final_room44.log      # 400
sha256sum run_shot0_a/dumps/hd_step_*.ppm run_shot0_after/dumps/hd_step_*.ppm
```
