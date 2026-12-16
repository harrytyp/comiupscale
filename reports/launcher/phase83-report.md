# Phase 8.3: Alte Einstiege als deprecated markiert

Stand: Coder-Lane `alte-einstiege`, Basis `main` 418b7be9. Keine Builds, keine Tests,
keine Emulator- oder Messlaeufe ausgefuehrt.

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
