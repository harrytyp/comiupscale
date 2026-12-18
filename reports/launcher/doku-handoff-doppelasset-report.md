# Bericht: Herkunft der Werkzeuge in `docs/HANDOFF-doppelasset.md`

Branch: `doku-handoff-doppelasset`
Basis: `4e425788` (enthält `56f5364c`)
Geändert: nur `docs/HANDOFF-doppelasset.md` und dieser Bericht.

## Tabelle der 4 Werkzeugstellen

| Zeile | Pfad | Existiert | Ort / Herkunft |
|---|---|---|---|
| 10 | `harness/guybrush_braunsaum_entfernen.py` | ja (1963 Byte) | Projekt-Harness `/opt/data/projects/comi-hd/harness/guybrush_braunsaum_entfernen.py`, nicht im Repo |
| 49 | `harness/magenta_check.py` | ja (2603 Byte) | Projekt-Harness `/opt/data/projects/comi-hd/harness/magenta_check.py`, nicht im Repo |
| 49 | `magenta_orte.py` | ja (1443 Byte) | Projekt-Harness `/opt/data/projects/comi-hd/harness/magenta_orte.py`, nicht im Repo |
| 52 | `scripts/count_obim.py` | ja (1573 Byte) | Repo `scripts/count_obim.py` (versioniert) |
| 52 | `obim_liste.py` | ja (1558 Byte) | Repo `scripts/obim_liste.py` (versioniert, `git ls-files` und `ls scripts/obim*`) |
| 52 | `scripts/dump_dobj.py` | ja (2379 Byte) | Repo `scripts/dump_dobj.py` (versioniert) |
| 54 | `/opt/data/tmp/build_fork_seq.sh` | ja (379 Byte) | Wegwerfdatei `/opt/data/tmp/build_fork_seq.sh`, nicht im Repo |
| 54 | `scripts/install_build.sh` | ja (1365 Byte) | Repo `scripts/install_build.sh` (versioniert) |

Hinweis zur Ausgangslage: Die Vorgabe nannte `obim_liste.py` und `magenta_orte.py` als
fehlend. Beide Dateien existieren jedoch im Arbeitsbaum (und bereits in `56f5364c`):
`scripts/obim_liste.py` (1558 Byte, versioniert) sowie
`/opt/data/projects/comi-hd/harness/magenta_orte.py` (1443 Byte). Sie sind daher
wahrheitsgemäß als Repo- bzw. Projekt-Harness-Werkzeug markiert, nicht als "fehlt".
Keine Werkzeugstelle ist "fehlt".

## Pruefbefehl

```bash
grep -n "harness\|scripts/\|/opt/data" docs/HANDOFF-doppelasset.md
```

### Vorher (4 Stellen)

```text
10:Skript: `harness/guybrush_braunsaum_entfernen.py`
49:`harness/magenta_check.py` (Anteil 8 Bit je Raum), `magenta_orte.py` (Ort im Bild),
52:`scripts/count_obim.py`, `obim_liste.py`, `dump_dobj.py`.
54:Build: `bash /opt/data/tmp/build_fork_seq.sh`, danach `bash scripts/install_build.sh`.
```

### Nachher (4 Stellen, jeweils mit Herkunftsvermerk)

```text
10:Skript: `harness/guybrush_braunsaum_entfernen.py` — Herkunft: Projekt-Harness `/opt/data/projects/comi-hd/harness/guybrush_braunsaum_entfernen.py` (1963 Byte), nicht im Repo.
49:`harness/magenta_check.py` — Herkunft: Projekt-Harness `/opt/data/projects/comi-hd/harness/magenta_check.py` (2603 Byte), nicht im Repo — (Anteil 8 Bit je Raum), `magenta_orte.py` — Herkunft: Projekt-Harness `/opt/data/projects/comi-hd/harness/magenta_orte.py` (1443 Byte), nicht im Repo — (Ort im Bild),
52:`scripts/count_obim.py`, `scripts/obim_liste.py`, `scripts/dump_dobj.py` — Herkunft: Repo `scripts/` (alle drei vorhanden und versioniert).
54:Build: `bash /opt/data/tmp/build_fork_seq.sh` — Herkunft: Wegwerfdatei `/opt/data/tmp/build_fork_seq.sh` (379 Byte, nicht im Repo), danach `bash scripts/install_build.sh` — Herkunft: Repo `scripts/install_build.sh`.
```

## Builder-Pruefung

Kein Build, keine Emulation, keine Messung durchgefuehrt. Zu pruefen: `git diff --stat`
nennt nur `docs/HANDOFF-doppelasset.md` und
`reports/launcher/doku-handoff-doppelasset-report.md`; Befunde, Zahlen und Empfehlungen der
Uebergabe sind unveraendert; obige Pfade und Groessen stimmen mit dem Arbeitsbaum ueberein.
