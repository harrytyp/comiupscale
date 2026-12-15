# BEFUND Schluss #26

**Ergebnis:** #26 ist am 2026-12-15 mit einem englischen Kommentar (2 Saetze) geschlossen.
Der Fix liegt bereits auf `origin/main` (`bfb6a792`, Ancestor von `defd0ace`), die Belege
`reports/konform/BEFUND_26.md` und `reports/konform/issue26/` sind auf `main` getrackt.
Der frische Raum-40-Gegencheck auf `defd0ace` bestaetigt alle drei Messwerte. Es wurde kein
Code, kein `getenv`-Schalter (21 unveraendert), kein `-D` und keine Assets angefasst.

## Vorher/Nachher

| Punkt | Vorher (BEFUND_26, vor `bfb6a792`) | Nachher (frisch auf `defd0ace`, `schluss-26`) |
|---|---|---|
| Fix auf main | `bfb6a792` (Ancestor von `main`) | unveraendert |
| Zweite Flagge `DRAW raumobj obj=836` | 10 Zeilen, 8 Bit `y=-87..-69` (18 px Schwankung) | **0 Zeilen** (Lauf A und B) |
| Flagge im Blast-Pfad `DRAW objekt obj=836` | 82x 383 / 4x 381 / 1x 382, Frame 0: 216 | **87x y=383**, Schwankung **0 px** (Lauf A und B; Frame 0 Kamera-Init y=42) |
| Falsche Ozean-Zeile (ohne `camY`) | 0 Treffer | **0 Treffer** von 30 Bildern (Lauf A und B) |
| Richtige Ozean-Zeile | 48,8 % MAD | 30/30 Bilder, mittleres MAD 2,376, Toleranz-10-Anteil 97,08 % |
| Offene Issues (GitHub) | 16 | **15** |
| #26 | OPEN | **CLOSED** (2026-12-15, 1 zusaetzlicher Kommentar EN) |
| Regress | Exit 0 | Exit 0 (33 Baseline, 38 jetzt, 5 neu) |
| `getenv` in `gfx.cpp` | 21 | 21 |

## Frische Laeufe (Raum 40, aktuelles `main`)

Gebaut mit `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh
/opt/data/worktrees/comi-b/scummvm/fork/build-x11` (`LINK scummvm`, rc=0).
Beide Laeufe identisch, jeweils `rc=0`, `h=30`, `r=30`; `--random-seed=10` waehlt wie im
BEFUND_26-Lauf `windsock-ssw` (`obj=836`).

```
cd <lauf>/ && DISPLAY=:99 HD_CAPTURE_ROOM=40 HD_FIXED_DELTA=20 HD_SCROLL_TEST=1 \
  HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_TRACE_DRAW=1 HD_EXIT_AFTER_SHOTS=30 \
  HD_DUMP_DIR=<lauf>/dumps SDL_AUDIODRIVER=dummy \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=40 --random-seed=10 comi
```

| Lauf | `DRAW raumobj obj=836` | Flaggen-y Blast-Pfad (Frame 1..87) | falsche Zeile | richtige Zeile |
|---|---|---|---|---|
| A | **0** | 383, Schwankung **0 px** | **0** Treffer / 30 Bilder | 30/30 Bilder |
| B | **0** | 383, Schwankung **0 px** | **0** Treffer / 30 Bilder | 30/30 Bilder |

Meerzaehlung: `h*.ppm` (1280x960) gegen `hd/backgrounds/0040_shipcom1.png` (4800x4800),
Kamera `cam.txt` (`camX=0`, `camY` 339..165); richtige Zeile = `camY`, falsche Zeile =
ohne `camY` (`y=0`), Toleranz 10 pro Kanal. Ein Bild zaehlt als Treffer der Zeile, deren
Vergleich naeher liegt (MAD kleiner bzw. Trefferanteil hoeher). Beide Laeufe: falsche Zeile
0 Treffer, richtige Zeile 30 Treffer, mittleres MAD 2,376 gegen 13,370, Trefferanteil 97,08 %
gegen 46,81 %.

## Beleg in je einem Satz

Fix: `superBlastObject` cached jede Objektposition (`script_v8.cpp:1291`), der Objektpfad
liest den Cache (`gfx.cpp:3797`) und zieht die Senkrechte ab (`gfx.cpp:3816`), und der
Scroll-Harness setzt auch `camera.y` (`scumm.cpp:4130`), sodass die Flagge ortsfest bei
`y=383` bleibt und die zweite Kopie verschwindet.

Meer: Die falsche Kamerazeile gewinnt in keinem der 60 frischen Bilder gegen die richtige
Zeile; das Rechteck aus falschem Ozean ist nicht nachweisbar.

**Naechster Schritt:** Branch `schluss-26` nach Review mergen; kein Push und kein Merge in diesem Lauf.
