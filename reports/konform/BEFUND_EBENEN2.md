# COMI E2 — Die ersten drei Durchstanz-Löcher geprüft (#35 Cursor, #36 Text, #37 Inventar)

Branch `fix/lane-ebenen2` von `origin/main` (`22262f6d`, Merge E1),
Lane `/opt/data/worktrees/comi-b`. Zielregel (`projects/comi-hd/ZIEL.md`):
8-Bit-Szene, dann HD komponieren, dann UI; Schrift immer über allen Assets.
E1 hat diese Reihenfolge hinter `HD_EBENEN_FIX` gelegt
(`reports/konform/BEFUND_EBENEN1.md`).

Build (nach den Entfernungen, Lane-Binary):
`bash /opt/data/projects/comi-hd/autopilot/build-lane.sh
/opt/data/worktrees/comi-b/scummvm/fork/build-x11` — grün (`LINK scummvm`,
nur vorbestehende `-Wshadow`-Warnungen). Vorher-Messungen mit dem
`origin/main`-Binary `/opt/data/local/comi-hd-repo/scummvm/fork/build-x11/scummvm`
(wie in E5), Nachher-Messungen mit `SICHT_BIN=<Lane-Binary>`.

## Ergebnis in einem Satz

Von den drei geprüften Schaltern werden zwei entfernt
(`HD_CURSOR_FIX_OFF`, `HD_66_FIX`-Guard — beide ohne Verhaltensänderung
gegenüber dem Standard auf `origin/main`, Vorher/Nachher in Raum 19
`diff_share` 0,000000) und einer als nötig belegt und unangetastet gelassen
(Schritt 2.7 / `hdfontoff`, 1365 px Differenz genau im Dialogband).

## Tabelle (Erfolgskriterium)

Alle Fälle mit `HD_EBENEN_FIX=1`, Vergleich auf demselben Engine-Frame
(`h00050`, `frames.txt`: frame 151, t=755, in allen Läufen gleich;
Differenz = Pixel mit Summe |ΔRGB| > 25 wie in `sicht.sh`, HD 1280×960):

| Fall | Schalter | Pixelunterschied an/aus | nötig? | Aktion |
|------|----------|---------------------------|--------|--------|
| #36 Text hinter HD-Objekten | `hdfontoff` (Config-Schalter, steuert Schritt 2.7 in `gfx.cpp`) | **1365 px** (h00050), davon 745 px bei y ≥ 85 %; Ort y 673–899, x 10–238 (Dialogband unten links), 0 px im oberen/mittleren Drittel | **ja** | unangetastet lassen, s. u. |
| #37 Inventar-Glitch | `HD_66_FIX` (Guard bei obj 114 in `gfx.cpp`, alt Z. 2597) | **80 px**, Ort y 0–39, x 334–457 (Deckenlampe); Kontrolle Baseline gegen Baseline an derselben Stelle **156 px** → **0 px zuordenbar** | nein (im Paar) | Guard entfernt (Default-Verhalten wiederhergestellt) |
| #35 Cursor-Glitch | `HD_CURSOR_FIX_OFF` (`gfx.cpp`, alt Z. 635) | **0 px** (h00043, h00050 und h00060 identisch) | nein (der Schalter) | Kill-Schalter entfernt, Neuzeichnen bleibt unbedingt (Standard) |

Kontrolle Raum 30: Baseline gegen Baseline-Wiederholung
(`ebenen2-30-wdh`, gleiche Kommandos) ergibt an h00050 156 px in
y 0–39 (Lampen-Animationsphase zwischen den Läufen) — dieselbe
Größenordnung und Stelle wie der `HD_66_FIX`-Vergleich (80 px).
Die frühen Frames (h00003/h00012, je ~5900/~27000 px in allen
Paaren) sind Animationsphasen-Divergenz vor dem Dialog-Einsatz und
wurden nicht gewertet; gewertet wird h00050 wie in E5.

Entfernte Schalter, Vorher/Nachher mit gleichem Bild:
Raum 19, `h00043`/`h00050`/`h00060` vorher (`origin/main`-Binary)
gegen nachher (Lane-Binary, beide Guards entfernt):
**0 px, `diff_share` 0,000000**. Raum 30 nachher gegen vorher an
h00050: 156 px — identisch zur Baseline-Kontrolle (156 px), also
kein der Entfernung zuordenbarer Unterschied; das exakte
0-px-Paar ist Raum 19.

## Die drei Schalter und ihr Geltungsbereich

### #36 Text — Schritt 2.7, Schalter `hdfontoff` (nötig, unangetastet)

- Kein `getenv` in `gfx.cpp` steuert den Font-Pfad. Der
  Issue-#36-Schalter ist der Diagnose-Config-Schalter in
  `hd_font_manager.cpp:152-158` (`isEnabled()`: `hdfontoff=true`
  → aus), Kommentar dort nennt Issue #36. Er steuert Schritt 2.7
  in `gfx.cpp:5360-5392` (vor E2 `5364-5396`): HD-Glyphen werden
  nach Kostümen/GUI-Replay in `_hdComposite` gestempelt, nur
  Einträge mit `frame == _hdFrameCount` (Issue-#36-Fix im
  Charset-Hook, `charset.cpp`).
- Messung (Raum 19, `act 8 493`, Dialog ab F=43): `hdfontoff`
  aus/an differiert um 1365 px genau im Dialogband
  (y 673–899, x 10–238). Ehrlich: der Text verschwindet mit
  `hdfontoff` nicht — die 8-Bit-Schrift wird dann gezeichnet und
  liegt mit `HD_EBENEN_FIX=1` als Text-VirtScreen über dem HD-Bild.
  Die 1365 px sind der Unterschied HD-Glyphen gegen
  8-Bit-Glyphen. Der Schritt-2.7-Durchstanz ist damit für die
  HD-Schrift weiter nötig (Deckt sich mit E5: Textband an/aus
  `HD_EBENEN_FIX` 0 px, weil Schritt 2.7 in beiden
  Schalterstellungen über die HD-Ebene schreibt).
- Aktion: **nichts geändert**. Entfernen hieße, die HD-Schrift
  zugunsten der 8-Bit-Schrift aufzugeben — nicht das Ziel der
  Ebenen-Regel (Schrift über allen Assets bleibt in beiden
  Zuständen gewahrt, die *HD*-Schrift ist die gewollte).

### #37 Inventar — `HD_66_FIX`-Guard bei obj 114 (überflüssig, entfernt)

- Geltungsbereich (alt `gfx.cpp:2588-2598`, vor E2): in der
  Missing-Mask-Schleife von Schritt 2 wurde das Inventarbrett
  (obj 114, 640×472) bei `HD_66_FIX=1` von der Maske ausgenommen.
  Das Brett selbst zeichnen die dedizierten deferred Pfade
  (Schritt 2.6c, jetzt `gfx.cpp:5192ff`, nur bei
  `inventoryActive` + Blast-Eintrag 114) — die sind nicht
  env-gesteuert und blieben unangetastet. `HD_TRACE_INVBOARD`
  ist nur ein Trace-Schalter und wurde nicht als Prüffall
  gewählt.
- Messung (Raum 30, `gmove 305 200`, Satz „Krokodil“ ab F=16):
  `HD_66_FIX` an/aus = 80 px an der Deckenlampe, Kontrolle
  156 px — **0 px dem Schalter zuordenbar**. Im Messframe ist
  das Inventar geschlossen; die >25 %-Sichtbarkeits-Sonde
  (`gfx.cpp` Maskenschleife) verwirft das Brett ohnehin.
  Offen (ehrlich): der im #66-Kommentar beschriebene
  Dialogbox-Fall (Voodoo-Lady-Dialog deckt ein Viertel des
  Bretts ab, Raum 30) wird in diesem Paar nicht ausgelöst.
  Die Entfernung stellt exakt das Default-Verhalten von
  `origin/main` wieder her (Guard war default-aus) und ändert
  für Standardläufe nichts; ein Wiedereinbau als
  Default-an-Fix wäre eine eigene, Kolja-freigabepflichtige
  Entscheidung (ZIEL: sichtbare Änderung nur hinter Schalter).
- Aktion: Guard `if (getenv("HD_66_FIX") ...)` und der nur dafür
  gebrauchte Kommentar entfernt; Kurzkommentar mit Verweis
  hier und auf die deferred Pfade/Sonde stehengelassen.

### #35 Cursor — `HD_CURSOR_FIX_OFF` (Schalter überflüssig, entfernt; Fix bleibt)

- Geltungsbereich (alt `gfx.cpp:633-638`): in
  `drawDirtyScreenParts()` wird nach `renderHDComposite()` der
  Systemcursor per `showMouse(false/true)` neu gezeichnet, sonst
  bleibt das alte Cursorbild als Rest stehen. Der Schalter war
  ein Kill-Schalter (`!getenv("HD_CURSOR_FIX_OFF")`, Default:
  Fix an). Der eigentliche Cursor-Durchstanz ins Komposit
  (Schritt 2.9, `hdDrawCursorInto`, `gfx.cpp` Cursor-Abschnitt
  mit #35-Kommentaren) ist nicht env-gesteuert und blieb
  unangetastet; ebenso `HD_SD_CURSOR_ONLY`/`HD_CURSOR_OBJ`
  (Mess-/Testschalter, nicht Prüffall).
- Messung (Raum 19, wie #36): an/aus **0 px** in den Dumps,
  weil der Backend-Cursor nicht im `_hdComposite`-Dump liegt
  (gemessen wird die Composite-Fläche). Ehrlich: daraus folgt
  nur, dass der *Schalter* im Dump nichts ändert — das
  Neuzeichnen im Fenster bleibt nötig und wird deshalb
  **nicht** mit entfernt.
- Aktion: nur die Bedingung `!getenv("HD_CURSOR_FIX_OFF") &&`
  entfernt; das Neuzeichnen läuft jetzt unbedingt wie bisher
  im Standard. Verhalten gegen `origin/main`-Standard
  unverändert (Vorher/Nachher Raum 19: 0 px).

## Aufnahmen (Sichtpaare)

Je Raum getrennte Aufnahme-Namen (wie gefordert); Ausgaben
zunächst im Haupt-Repo unter `reports/sicht/<name>/`
(`seq/h*.ppm` dort uncommittet belassen, nichts gelöscht),
kopierte Paare (`hd.png`/`8bit.png`/`diff.png`, `messung.txt`,
`ausrichtung.txt`, `meta.json`, `index.html` über
`sicht_html.py` (`autopilot/sicht_html.py`, keine Hand-HTML) in
`reports/sicht/ebenen2/<raum>/`:

```
HD_EBENEN_FIX=1 SICHT_FRAMES=60 SICHT_TICKS=400 SICHT_CMD='act 8 493' \
  bash /opt/data/projects/comi-hd/autopilot/sicht.sh ebenen2-19 19
HD_EBENEN_FIX=1 HD_CURSOR_FIX_OFF=1 ... SICHT_CMD='act 8 493' \
  ... sicht.sh ebenen2-19-curfixoff 19
# hdfontoff=true in [scummvm] und [comi] der Video-INI (Backup
# /opt/data/cache/scratch/opencode/ebenen2/scummvm_video.ini.bak,
# danach restauriert; Gegenprobe fontMgr=1/1 im Nach-Lauf):
HD_EBENEN_FIX=1 ... SICHT_CMD='act 8 493' \
  ... sicht.sh ebenen2-19-fontoff 19
HD_EBENEN_FIX=1 SICHT_FRAMES=60 SICHT_TICKS=400 SICHT_CMD='gmove 305 200' \
  ... sicht.sh ebenen2-30 30
HD_EBENEN_FIX=1 HD_66_FIX=1 ... SICHT_CMD='gmove 305 200' \
  ... sicht.sh ebenen2-30-66fix 30
HD_EBENEN_FIX=1 ... SICHT_CMD='gmove 305 200' \
  ... sicht.sh ebenen2-30-wdh 30        # Kontrolle, nicht committet
SICHT_BIN=/opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
HD_EBENEN_FIX=1 ... SICHT_CMD='act 8 493'  ... sicht.sh ebenen2-19-nach 19
SICHT_BIN=... HD_EBENEN_FIX=1 ... SICHT_CMD='gmove 305 200' \
  ... sicht.sh ebenen2-30-nach 30
```

Paar-Korrelationen `sicht.sh` (HD gegen 8-Bit, je Lauf):
Raum 19: 0,973 (Baseline), 0,973 (curfixoff), 0,977 (fontoff),
0,969 (nach); Raum 30: 0,978 in Baseline/`66fix`/`nach`.
Dialog-/Satzbelege in den `hd_state.log` der Läufe
(`JEV SAY ... Ja.` ab F=43 Raum 19; `... Krokodil` ab F=16
Raum 30; `fontMgr=1/0` im fontoff-Lauf).

Ordner in `reports/sicht/ebenen2/`: `19/`, `19-curfixoff/`,
`19-fontoff/`, `19-nach/`, `30/`, `30-66fix/`, `30-nach/`.

## Regression

`harness/regress.py` (lebendes Skript
`/opt/data/projects/comi-hd/harness/regress.py`, Baseline
`harness/baseline.json` dort) aus dem Haupt-Repo:
Exit 0, „keine Regression" (33 Baseline-Fälle, 36 jetzt,
neu 65/66/67 — vorbestehende Sichtfälle im Haupt-Repo, nicht
aus diesem Lauf; `audit.py` wertet nur numerische
Fallordner, die `ebenen2-*`-Ordner fallen nicht in die
Baseline-Metrik).

## Nicht angefasst / Geprüftes

- Nur `scummvm/fork/engines/scumm/gfx.cpp` geändert
  (2 Guards entfernt, Kommentare). Kein `getenv` neu; in
  `akos.cpp` nichts geändert (dort ist `getenv` verboten).
- `hd/`, `config/object_map.json`, Produktionspack,
  `state.json`, Sicht-HTML von Hand: unangetastet
  (`index.html` nur über `sicht_html.py` erzeugt).
- Fremde Änderungen im Lane-Baum
  (`reports/konform/issue56/run_56_measure.sh`,
  `reports/konform/issue65b/scummvm_issue65.ini`) liegen
  gelassen und nicht committet.
- Nichts gelöscht; Sequenz-Dumps liegen uncommittet unter
  `/opt/data/local/comi-hd-repo/reports/sicht/ebenen2-*/seq/`;
  INI-Backup unter `/opt/data/cache/scratch/opencode/ebenen2/`.
  Keine neuen Einzel-Skripte im Repo.

## Offene Stellen

1. #66-Dialogbox-Maskenfall (Raum 30, Dialog nach Voodoo Lady)
   in diesem Paar nicht ausgelöst — `HD_66_FIX`-Entfernung
   stellt das `origin/main`-Default wieder her; ob der Guard
   als Default-an-Fix zurück soll, ist eine offene
   Freigabe-Entscheidung, kein E2-Fehler.
2. Backend-Cursor-Sichtbarkeit ist im Composite-Dump nicht
   messbar (0 px an/aus ist Dump-Aussage); der Fix wurde
   deshalb behalten, nur sein Kill-Schalter entfernt.
3. `HD_EBENEN_FIX` selbst bleibt wie in E1 Default-aus;
   E2 schaltet ihn nicht scharf. Übrige ~110 `getenv` nicht
   in diesem Lauf geprüft.
