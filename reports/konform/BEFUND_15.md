# BEFUND 15 – Inventarsymbole bluten ins Spiel, Kostueme ueber dem Inventarbrett

**Stand:** Branch `fix/lane-a15` auf `d68ecd9f` (`origin/main` ist seit dem Auftrag um #35
weitergezogen; der im Auftrag genannte Stand `bfb6a792` ist Vorfahr, #37 ist enthalten).
Gemessen mit dem eigenen Binary `scummvm/fork/build-x11/scummvm` auf Display `:97`.

## Ergebnis

- **Symptom 2 (Kostueme ueber dem Inventarbrett) ist nicht mehr da.** #37 zeichnet das Brett
  in Schritt 2.6c nach Schritt 2.6. Im offenen Lauf liegen 16 von 16 Aufnahmen im Brettbereich
  (2560x1888, deckende Pixel) mit mittlerer Abweichung **2,00** zur HD-Datei
  `hd/objects/0003_inventory-bg-object_0000.png`, obwohl Schritt 2.6 in F=60/90/120 jeweils
  **5 Kostueme** geladen hat. Kein Kostuem liegt ueber dem Brett. Kein Codefix noetig.
- **Symptom 1 (Inventarsymbole 117..274 im geschlossenen Spiel):** Der Blast-Pfad Schritt 2.5b
  (`gfx.cpp:3377`) zeichnete jedes Inventarobjekt aus der Blast-Queue ohne Sichtbarkeits- oder
  Inventarpruefung. Die 33%-Regel aus Schritt 2.5 betrifft nur den Objektpfad, nicht 2.5b.
  Mit den vorhandenen Spielstaenden liess sich kein gefuelltes Inventar im geschlossenen
  Zustand herstellen (JEV `where=4`: nur 105/114/115/116/188/189; 0 echte Symbole, 0
  `INV-BLAST` in Raum 9 nach Rueckkehr aus Inventarraum 3). Der Fix sperrt deshalb beide
  Pfade ueber dasselbe, am Brett gemessene Signal.

## Fix (nur `scummvm/fork/engines/scumm/gfx.cpp`)

- `gfx.cpp:1925`: `hdInventoryActiveThisFrame`, gesetzt wenn Brett 114 sichtbar ist
  (`gfx.cpp:3031`/`3063`).
- `gfx.cpp:3076-3083`: Inventarsymbole 117..274 werden im Objektpfad verworfen, wenn das Brett
  in diesem Bild nicht sichtbar ist (`threshold = visiblePixels + 1`).
- `gfx.cpp:3377-3383`: Schritt 2.5b ueberspringt Inventareintraege ohne dieses Signal, statt
  sie allein wegen ihres Queue-Eintrags zu zeichnen.
- Normale Raumobjekte, das Brett selbst und ein offenes Inventar bleiben unveraendert.

## Sichtpruefung

- Geschlossen: `SICHT_BIN=.../build-x11/scummvm bash .../sicht.sh 15 9 12`
  -> `reports/sicht/15`, gleicher Frame `h00110/r00110`, Korrelation **0,859** (> 0,8),
  mittlere Differenz **18,97**, Abweichung 179821 Pixel >25.
- Offen: eigener Lauf auf `:97`, `HD_LOAD_SLOT=99` (Raum 14), `HD_CAPTURE_ROOM=14`,
  `HD_CAPTURE_INV=1`, `HD_DUMP_SEQ=1`, Frame-Paar `h00010/r00010`; Brett-MAD **2,00**.
  Herkunft steht in `reports/sicht/15/meta.json`; das Paar liegt als
  `reports/konform/issue15/offen_hd_h00010.ppm` / `offen_8bit_r00010.ppm` daneben.
  Die Korrelation des offenen Paares ist absichtlich niedrig, weil im HD-Bild das Brett
  deckend liegt und die 8-Bit-Referenz an dieser Stelle den Raum zeigt; die belastbare Zahl
  ist der Brett-MAD von 2,00.

## Reproduktion

```
# geschlossen
SICHT_BIN=/opt/data/local/comi-hd-repo/scummvm/fork/build-x11/scummvm \
  bash /opt/data/projects/comi-hd/autopilot/sicht.sh 15 9 12

# offen (eigener :97, Brettzustand aus Spielstand 99)
DISPLAY=:97 JEV_CMD_FIFO=/opt/data/tmp/a15_openpair.fifo HD_LOAD_SLOT=99 \
  HD_CAPTURE_ROOM=14 HD_DUMP_SEQ=1 HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1 \
  HD_CAPTURE_STEP=5 HD_DUMP_DIR=$PWD/dumps HD_FIXED_DELTA=20 HD_EXIT_AFTER_SHOTS=60 \
  /opt/data/local/comi-hd-repo/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=9 comi
```

Logs und Bilder: `reports/konform/issue15/` (`offen_hd_state.log`, `messung.txt`,
`geschlossen_inventarraum_hd_state.log`).
