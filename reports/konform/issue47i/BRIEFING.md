# Auftrag: Issue #47 (Nachtrag 12:04) – doppelte Cabana: Engine-Doppelzeichen oder Spielinhalt?

Lane: `/opt/data/worktrees/comi-b`, Branch `fix/lane-b47i` (neu von `origin/main` = `8448a512`, bereits
ausgecheckt). Du bist einer von mehreren Agenten: arbeite nur im Lane-Verzeichnis, committe auf dem
Lane-Branch, pushe nicht, mergest nicht, schliesse kein Issue.
Zeitbudget 25 Minuten: frueher Geruest-Commit, dann Messung. Ein Ziel pro Lauf.

## Ausgangslage (belegt, nicht neu messen)

- `reports/konform/BEFUND_47.md` hat das Huhn-Kostuem 0070 im damaligen Melder-Savegame gemessen:
  386 Frames, je Frame N = M = K = 1 (eine Zeichnung, eine HD-Box, ein Akteur), keine Doppelung.
  Grenze dort: 0 `r*.ppm`, weil `MIN(_screenWidth, vs->w - sdX)` bei `sdX=856` keine positive Breite
  ergibt. 8-Bit-Seite war nur ueber die `8bit=(x,y)`-Felder im Zeichenlog belegt.
- Neuer Melder-Kommentar in #47, 2026-12-06T12:04:41Z (George22x): "This happened randomly in the game.
  I think it is related to the 'chicken bug' as well, so it might happen in other rooms too." Dazu
  Screenshot "double cabana" und drei Anhaenge:
  - Save: https://github.com/user-attachments/files/35936678/comi.zip
  - Trace: https://github.com/user-attachments/files/35936666/hd_state.zip
  - Statusfenster: https://github.com/user-attachments/files/35936669/ScummVM.Status.Window.double.cabana.txt
  Alle drei liefern HTTP 200 (Orchestrator geprueft, 14:18Z). Sie sind noch nicht ausgewertet.

## Ein Ziel

Fuer dieses Savegame klaeren, ob die doppelte Cabana (Strandhuette) ein Doppelzeichen derselben ID
ist (N > K: eine Akteur-/Objekt-ID, mehrere Zeichnungen/Boxen im selben Frame) oder Spielinhalt
(zwei verschiedene IDs). Nur belegen und, falls es ein enger Engine-Fehler im HD-Pfad ist, diesen
einen Fehler beheben. Kein Umbau der Kostuem- oder Objektpipelines.

## Vorgehen

1. Minute 0-5: `reports/konform/issue47i/` anlegen, Anhaenge mit `curl -L` dorthin laden, entpacken,
   `analyze_issue47.py` aus `reports/konform/issue47/` kopieren (`analyze_47i.py`). Geruest-Commit mit
   Briefing-Kopie und `reports/konform/BEFUND_47i.md` (Ausgangsstand). Damit ist die Arbeit gesichert,
   auch wenn der Lauf stirbt.
2. `hd_state.zip` zuerst lesen, ohne das Spiel zu starten: Raum, Frame-Bereich und die doppelt
   gezeichneten IDs aus dem mitgelieferten Log ziehen. Das ist die billigste Spur und kann das Ziel
   allein erfuellen.
3. Eigenen Lauf nur, wenn das Savegame brauchbar ist. Rezept aus `BEFUND_47.md` (Savegame in eigenen
   Savepfad, `--savepath`, `HD_LOAD_SLOT`, `HD_TRACE_DRAW=1`, `HD_DUMP_SEQ=1`, `HD_DUMP_DIR`). Raum per
   `--boot-param` oder FIFO `room N` setzen. Savegame-Anhang nach `reports/konform/issue47i/saves/`.
4. Zaehlen, pro Frame und pro ID: N = DRAW-Zeilen, M = verschiedene `hd=(x,y)`-Boxen, K = verschiedene
   `actor=`/`obj=`-Eigentuemer. Doppelung ist N > K. Dieselbe Zaehlung zusaetzlich ueber die
   `8bit=(x,y)`-Felder. Ergebnis: doppelt in 8-Bit und HD = Spielinhalt; nur in HD = Engine-Fehler.
5. Wenn Zeit bleibt: ein Dump-Paar (`h*.ppm`/`r*.ppm`) im Frame der Doppelung, doppelte Stelle
   zugeschnitten als VORHER/NACHHER-Bild (NEAREST) nach `reports/konform/issue47i/`.
6. Befund nach `reports/konform/BEFUND_47i.md`: Zahlen, Zaehlbefehl, Urteil, Grenzen. Bei
   Spielinhalt bleibt der Code unveraendert, und der Befund sagt das ausdruecklich.

## Werkzeuge

Build im Lane-Verzeichnis ueber den Wrapper (globaler Build-Slot, ccache):
```
bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-b/scummvm/fork/build-x11
```
Lauf (Xvfb `:99` laeuft; vorher `pgrep -x scummvm` pruefen, nur ein ScummVM-Prozess):
```
FIFO=/opt/data/tmp/jev_cmd_comi-b.fifo
rm -f $FIFO && mkfifo $FIFO
cd /opt/data/worktrees/comi-b/run
DISPLAY=:99 JEV_CMD_FIFO=$FIFO HD_TRACE_DRAW=1 HD_DUMP_SEQ=1 HD_EXIT_AFTER=400 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game \
  --savepath=<eigener Savepfad> --boot-param=<Raum> comi
```
FIFO-Kommandos: `click x y`, `rclick`, `inv`, `close`, `useobj N`, `room N`, `dump`.
Stummer Ausstieg (rc=0, keine Ausgabe): erst `pgrep -a scummvm` und `DISPLAY=:99 xdpyinfo` pruefen,
nicht im Code suchen.

## Randbedingungen

- Zwischendateien nur im Lane-Verzeichnis, nie in `/tmp` oder ausserhalb.
- Nichts loeschen. Produktionspack `/opt/data/local/comi-hd-repo/hd/` und
  `release/linux/saves` nicht anfassen; Kandidaten nur unter `reports/konform/issue47i/`.
- Keine Zahl in Commit oder Befund, die nicht mit dem genannten Befehl nachrechenbar ist. Ein negatives
  Ergebnis ist ein vollwertiges Ergebnis.
- Commit mit `git -c user.name=harrytyp -c user.email=125975248+harrytyp@users.noreply.github.com`.
- `scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat` ist im Arbeitsbaum fremd geaendert: nicht
  committen, nicht zuruecksetzen.
