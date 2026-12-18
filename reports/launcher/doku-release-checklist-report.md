# Doku: Release-Checkliste von toten Werkzeugnamen befreien

Branch `doku-release-checklist`, Basis `origin/main` (Kopf `be6fd68e`), Stand 2026-12-18.

## Aenderung

`docs/RELEASE_CHECKLIST.md`:

- Zeile 3: Stand auf 2026-12-18 datiert; Satz ergaenzt, dass die Spalte "erledigt"
  den Stand 2026-11-23 meint, soweit nicht belegt, und am 18.12.2026 nicht neu gemessen wurde.
- Zeile 17 (Konformitaetslauf): toten Verweis auf `harness/konform_sweep.py` entfernt.
  Fuer diesen Sammellauf mit Summenbildung gibt es kein vorhandenes Skript mit derselben
  Aufgabe; deshalb als "Werkzeug fehlt" gekennzeichnet, die vorhandenen verwandten
  Werkzeuge `harness/room_by_room.py` und `harness/final_sweep.py` benannt und den Punkt
  auf **offen** gesetzt (alter Nachweis vom 23.11. nicht nachvollziehbar).

Unveraendert: Abschnitt "Was ein Release enthalten muss" (dort steht `setup.sh`; die Datei
existiert im Repo-Wurzelverzeichnis) und "Was nicht ohne Rueckfrage passiert". Keine
Builds, keine Emulation, keine Messung, kein Release/Tag/Asset angefasst. Offene Punkte
(GUI startet, Fork baut, frischer Clone, Menue-Zustand, Konformitaetslauf) bleiben offen.

## Dateipruefung

| Pfad im Dokument | `ls`-Ergebnis |
|---|---|
| `scripts/pack_manifest.py` | vorhanden |
| `tests/test_pack_manifest.py` | vorhanden |
| `setup_wizard/gui.py` | vorhanden |
| `build/build-all.sh` | vorhanden |
| `setup.sh` | vorhanden (Repo-Wurzel) |
| `harness/room_by_room.py` | vorhanden |
| `harness/final_sweep.py` | vorhanden |
| `harness/konform_sweep.py` | **fehlt** (Verweis entfernt) |
| `scripts/setup.sh` | **fehlt** (im Dokument nicht genannt; im Text stand `setup.sh`, Root-Datei vorhanden) |

`grep -n "konform_sweep\|scripts/setup.sh" docs/RELEASE_CHECKLIST.md` -> 0 Treffer.

## Buchfuehrung

- `git diff --stat` (nur diese Aenderung): `docs/RELEASE_CHECKLIST.md | 4 +-`
- Builder muss nichts bauen; reine Doku-Aenderung. Zu pruefen: `grep`-Kriterium oben und
  `ls` der gelisteten Pfade.
