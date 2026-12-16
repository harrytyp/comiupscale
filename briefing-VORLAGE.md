# Auftrag: Issue #<N> – <TITEL>

Lane: `<LANE>`, Branch `<BRANCH>`. ScummVM-Fork mit HD-Remake von COMI.
Du bist einer von mehreren Agenten, die gleichzeitig arbeiten: du arbeitest ausschliesslich im
Lane-Verzeichnis, committest auf dem Lane-Branch, pushst nicht, mergest nicht, schliesst kein Issue.

Das Lane-Verzeichnis ist ein temporaeres Git-Worktree. Nach dem Merge wird es automatisch
entfernt, dein Branch bleibt. Alles Wertvolle muss als Commit auf dem Branch liegen; keine
dauerhaften Dateien, keine grossen Zwischenberichte und keine Rohdumps im Worktree ansammeln.
Lege keine eigenen Worktrees an, loesche keine und wechsle nicht auf `main`.

## Issue-Text (GitHub #<N>)

```
<ISSUE-BODY>
```

## Aufgabe

1. Ursache im Code belegen, nicht vermuten. Bei unklarer Lage erst messen oder Logging ergaenzen.
2. Einen Fix bauen, der nur dieses Issue adressiert.
3. Mit Zahlen vorher/nachher belegen (Logzeilen, Pixelvergleich, Frame-Zahlen). Keine Zahl in die
   Commit-Nachricht schreiben, die ein Nachpruefer nicht mit dem genannten Befehl nachrechnen kann.
4. Befund nach `reports/konform/BEFUND_<N>.md`, Logs und Bilder nach
   `reports/konform/issue<N>/`.
5. Bei Sichtfehlern ein beschriftetes Vorher/Nachher-Bild (NEAREST-Zoom, VORHER/NACHHER) ablegen.
6. Commit mit `git -c user.name=harrytyp -c user.email=125975248+harrytyp@users.noreply.github.com`.

## Werkzeuge

Frisches Worktree: `scummvm/fork/build-x11` ist nicht konfiguriert. Einmal wie in
`references/parallel-lanes.md` beschreiben, danach nur ueber den Wrapper bauen:
Build im Lane-Verzeichnis (Fenster + PNG). Kein neues Build-Verzeichnis, keine
zusaetzlichen Flags. Immer ueber den Wrapper: der nimmt den globalen Build-Slot (flock) und den
ccache, damit parallele Lanes sich nicht die Kerne wegnehmen und identische Uebersetzungen aus dem
Cache kommen:
```
bash /opt/data/projects/comi-hd/autopilot/build-lane.sh <LANE>/scummvm/fork/build-x11
```

Lauf (Xvfb :99 muss laufen, sonst startet der Fork nicht und beendet sich stumm mit rc=0):
```
FIFO=/opt/data/tmp/jev_cmd_<LANE>.fifo
rm -f $FIFO && mkfifo $FIFO
cd <LANE>/run
DISPLAY=:99 JEV_CMD_FIFO=$FIFO HD_CAPTURE_ROOM=<RAUM> HD_DUMP_SEQ=1 HD_EXIT_AFTER=400 \
  <LANE>/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game \
  --boot-param=<RAUM> comi
```
Dumps landen global in `/opt/data/projects/comi-hd/work/dumps/hd_seq/`: vorher wegraeumen
(verschieben, nicht loeschen), nachher die eigenen Bilder nach `reports/konform/issue<N>/` kopieren.
FIFO-Kommandos: `click x y`, `gclick`, `rclick`, `inv`, `close`, `useobj N`, `room N`, `dump`.

Stummer Ausstieg (rc=0, null Ausgabe) heisst: kein Display oder ein alter ScummVM-Prozess laeuft
noch. Erst `pgrep -a scummvm` und `DISPLAY=:99 xdpyinfo` pruefen, nicht am Code suchen.

## Randbedingungen

- Zwischendateien nur im Lane-Verzeichnis, nie in `/tmp` oder ausserhalb: das Werkzeug blockiert
  fremde Verzeichnisse (`external_directory (/tmp/*); auto-rejecting`) und der Lauf endet ohne Commit.
- Nur im Lane-Verzeichnis arbeiten, nur ein ScummVM-Prozess.
- Nichts loeschen, keine Assets aendern ohne Messbeleg davor und danach.
- Performance-Issues: erst Baseline, dann eine Aenderung, dann erneut messen; nur behalten, wenn
  die Zahl besser wird, sonst zuruecknehmen und das schreiben.
- Ergebnis: Fix mit Zahlen, oder Liste der geprueften Kandidaten. Keine Vermutungen.
