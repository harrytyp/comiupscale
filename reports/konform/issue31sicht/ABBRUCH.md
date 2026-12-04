# ABBRUCH – Sichtpruefung Issue #31 (Raum 41)

**Datum:** 2026-12-04 15:05 UTC
**Lane:** `fix/lane-b31`, Basis `origin/main` 11ba08eb
**Ziel:** Sichtpaar 8-Bit/HD fuer Raum 41 ueber `sicht.sh 31 41` erzeugen.

## Vorbedingungen

- `DISPLAY=:99 xdpyinfo` antwortet (X.Org, Version 11.0).
- `pgrep -a scummvm` ist leer.
- Alte Dumps gesichert nach
  `/opt/data/projects/comi-hd/work/dumps/hd_seq_vor31sicht_20261204-150329`,
  `hd_seq` danach neu und leer angelegt.

## Lauf

```
bash /opt/data/projects/comi-hd/autopilot/sicht.sh 31 41
```

Ausgabe des Skripts:

```
rc=124 h=0 r=0
FEHLER: keine Dumps - Aufnahmezeit zu hoch oder Raum nicht erreicht
```

`rc=124` ist der Timeout von `timeout -k 5 90`; es wurden **keine** `h*.ppm` und **keine**
`r*.ppm` geschrieben. `hd_seq` ist nach dem Lauf leer.

Die letzten Zeilen von `/opt/data/local/comi-hd-repo/reports/sicht/31/run.log` (2881 Zeilen):

```
WARNING: CURSORBLIT 1797 t=90003 w=80 h=56 hash=d44230a2!
User picked target 'comi' (engine ID 'scumm', game ID 'comi')...
```

Der Lauf endet bei der Zielauswahl; es folgen keine Raum- oder Aufnahmezeilen. Damit fehlen
`8bit.png`, `hd.png`, `diff.png`, `ausrichtung.txt` und `messung.txt`; eine Messung ist nicht
moeglich.

## Konsequenz

Kein Sichtpaar, keine `meta.json`, kein `index.html`. Es wurde nichts verschoben, nichts
geloescht und nichts am Build oder an Assets geaendert. Abbruch wie im Auftrag vorgesehen,
keine Improvisation.

Hinweis: `BEFUND_31d.md` dokumentiert, dass Raum 41 mit `--boot-param` mit offenem Inventar
betreten wird und die Aufnahme dann ausgeschlossen ist. Ob der jetzige Timeout dieselbe oder
eine andere Ursache hat, ist mit diesem Lauf nicht belegt.
