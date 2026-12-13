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
