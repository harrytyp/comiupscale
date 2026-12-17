# Build-Skript: fehlende Systempakete sauber melden

Datum: 2026-12-17
Datei: `build/build-all.sh`

## Ausgangslage

Vor der Aenderung stand in `build/build-all.sh` der Abhaengigkeitsblock in Z. 86-98
(im Auftrag als Z. 86-96 bezeichnet):

```bash
if [ "${NO_DEPS:-0}" != "1" ] && [ -x "$(dirname "$0")/install-deps.sh" ]; then
    if ! bash "$(dirname "$0")/install-deps.sh" --check >/dev/null 2>&1; then
        info "Missing build dependencies, installing them now (this asks for sudo once)..."
        bash "$(dirname "$0")/install-deps.sh" || {
            error "Dependency install failed. Run it yourself: bash build/install-deps.sh"
            exit 1
        }
    fi
fi
```

Z. 94 rief `error` statt der in `build/_common.sh:33` definierten Funktion `err` auf.
Bash meldete deshalb zusaetzlich `build/build-all.sh: line 94: error: command not found`;
die eigentliche Ursache (fehlende Pakete) war durch `>/dev/null 2>&1` verdeckt. Mit
`--no-deps` wurde der Block komplett uebersprungen und der Paketcheck nie sichtbar.

## Aenderung

`build/build-all.sh:90-102` liest sich jetzt:

```bash
if [ -x "$SCRIPT_DIR/install-deps.sh" ]; then
    if ! bash "$SCRIPT_DIR/install-deps.sh" --check; then
        if [ "${NO_DEPS:-0}" = "1" ]; then
            err "Missing build dependencies (see above). Run it yourself: bash build/install-deps.sh (or drop --no-deps)"
            exit 1
        fi
        info "Missing build dependencies, installing them now (this asks for sudo once)..."
        bash "$SCRIPT_DIR/install-deps.sh" || {
            err "Dependency install failed. Run it yourself: bash build/install-deps.sh"
            exit 1
        }
    fi
fi
```

Wesentliche Punkte:

- `bash "$SCRIPT_DIR/install-deps.sh" --check` laeuft jetzt immer (auch bei
  `--no-deps`) einmal und seine Ausgabe (`[FEHLT] ...`) bleibt sichtbar.
- Fehlen Pakete und `NO_DEPS=1`, folgt ein `err`-Hinweis auf
  `bash build/install-deps.sh` bzw. `--no-deps` und `exit 1`.
- Fehlen Pakete und `NO_DEPS=0`, wird weiterhin `bash "$SCRIPT_DIR/install-deps.sh"`
  zur Installation aufgerufen; ein Fehler dort endet mit `err ...` und `exit 1`.
- `error` wurde durch `err` ersetzt (jetzt Z. 98).
- `build/install-deps.sh`, `build/_common.sh`, Ziel-Erkennung, Downloads und
  Build-Schritte sind unveraendert.

## Builder-Pruefung

Auf dem Host meldet `bash build/install-deps.sh --check` `[FEHLT] libpng-dev`, Exit 1.
Der Builder prueft:

| Kommando | Erwartung |
| --- | --- |
| `bash -n build/build-all.sh` | Exit 0, keine Syntaxfehler |
| `bash build/build-all.sh native --no-deps` | Exit 1; Ausgabe enthaelt `libpng-dev` und `install-deps.sh`, aber weder `command not found` noch `error` (auch kein `[ERROR]`-Hinweis durch `bash -n`; `err` druckt `[ERROR]`). Kein `sudo`-Aufruf, keine Paketinstallation |
| `bash build/build-all.sh --help` | Exit 0 |

Der Lauf mit `--no-deps` zeigt die `--check`-Ausgabe (`[INFO] Paketmanager: apt`,
`[FEHLT]  libpng-dev`), danach die `err`-Zeile mit `bash build/install-deps.sh` und
`--no-deps`, und beendet sich vor jedem Build-Schritt mit Exit 1.
