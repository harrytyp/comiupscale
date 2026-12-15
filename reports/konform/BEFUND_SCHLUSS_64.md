# BEFUND Schluss #64

**Ergebnis:** Branch `fix/blitz64` ist konfliktfrei per `--no-ff` in `merge-64` gemergt
(Merge-Commit `a60281dc`, Merge-Basis `3adfbd6f`, Basis von `origin/main` `964cad14`).
Issue #64 ist am 2026-12-15 mit `gh issue close` geschlossen; der vorhandene englische
Fix-Kommentar vom 15.12. 06:42Z bleibt der einzige Kommentar von harrytyp (kein neuer
Kommentar). Die offenen Issues sinken live von **17 auf 16**. Kein neuer Code, kein neuer
`getenv`-Schalter und keine neuen Assets wurden angefasst.

## Vorher/Nachher

| Punkt | Vorher | Nachher |
|---|---|---|
| Offene Issues (GitHub, Zaehlung 2026-12-15) | 17 | **16** |
| #64 „Missing HD texture / low-res flash during cauldron explosion“ | OPEN, 2 Kommentare (1 Fix-Kommentar EN) | CLOSED (2026-12-15), kein neuer Kommentar |
| Fix auf main | nur Branch `fix/blitz64` (`c20cbac0`, `d1415ea2`), Merge-Basis `3adfbd6f` | gemergt in `merge-64`, `a60281dc` |
| Geaenderte Dateien | 5 Dateien, +251/-15 | unveraendert |
| Konstante 4x4-Bloecke (Szene `zap010.san`, Raum 30) | 100,00 % | **26,48 %** (nur Flaechen) |
| `recon` / `normsharp` im Mittel | 0,707 / 0,0390 | **1,649 / 0,0857** |
| Normaler Raum-30-Lauf | — | pixelgleich ausser Timing-Streifen 16-104 px |
| `grep -c getenv gfx.cpp` | 21 | **21** (kein neuer Schalter) |
| Neues `-D` | keins | keins |
| Regress | Exit 0 | **Exit 0** (33 Baseline, 38 jetzt, 5 neu: 19, 30, 65, 66, 67) |

## Belege

Merge: `git merge --no-ff fix/blitz64` konfliktfrei; `git merge-base --is-ancestor
c20cbac0 HEAD` Exit 0; `git show --stat a60281dc` entspricht `BEFUND_64c.md`
(`gfx.cpp` +187, `smush_player.cpp` 23 Zeilen, `BEFUND_64c.md` +56, zwei PNG-Belege).

Fix: `hdScaleSmushFrame()` skaliert SMUSH-Videoframes im HD-Mass (2560x1920) mit
Lanczos3 und Unscharf-Maske (`gfx.cpp:2292`, Aufruf `smush_player.cpp:1461`).

Regress: `python3 /opt/data/projects/comi-hd/harness/regress.py
/opt/data/projects/comi-hd/harness/baseline.json` -> Exit 0, keine Regression.

**Naechster Schritt:** Branch `merge-64` nach Review mergen; kein Push und kein Merge in main in diesem Lauf.
