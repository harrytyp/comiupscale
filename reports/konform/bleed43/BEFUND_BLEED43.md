# #43 lauffaehig: `edge=bleed` ohne NameError, A/B-Kantenzahl gegen `filter`

Lauf: 13.12.2026, Worktree `comi-b`, Branch `fix/bleed43` (kein Merge, kein Push).
Nur `setup_wizard/pipeline.py` geaendert. Score bleibt Vorarbeit (s.u.).

## Ausgangslage (vorher, belegt)

| Wert | Vorher |
|---|---|
| `git -C scummvm/fork log --oneline -1` | `4c5d275d text-bit52: #36 mit Bit52 neu belegt ...` |
| `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` | `21` |
| `ls hd/objects \| wc -l` | `982` |
| `python3 /opt/data/scripts/score_projects.py` (18:43:35Z) | `COMI: 26 offene Issues, 982 HD-Objekte, 790 fehlende State-Dateien` |
| AST-Scan (Modul-Globals + Builtins bekannt, Comprehension-Variablen ausgenommen) | `step_upscale: ['models_dir']`, `step_alpha_bleed: ['key_transparent']` (`cache/scratch/bleed43/ast_before.json`) |
| `sha256sum hd/objects/*` (982 Dateien, `cache/scratch/bleed43/hd_objects_before.sha256`) | Listen-Hash `12c8c4cfb299b052d7d572fcf3fa62931e8cd071c65096c0a3de0a44c59e6c1a` |

## Fix (`setup_wizard/pipeline.py`, +9/-2 Zeilen)

1. `step_alpha_bleed`: `key_transparent = bool(cfg["alpha"].get("key_transparent", True))`
   (`pipeline.py:229`, analog `keyfill` `:227`; Default `config.py:39`).
   Der Kostuem-Aufruf uebergibt weiterhin `key_transparent=False` (`:286`), unveraendert.
2. `step_upscale`: `models_dir = _p("tools", "realesrgan-ncnn-vulkan-v0.2.0-windows", "models")`
   (`:156`) — derselbe Pfad wie `MODELS_DIR` in `config/upscale/batch_upscale.sh:11`,
   `upscale_objects.sh:14`, `upscale_remaining.sh:36`. Der Kostuem-Zweig ist jetzt per
   `os.path.isdir(models_dir)` gegated (`:160`); fehlt das Verzeichnis, kommt
   `ui.warn("Costume upscale skipped — models directory missing at %s" ...)`
   (`:174-176`) statt NameError. Das doppelte `task_co =` ist auf eine Zeile
   (`:153`) zusammengezogen.

## Nachweis: `step_alpha_bleed` mit `edge=bleed` (genau eine Gruppe, ein Objekt)

Harness `cache/scratch/bleed43/run_bleed.py` (Log `bleed_run.log`, Stats `bleed_result.json`):
echter Pipeline-Code/Backend/Worker, nur `_p("assets", ...)` auf
`cache/scratch/bleed43/assets/...` umgeleitet (Ausgabe gehoert laut Briefing dorthin,
nicht nach `assets/upscaled`/`hd/`); `hd/objects` bleibt die echte, nur gelesene
Referenz. 1x-Quelle (P-Modus, 40x40): `/opt/data/local/comi-hd-repo/.variants/extract/COMI/IMAGES/objects/0015_town-pitcher-object_0000.png`
— in dieser Umgebung liegen die echten 1x-Quellen dort; `assets/extracted/.../objects`
im Haupt-Repo sind bereits HD-grosse Kopien der `hd/`-Dateien (identischer sha256).
Modell per `COMI_MODEL_PATH` (der Override, den `step_alpha_bleed:222` selbst liest):
`models/RealESRGAN_x4plus_anime_6B.pth` aus dem Haupt-Repo; Python aus dessen
`.venv-upscale` (torch 2.14.0+cpu). Der `pyfiglet`-Import in `ui.py` (nur Splash-Logo)
ist im Harness gestubbt.

Ergebnis (Exit 0, kein NameError im Log):

```
✓ objects: 1 written, 0 skipped, 334 alpha pixels differ
  ! Alpha bleed skipped for objects_layers - missing 1x source or 4x alpha reference
  * Costume bleed skipped - extracted costumes or HD reference missing
```

Stats: `files=1, written=1, skipped=0, alpha_diff=334, filled=766, seconds=4.21, backend=local`.
Ausgabe: `cache/scratch/bleed43/assets/upscaled/objects_bleed/0015_town-pitcher-object_0000.png`.

Zusatz: `step_upscale`-Warnzweig isoliert ausgefuehrt (Pfade auf nicht existente
Scratch-Pfade, damit die Background/Object-Shellskripte nichts schreiben):
Exit 0, `ui.warn(... models directory missing ...)`, `returned: True`
(`step_upscale_warn.log`).

## A/B: `bleed` gegen `filter`, dasselbe 1x-Objekt

Filter-Seite (`run_ab.py`, Metriken `ab_metrics.json`): wie der bestehende
`step_alpha`-Pfad (`scripts/add_object_alpha_v5.py`) — rohes 1x-RGB per ESRGAN
hochskaliert (kein Fill, kein Keyfill), Alpha bilinear aus der 1x-Maske.
Bleed-Seite: der frische `step_alpha_bleed`-Output oben (Farben unter Alpha 0
mit der naechsten sichtbaren Farbe gefuellt, Alpha hart aus der HD-Referenz).

| Metrik (160x160) | `edge=bleed` | `edge=filter` |
|---|---:|---:|
| Saum-Pixel `0 < a < 255` | **0** | **2384** |
| Farbe unter `a=0` (RGB != 0) | 9152 | 11072 |
| davon Key-Farbe (Abstand <=20 zu RGB 107,199,27) unter `a=0` | **0** | **10885** |
| davon gruen-dominant (G>R+40 und G>B+40) unter `a=0` | 0 | 11072 |

Lesart: Der Bleed setzt die Farbe unter `a=0` nicht auf Schwarz, sondern auf die
naechste sichtbare Farbe (9152 Pixel bleiben stehen, keine davon Key-Gruen).
Der schaedliche Anteil — Key-Farbe, die der Upscaler/Kompositor in die Kante zieht —
geht von 10885 auf 0, der weiche Alpha-Saum von 2384 auf 0.

Crops (80x80-Ausschnitt oben links, auf Grau kompositiert, 4x): `crop_bleed.png`,
`crop_filter.png`; vollstaendig: `full_bleed.png`, `full_filter.png`
(im Filter-Crop ist der gruene Saum am Henkel sichtbar, im Bleed-Crop nicht).

## Regression (nachher)

| Pruefung | Nachher |
|---|---|
| `python3 -m py_compile setup_wizard/pipeline.py` | Exit 0 |
| AST-Scan beide Funktionen | `step_upscale: []`, `step_alpha_bleed: []` (`ast_after.json`) |
| `sha256sum hd/objects/*` (982) | bitgleich vorher/nachher, `diff` leer, 0 Abweichungen (gleicher Listen-Hash `12c8c4cf...`) |
| `score_projects.py` (18:50:52Z) | unveraendert `26 / 982 / 790` |
| `grep -c getenv .../gfx.cpp` / Fork-Log | `21` / unveraendert `4c5d275d` |

Grenzen eingehalten: nur `setup_wizard/pipeline.py` (kein `config.py` noetig),
kein `engines/scumm/*`, kein neuer Schalter; `hd/objects`, `hd/costumes`,
`config/object_map.json`, `models/` nicht ueberschrieben, nichts geloescht;
neue Dateien nur unter `cache/scratch/bleed43/` und `reports/konform/bleed43/`.

## Offener Folgelauf (ausserhalb dieses Laufs)

Score bleibt ausdruecklich 26/982/790 (Vorarbeit). Der Folgelauf, der die Zahl
bewegt: ein Raum-Paket mit `edge=bleed` bauen, die Kantenzahl oben (2384/10885 -> 0/0)
als Beleg nehmen und #43 schliessen (Issues 26 -> 25).

## Folgelauf Raum 9 (14.12.2026, Branch `fix/bleed43-raum` von `f783acdc`)

Raum 9 ist der von #43 (Ramrod, Treasure Door) und #34 (`0009_cannon-door-keyhole`)
genannte Raum. In `config/object_map.json` haben von den Raum-9-Objekten genau vier
`state_files`: `0009_cannon-door-keyhole_0000`, `0009_cannon-treasure-door_0000`,
`0009_hook-object_0000`, `0009_ramrod-object_0000` (dieselben Namen in `hd/objects`,
`hd/objects_layers` und in den 1x-Quellen `.variants/extract/.../objects` bzw.
`.../objects_layers`). Harness `cache/scratch/bleed43raum/run_bleed43raum.py` (echter
`step_alpha_bleed`, `setup_wizard/pipeline.py:207`, Gruppen `:232-235`, nur
`_p("assets", ...)` auf die neue Scratch `cache/scratch/bleed43raum/raum/` gelenkt,
`hd/` nur gelesen, Modell per `COMI_MODEL_PATH` aus dem Haupt-Repo).

Ergebnis (`raum/result_raum.json`, `raum_run.log`, Exit 0, 23,4 s):

```
objects:         4 written, 0 skipped, 948 alpha pixels differ (filled 7630, 12,19 s)
objects_layers:  4 written, 0 skipped, 856 alpha pixels differ (filled 1196298, 11,20 s)
Costume bleed skipped - extracted costumes or HD reference missing (pipeline.py:292)
```

Ausgabe nur in `cache/scratch/bleed43raum/raum/assets/upscaled/{objects_bleed,objects_layers_bleed}/`
(je 4 Dateien, gleiche Namen/Groessen wie Pack). Kostueme s.u.

### Messung je Datei (wie `run_ab.py`: Saum `0<a<255`, Key Abstand <=20 zu 107,199,27 unter `a=0`)

| Gruppe / Datei | Saum Pack -> Bleed | Key unter a=0 Pack -> Bleed | Alpha verloren/gewonnen |
|---|---:|---:|---:|
| objects 0009_cannon-door-keyhole | 0 -> **0** | 0 -> **0** | 0 / 0 |
| objects 0009_cannon-treasure-door | 0 -> **0** | 81852 -> **0** | 525 / 0 |
| objects 0009_hook-object | 0 -> **0** | 141 -> **0** | 97 / 0 |
| objects 0009_ramrod-object | 0 -> **0** | 26442 -> **0** | 326 / 0 |
| layers 0009_cannon-door-keyhole | 0 -> **0** | 0 -> **0** | 0 / 0 |
| layers 0009_cannon-treasure-door | 0 -> **0** | 79552 -> **0** | 525 / 0 |
| layers 0009_hook-object | 0 -> **0** | 0 -> **0** | 5 / 0 |
| layers 0009_ramrod-object | 0 -> **0** | 24861 -> **0** | 326 / 0 |
| **Summe Raum 9 (8)** | **0 -> 0** | **212848 -> 0** | **1804 / 0** |

Rohdaten: `cache/scratch/bleed43raum/messung_raum9.json` / `.csv` (`measure_raum9.py`).
Lesart: alle 8 Dateien erreichen Saum 0 und Key-Gruen unter `a=0` 0. Ehrlich dazu:
`key_alpha` (`setup_wizard/alpha_bleed.py:28`) stanzt Masken-Palettencyfarben auch im
Inhalt — 1804 Alpha-Pixel gehen gegenueber dem Pack verloren (davon innenliegend:
Tuer 142, Hook 50, Ramrod 80 je Lage), 0 gewonnen. Das ist der aus bleed43b bekannte
Alpha-Verlust (dort 2.323.815 Px auf 115 Dateien); auf Raum 9 klein, aber im Sichtpaar
geprueft (`sicht_raum9.html`: Ramrod/Tuer/Hook/Keyhole aus/an auf Schwarz, dazu
Kantenausschnitt 4x NEAREST; `autopilot/sicht_html.py` existiert im Repo nicht, gebaut
nach Vorlage `cache/scratch/bleed43c/build_sicht_html.py`).

### Kostueme: Schritt greift fuer Raum 9 nicht (Pending statt Close)

Der Kostuem-Zweig (`setup_wizard/pipeline.py:271-292`, Keyfill aus, `key_transparent=False`
per `:286`) wurde getrennt getestet:

- Raum 9: Die 1x-Kostueme der Szene sind `LFLF_0009_AKOS_0025/0026/0028`
  (`scripts/upscale_room9.py:25`). In `extract-fix/costumes` (der vorhandenen
  1x-Kostuem-Extraktion, 13.831 Namen auch in `hd/costumes`) liegen **0** Dateien
  `LFLF_0009_*`; in `hd/costumes` sind es 220/14/2. `assets/extracted/COMI/costumes`
  existiert im Worktree nicht. Daher die Skip-Zeile oben — nachweislich keine Quelle.
- Probe (Harness-Modus `probe`, 3 Dateien `LFLF_0001_AKOS_0001_aframe_0/1/2` aus
  extract-fix): Zweig schreibt `3 written, 0 skipped, 0 alpha pixels differ`, aber der
  Saum bleibt **2108** (Pack 2108), weil bei 4x-Deckung das HD-Alpha kopiert wird
  (`alpha_bleed.py:198-199`); Key-Gruen war in der Probe schon vorher 0.

Grund und Entscheidfrage: `autopilot/decisions/pending/comi-bleed43-kostueme.md`
(10 Zeilen). #43 wird durch diesen Lauf **nicht** geschlossen.

### Regression Raum 9

| Pruefung | Nachher |
|---|---|
| `sha256sum hd/objects/*` (982, `hd_objects_before/after.sha256`) | bitgleich, Listen-Hash `12c8c4cf...` wie vor dem Lauf |
| `hd/costumes/*`, `config/object_map.json` | bitgleich (Listen-Hash Kostueme `6cf77f87...`, object_map `93aaeb3f...`); `models/` existiert im Worktree nicht |
| `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` | `21` (unveraendert, kein neuer Schalter) |
| `python3 -m py_compile setup_wizard/pipeline.py` | Exit 0 |
| `score_projects.py` (11:12Z) | `22 / 982 / 790` unveraendert (kein Schrumpfen) |

Diskrepanz zum Auftrag: #43 ist auf GitHub bereits am 13.12.2026 19:51:29Z geschlossen
worden (bleed43c-Lauf); die offenen Issues stehen deshalb weiter bei 22, nicht 21.
Dieser Lauf schliesst nicht erneut, sondern legt die Raum-9-Zahlen hier und einen
englischen Kommentar an #43 ab (s. Commit-Nachricht) und die Kostuem-Frage als Pending.
