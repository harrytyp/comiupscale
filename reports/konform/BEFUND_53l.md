# BEFUND 53l – Klick auf das offene Inventarbrett: 8-Bit gegen HD

Branch `fix/lane-b53l`, Basis `origin/main` (`46fc5152`), Messcommit `9d2f5e46`.
Spielstand Slot 99, Raum 14. Ein Linksklick auf die Mitte je eines der vier
sichtbaren Inventarobjekte wird in beiden Modi gemessen.

## Repro (copy-paste, aus dem Repo-Wurzelverzeichnis)

```bash
cd /opt/data/worktrees/comi-b
DISPLAY=:99 xdpyinfo >/dev/null || { echo "kein Xvfb :99"; exit 1; }
pgrep -x scummvm && { echo "alter scummvm laeuft"; exit 1; }

bash reports/konform/issue53/run_53l.sh 8bit   # schreibt points.txt
bash reports/konform/issue53/run_53l.sh hd     # klickt dieselben Punkte

# Tupel nachzaehlen
grep -a 'INVKEY input' reports/konform/issue53/run_53l/8bit/hd_state.log
grep -a 'INVKEY input' reports/konform/issue53/run_53l/hd/hd_state.log

# Klickpunkte und Pixelbeleg
cat reports/konform/issue53/run_53l/points.txt
grep -aE 'PIXELDIFF|DIFF_BBOX|INVOBJ|CONTROL' reports/konform/issue53/run_53l/8bit.stdout
```

Der Lauf ist mit `timeout -k 5 300` begrenzt; `HD_EXIT_AFTER` steht auf
`1000000`, beendet wird nach der Messung per `kill` (SIGTERM). Am Ende
`pgrep -a scummvm` prüfen.

## Messaufbau

- HD: `--config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini`,
  `--path=/opt/data/local/comi-hd-repo/release/linux/game`.
- 8-Bit: lane-lokale `run_53l/8bit.ini` und `run_53l/game8` (Symlinks auf die
  Spieldaten, ohne `hd/`). **Ein bloßes Entfernen von `hd_path=hd` reicht
  nicht**: Der Engine-Init fällt dann auf das Geschwisterverzeichnis `../hd`
  zurück und HD bleibt an (`ScummEngine::init`, scumm.cpp:1011-1032). Deshalb
  zeigt `hd_path` im 8-Bit-INI auf das nicht existierende `run_53l/no_hd`,
  und `--path` zeigt auf `game8`, dessen Elternordner kein `hd/` hat.
  Nur so meldet der Log `HD directory not found, HD mode disabled`.
- Ohne HD-Pack läuft `renderHDComposite()` nicht. Dort wird der `hdPrintf`-
  Puffer geschrieben; ohne Gegenmaßnahme gäbe es im 8-Bit-Lauf weder
  `INVKEY`- noch `INVBOARD`-Zeilen. Der Messcommit ergänzt deshalb
  `HD_LOG_FLUSH` (Flush in `drawDirtyScreenParts`, gfx.cpp) und
  `HD_TRACE_INVVERBS` (Rechtecke der Inventar-Blast-Objekte, object.cpp).
- Das Brett ist nach dem Laden zu. Ein Linksklick auf die leere Brettfläche
  hält es zu; ein Rechtsklick `(320,2)` öffnet es (wie 53k). Vor jedem
  Klickpunkt wird per Rechtsklick erneut geöffnet. Ein Rechtsklick schließt
  das Brett in diesem Aufbau nicht (er öffnet/erhält es, vgl. 53k), deshalb
  wird der geschlossene Ausgangsdump nach dem Laden mit einem Linksklick auf
  die leere Brettfläche erzeugt und der offene nach dem Rechtsklick.

### Klickpunkte aus den 8-Bit-Dumps

Geschlossen/offen: `8bit/closed.ppm` und `8bit/open.ppm` (640x480-X11-Dump).
`PIXELDIFF ndiff=257959`, `DIFF_BBOX x0=4 y0=0 x1=634 y1=464 px=257959`.
Der offene Zustand überdeckt fast den ganzen Schirm; der Pixelunterschied ist
deshalb **eine** zusammenhängende Fläche (das Brett) und trennt die einzelnen
Icons nicht. Deren Rechtecke liefert die Engine selbst als Blast-Objekte
(`where=4`), in beiden Modi identisch:

```text
INVVERB blast obj=114 x=0   y=0   w=640 h=472   (Brett)
INVVERB blast obj=120 x=100 y=180 w=80  h=56    -> Mitte (140,208)
INVVERB blast obj=231 x=190 y=180 w=80  h=56    -> Mitte (230,208)
INVVERB blast obj=118 x=280 y=180 w=80  h=56    -> Mitte (320,208)
INVVERB blast obj=124 x=370 y=180 w=80  h=56    -> Mitte (410,208)
```

An allen vier Mittpunkten unterscheiden sich `closed.ppm` und `open.ppm`
deutlich, d. h. dort liegt im offenen Zustand wirklich ein geändertes
Inventarobjekt. Kontrollpunkt außerhalb der Icons: `(520,100)`. Nachrechnen:

```bash
cd reports/konform/issue53/run_53l/8bit
python3 - <<'PY'
from PIL import Image
import numpy as np
A=np.asarray(Image.open('closed.ppm').convert('RGB')).astype(int)
B=np.asarray(Image.open('open.ppm').convert('RGB')).astype(int)
for n,x,y in [('obj118',320,208),('obj120',140,208),('obj124',410,208),
              ('obj231',230,208),('aussen',520,100)]:
    print(n, (x,y), 'RGBdifferenz', int(np.abs(A[y,x]-B[y,x]).sum()))
PY
```

## Ergebnis (Modus x Klickpunkt x Tupel)

Alle Zeilen sind direkt aus `grep -a 'INVKEY input' ...` nachzaehlbar.

| Modus | Punkt | (x,y) | INVKEY-Tupel |
|---|---|---|---|
| 8bit | obj118 | (320,208) | `area=2 val=0 mode=1 script=32` |
| 8bit | obj120 | (140,208) | `area=2 val=0 mode=1 script=32` |
| 8bit | obj124 | (410,208) | `area=2 val=0 mode=1 script=32` |
| 8bit | obj231 | (230,208) | `area=2 val=0 mode=1 script=32` |
| 8bit | Kontrolle aussen | (520,100) | `area=2 val=0 mode=1 script=32` |
| HD | obj118 | (320,208) | `area=2 val=0 mode=1 script=32` |
| HD | obj120 | (140,208) | `area=2 val=0 mode=1 script=32` |
| HD | obj124 | (410,208) | `area=2 val=0 mode=1 script=32` |
| HD | obj231 | (230,208) | `area=2 val=0 mode=1 script=32` |
| HD | Kontrolle aussen | (520,100) | `area=2 val=0 mode=1 script=32` |

Zählprobe:

```text
8bit/hd_state.log: 18x "INVKEY input"  -> 11x area=2 val=0 mode=1 script=32, 7x mode=2
hd/hd_state.log:   15x "INVKEY input"  -> 10x area=2 val=0 mode=1 script=32, 5x mode=2
```

Die Mehrzahl gegenüber den fünf Klickpunkten sind die Rechtsklicks zum Öffnen
(`mode=2`); jeder Linksklick erzeugt zwei identische `INVKEY input`-Zeilen.
Keine Zeile hat eine andere Area (kein `area=3`, kein Inventar-Tupel).

## Urteil

**(a)** 8-Bit und HD liefern auf diesem Spielstand für alle vier
Inventarobjekt-Mittelpunkte und den Kontrollpunkt dasselbe Tupel
`area=2 val=0 mode=1 script=32`; damit gibt es hier keinen HD-Regressionsbeleg,
und #53 beruht auf einem anderen Spielstand/Raum (oder auf der Reaktion von
Skript 32, nicht auf der Klickweiterleitung).

Der v8-Pfad verzweigt in `ScummEngine::checkExecVerbs`,
`scummvm/fork/engines/scumm/verbs.cpp:715`:
`kSceneClickArea` (2) für die Szene, `kVerbClickArea` (1) für ein Verb.
`kInventoryClickArea` (3) wird für Mausklicks nur im v2-Pfad benutzt
(`verbs.cpp:784` und `verbs.cpp:810`, `checkV2Inventory`). COMI ist v8 und
erreicht diese Inventar-Area über einen Mausklick gar nicht; `area=2` ist dort
strukturell, nicht HD-spezifisch.

## Offene Frage

Ob Skript 32 nach dem `area=2`-Klick den Treffer auf Objekt 118/120/124/231
selbst auswertet und das Item auswählt, ist mit dieser Messung nicht belegt;
untersucht wurde nur die Weiterleitung des Klicks. Zu klären bleibt außerdem,
ob #53 in einem anderen Raum/Spielstand (z. B. mit anderem Inventar-Zustand)
reproduzierbar ist.

## Anmerkungen

- Der HD-Lauf endete beim Teardown mit `free(): invalid next size (normal)`
  (rc=134), nachdem alle Messzeilen bereits geschrieben waren; es ging keine
  Messung verloren. Der 8-Bit-Lauf endete mit rc=0. Nach beiden Läufen war
  `pgrep -a scummvm` leer.
- Keine Spiel- oder HD-Assets wurden getauscht; der Produktionspack `hd/`
  blieb unberührt. Rohdaten/Logs liegen unter
  `reports/konform/issue53/run_53l/`.
