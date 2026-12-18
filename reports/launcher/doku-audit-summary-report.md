# Doku-Audit-Summary: Status gegen den heutigen Baum

Branch: `doku-audit-summary` von `origin/main` (Basis `4e425788`).
Rolle coder: nur `docs/AUDIT_SUMMARY.md` und dieser Bericht geaendert. Kein Build, kein
`cargo`, keine Emulation, keine Messung. Keine Score-Zahl geaendert.

## Statusabschnitt

Direkt nach dem Kopf in `docs/AUDIT_SUMMARY.md` eingefuegt:

> **Stand 18.12.2026:** zwei Befunde dieser Audit-Fassung sind erledigt
> (config/paths.yaml und setup_wizard/steps/__init__.py gibt es nicht mehr); uebrige
> Empfehlungen Einzelpruefung. Pruefbefehl: `ls config/paths.yaml
> setup_wizard/steps/__init__.py` (beide fehlen).

Der Pruefbefehl `ls config/paths.yaml setup_wizard/steps/__init__.py` meldet heute:

```
ls: cannot access 'config/paths.yaml': No such file or directory
ls: cannot access 'setup_wizard/steps/__init__.py': No such file or directory
```

## Stellen

Die toten Pfade sind im Audittext nicht mehr in Backticks gesetzt; die urspruenglichen
Aussagen, Tabellen und die Nummerierung (1-10) bleiben erhalten und tragen die Markierung
`heute nicht mehr vorhanden (Stand 18.12.2026)`.

| Zeile alt | Zeile neu | Alte Angabe | Markierung |
|---|---|---|---|
| 3-7 (Kopf) | 7 | kein Statusabschnitt | Statusabschnitt mit Stand 18.12.2026 und Pruefbefehl eingefuegt |
| 143 | 145 | `config/paths.yaml` in Config-Audit-Tabelle | `config/paths.yaml — heute nicht mehr vorhanden (Stand 18.12.2026)` |
| 150 | 152 | `setup_wizard/steps/__init__.py` in Config-Audit-Tabelle | `setup_wizard/steps/__init__.py — heute nicht mehr vorhanden (Stand 18.12.2026)` |
| 168 | 170 | `config/paths.yaml` in Abschnitt 3.3 | Aussage erhalten, ergaenzt um `heute nicht mehr vorhanden (Stand 18.12.2026)` |
| 169 | 171 | `setup_wizard/steps/__init__.py` in Abschnitt 3.3 | Aussage erhalten, ergaenzt um `heute nicht mehr vorhanden (Stand 18.12.2026)` |
| 188 | 190 | `config/paths.yaml` in Risikotabelle, Empfehlung "wire it into paths.py or delete it" | Pfad im Impact markiert; Empfehlung als `erledigt: config/paths.yaml ist heute nicht mehr vorhanden (Stand 18.12.2026)` geschlossen |
| 192 | 194 | `setup_wizard/steps/` in Risikotabelle, Empfehlung "implement steps or remove the subpackage" | Pfad im Impact markiert; Empfehlung als `erledigt: setup_wizard/steps/__init__.py ist heute nicht mehr vorhanden (Stand 18.12.2026)` geschlossen |
| 205 | 207 | Empfehlung 4: `Remove config/paths.yaml or wire it into scripts/paths.py.` | Empfehlung erhalten, als `erledigt: config/paths.yaml ist heute nicht mehr vorhanden (Stand 18.12.2026)` geschlossen |
| 209 | 211 | Empfehlung 8: `Either populate or remove setup_wizard/steps/__init__.py.` | Empfehlung erhalten, als `erledigt: setup_wizard/steps/__init__.py ist heute nicht mehr vorhanden (Stand 18.12.2026)` geschlossen |

## Pruefbefehl: Pfadverweis-Scan

Aus Repo-Wurzel gegen den jeweiligen Stand von `docs/AUDIT_SUMMARY.md` (eindeutige
Backtick-Pfade mit `/`, ohne Verzeichnis-Endslash, Platzhalter, Wildcards, URLs und
Kurzschreibweisen wie `.cpp/.h`):

```bash
python3 - <<'PY'
import re, os
text = open('docs/AUDIT_SUMMARY.md').read()
refs = set()
for tok in re.findall(r'`([^`\n]+)`', text):
    if ('/' not in tok or tok.endswith('/') or any(c in tok for c in '*{}<>')
            or '.cpp/.h' in tok or tok.startswith('http') or tok.startswith('harrytyp/')
            or ' ' in tok or '...' in tok):
        continue
    refs.add(tok)
missing = sorted(p for p in refs if not os.path.exists(p))
print(f"Pfadverweise (Backticks, eindeutig): {len(refs)}")
print(f"fehlend: {len(missing)}")
for p in missing:
    print(f"  {p}")
PY
```

Vorher (`HEAD`):

```
Pfadverweise (Backticks, eindeutig): 9
fehlend: 2
  config/paths.yaml
  setup_wizard/steps/__init__.py
```

Nachher (Arbeitsbaum nach dieser Aenderung):

```
Pfadverweise (Backticks, eindeutig): 7
fehlend: 0
```

## Builder-Hinweis

Fuer diese reine Doku-Aenderung ist kein Build oder Emulatorlauf noetig. Der Builder kann
den Pruefbefehl oben, `ls config/paths.yaml setup_wizard/steps/__init__.py` und
`git diff HEAD~1 --stat` pruefen; erwartet werden nur `docs/AUDIT_SUMMARY.md` und
`reports/launcher/doku-audit-summary-report.md`. Die fremden Arbeitsbaum-Aenderungen
(`opencode.json`, `run/`, `scripts/setup_build_env.sh`, `scripts/patches_manifest.txt`,
`reports/konform/issue65b/scummvm_issue65.ini`) wurden nicht angefasst.
