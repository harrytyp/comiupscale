# Phase 8.3: Alte Einstiege als deprecated markiert

Stand: Coder-Lane `alte-einstiege`, Basis `main` 418b7be9. Build-/Pruefprotokoll
siehe Abschnitt "Builder-Pruefung".

## Hinweise in den vier Dateien

| Datei | Hinweis | Zeile | Umfang |
|---|---|---:|---|
| `setup.sh` | Kopfkommentar in Bash-Syntax | 4-6 | nur Kommentar, keine Logik geaendert |
| `scripts/install.sh` | Kopfkommentar in Bash-Syntax | 2-4 | nur Kommentar, keine Logik geaendert |
| `setup.py` | Docstring (Modul-Docstring, CRLF erhalten) | 8-10 | nur Docstring, keine Logik geaendert |
| `setup_wizard/gui.py` | Docstring (Modul-Docstring) | 4-6 | nur Docstring, keine Logik geaendert |

Wortlaut je Datei: "Deprecated: Der Nutzerweg ist der Launcher (`launcher/`). Dieses
Skript bleibt als Entwickler-Wrapper erhalten und wird nicht mehr als Nutzerweg gepflegt."
(Dateinamensbedingt als `#`-Kommentar bzw. Docstring-Text; in `setup.py` mit `\r\n`.)

## README.md

- Abschnitt `### 2. Install the HD Textures` (ab Zeile 65): Launcher (`launcher/`) zuerst
  als Nutzerweg genannt; `scripts/install.sh` und `python setup.py` als Entwickler-Wrapper
  gekennzeichnet. Kein Link auf `docs/LAUNCHER.md`, keine neuen Funktionen beschrieben.
- Dateitabelle (ab Zeile 429): neue Zeile `launcher/` als "User path: Launcher" vor
  `setup.sh`; `setup.sh` als Entwickler-Wrapper ohne Nutzerweg-Anspruch umgetextet.

## Diff-Umfang

Geaendert wurden ausschliesslich:
- `setup.sh` (+4 Zeilen Kommentar)
- `scripts/install.sh` (+3 Zeilen Kommentar)
- `setup.py` (+4 Zeilen Docstring, CRLF)
- `setup_wizard/gui.py` (+4 Zeilen Docstring)
- `README.md` (Text und Tabellenzeile)
- diese Berichtsdatei

Keine ausfuehrbare Zeile in den vier Dateien geaendert, nichts entfernt, keine zweite
Pipeline angelegt. Fremde Aenderung `scripts/setup_build_env.sh` sowie untracked
`opencode.json`/`run/` wurden nicht angefasst und nicht committet.

## Vom Builder zu pruefen

- `bash -n setup.sh` -> Exit 0
- `bash -n scripts/install.sh` -> Exit 0
- `python3 -m py_compile setup.py setup_wizard/gui.py` -> Exit 0
- `bash scripts/install.sh --trocken --ziel /tmp/xx` laeuft wie vorher
- `git diff` enthaelt keine ausfuehrbaren Aenderungen in den vier Dateien; `setup.py`
  hat weiterhin CRLF-Zeilenenden.

## Builder-Pruefung

Geprueft auf `alte-einstiege` (9f4b368c) im Build-Slot-Worktree, freier Platz `/opt/data`
5,3 GB, kein ScummVM-Prozess.

| Pruefung | Ergebnis |
|---|---|
| `bash -n setup.sh` | Exit 0 |
| `bash -n scripts/install.sh` | Exit 0 |
| `python3 -m py_compile setup.py setup_wizard/gui.py` | Exit 0 (keine Spuren committet) |
| `bash scripts/install.sh --trocken --ziel /tmp/xx` | Exit 2, `Bitte --spiel angeben (Ordner mit COMI.LA0).` |
| `bash scripts/install.sh --holen --trocken --ziel /tmp/xx` | Exit 0 bei vollstaendigem Ziel, Exit 1 bei leerem Ziel, kein Download; 4 Pakete und 3 Aenderungspakete nur geplant |
| `make -j1` in `scummvm/fork/build-x11` (Haupt-Repo auf `main`, nichts im Slot konfiguriert) | Exit 0 |

Zeilenangaben stimmen mit dem Branch-Stand ueberein (`setup.sh` 4-6, `scripts/install.sh`
2-4, `setup.py` 8-10, `setup_wizard/gui.py` 4-6, `README.md` ab 65 und ab 429);
`setup.py` hat weiterhin 203 CRLF-Zeilenenden. Diff `main...alte-einstiege` umfasst nur
die sechs oben genannten Dateien. `launcher/` steht in `README.md` vor den Skripten, es
gibt keinen Link auf `docs/LAUNCHER.md`.

Offener Punkt: Der im Auftrag genannte Aufruf ohne `--spiel` und ohne `--holen` endet
mit Exit 2, weil `scripts/install.sh:248` `--spiel` verlangt. Das ist unveraendertes
Verhalten von `main` und keine Regression dieses Branches; die Trockenpruefung ist ueber
`--holen --trocken` abgedeckt. Die ausfuehrbare Logik wurde nicht geaendert.
