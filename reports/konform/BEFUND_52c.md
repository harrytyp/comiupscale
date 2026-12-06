# BEFUND 52c – leeres Inventarbrett beim Laden/Raumwechsel

Status: **belegt und eng gefixt** (Build ok, Nachfix-Gegenprobe gelaufen).

- Lane: `/opt/data/worktrees/comi-b`, Branch `fix/lane-b52c`
- Basis: `origin/main` = `88cf4c24`
- Melder-Log: `.agent-runs/melder_hd_state_20261206.log` (203 MB, 2.529.150 Zeilen),
  nicht committet. Rohauszuege: `reports/konform/issue52c/`.
- Vorbefund 52b: `7ddc1b94`, gemergt als `1e169dc7` (HD-Brett-Merken zusaetzlich an
  `inventoryActive`, damals `gfx.cpp:3423`, nach 52c jetzt `:3428`).

## Kurzfassung

Das HD-Inventarbrett wird gezeichnet, weil das Signal **`visiblePixels`** (und damit
`inventoryActive`) im Brettbereich (Objekt 114, 640x472) auch dann ueber ein Viertel
der Flaeche steigt, wenn das 8-Bit-Brett **gar nicht gezeichnet** wird: im Lade-Menue
(Raum 92) und direkt nach Laden/Raumwechsel (Raum 14/15) liegt dort Dialog-/Menueinhalt,
der gegen `_hdCleanBackground` als "Brett sichtbar" gezaehlt wird. Der 52b-Fix half
nicht, weil `inventoryActive` fuer Objekt 114 aus **genau derselben** Pixelzaehlung
gesetzt wird (`gfx.cpp:3393-3395`) wie die Brett-Erkennung (`:3428`) – ein Zirkelschluss.
`_hdInventoryOpen` ist ebenfalls nur eine Folge (wird beim Zeichnen gesetzt, `:4991`),
kein Beweis. Verlaesslich ist dagegen, ob Objekt 114 in der 8-Bit-Blast-Queue liegt
(dort wird das Brett wirklich gezeichnet).

## 1. Log-Befund (Melder-Log)

Auswertung ueber alle 1.219 `step2.6c inv-board`-Zeilen, korreliert mit
`INVTICK count=`, `FRAMESTATE inv=` und `INV-BLAST obj=114` (Skript
`reports/konform/issue52c/analyze_board.py`, `correlate_blast.py`):

| Brett-Zeilen | `INV-BLAST obj=114` | `INVTICK count` | inv | Raum | Deutung |
|---:|---|---:|---:|---:|---|
| 850 | **nein** | 0 | 1 | 92 | Lade-Menue, Inventar leer – **falsch** |
| 154 | **nein** | 5 | 1 | 14 | direkt nach Laden – **falsch** |
| 69 | **nein** | 5 | 1 | 15 | nach Raumwechsel/Laden – **falsch** |
| 35 | **nein** | 1 | 1 | 92 | Lade-Menue – **falsch** |
| 4 | nein | 5 | 1 | 22 | transient – falsch |
| 4 | nein | 5 | 1 | 92 | falsch |
| 2 | nein | 4 | 1 | 92 | falsch |
| 63 | ja | 5 | 1 | 22 | offen, gefuellt – **richtig** |
| 28 | ja | 4 | 1 | 22 | offen – richtig |
| 5 | ja | 5 | 1 | 14 | offen, gefuellt – richtig |
| 3+1 | ja | 5/4 | 0/1 | 22 | offen (inv-Flag eilt) – richtig |
| 1 | ja | 4 | 1 | 15 | offen – richtig |

Summe: **1.118 von 1.219** Brett-Zeichnungen ohne Blast-Eintrag 114 sind falsch;
**101** mit Blast-Eintrag sind echte Offen-Zeichnungen. **850** Zeilen mit leerem
Inventar (`count=0`), alle in Raum 92.

Konkrete Stellen:
- Raum 92 („Choose a game to LOAD“), Eintritt `L1565893 F=126`, `INVTICK count=0`
  (`L1566527`), erste Brett-Zeile `L1567159 F=180`; weitere Sitzung ab `L1495402 F=240`.
  Auszug A: `reports/konform/issue52c/log_auszuege.txt`.
- Raum 14 nach Laden: `ROOM CHANGE entering room 14` `L2078258 F=268`, erste Brett-Zeile
  `L2078394 F=270` (`count=5`, aber **kein** `INV-BLAST obj=114`). 154 solcher Zeilen.
  Auszug B.
- Gegenprobe Raum 22 offen: `INV-BLAST obj=114` (`L1393432`) und Brett (`L1393445`).
  Auszug C.

## 2. Codestelle / welche Quelle luegt

`scummvm/fork/engines/scumm/gfx.cpp`:

- `bool inventoryActive = false;` – **`:3147`**.
- `visiblePixels` – **`:3349-3368`**: Sparse-Sampling (jede 4. Zeile/Spalte) im
  Objekt-Rechteck, vergleicht 8-Bit-Screen gegen `_hdCleanBackground`. Das misst
  „Bereich weicht vom sauberen Hintergrund ab“, **nicht** „Objekt 114 wurde gezeichnet“.
- `inventoryActive = true` – **`:3395`**, Bedingung **`:3392-3394`**:
  `_bootParam == 0 && _userPut != 0 && obj_nr == 114 && fl_object_index != 0 &&
   visiblePixels > sw*sh/4`.
- Brett merken – **`:3423-3442`**, Bedingung **`:3428`**:
  `inventoryActive && sw > 0 && sh > 0 && visiblePixels > sw*sh/4`.
  Fuer Objekt 114 ist das **dieselbe** Pixelbedingung wie `:3394`; `inventoryActive`
  kann in derselben Iteration nur durch genau diesen Test true werden. Der 52b-Zusatz
  ist fuer 114 daher wirkungslos.
- Verzoegertes Zeichnen – **`:4969-4994`** (`if (hdInvBoardDeferred && hdInvBoardSurf)`),
  setzt dort `_hdInventoryOpen = true` – **`:4991`**. `FRAMESTATE inv=` ist damit Folge
  des Zeichnens, kein unabhaengiges Signal.
- `hdInventoryActiveThisFrame` **`:2272`**, gesetzt `:3396`/`:3437`, benutzt fuer die
  Inventaritems aus der Blast-Queue `:3795`.

**Luegendes Signal:** `visiblePixels`/`inventoryActive` (Pixelvergleich im Brettkasten).
In Raum 92/14/15 steigt der Wert durch Dialog-/Menueinhalt ueber die Schwelle, obwohl
Objekt 114 nicht in der Blast-Queue steht. `_hdInventoryOpen` luegt anschliessend mit,
weil es aus dem gezeichneten Brett gesetzt wird.

## 3. Passt das Log zu `main` mit `7ddc1b94`?

Es gibt **keine explizite Build-/Commit-Kennung** im Log (kein Banner, `grep` auf
`ScummVM|version|build|git|commit` ohne Treffer am Loganfang; `INVBOARD`/`INVOPEN`
= 0 Zeilen, weil `HD_TRACE_INVBOARD`/`HD_TRACE_INVOPEN` beim Melder aus waren).
Die vorhandenen Formate passen aber zum Code ab 52b: `INVBOARD obj114`-Felder
`invActive/invOpen` (`:3425`) und `step2.6c inv-board: deferred=1 ... drawn=` (`:4993`)
existieren erst mit 52b. **Annahme:** Log stammt von einem Build mit 52b; beweisbar ist
nur die Format-/Feld-Kompatibilitaet, nicht der Commit.

## 4. Fix (eng) und Gegenprobe

Fix in `scummvm/fork/engines/scumm/gfx.cpp`:
- Neues Frame-Flag `hdInvBoardInBlast` (`:2259`), gesetzt, wenn `obj_nr == 114` in der
  Blast-Queue auftaucht (`:3778-3780`, Schritt 2.5b).
- Zeichnen nur noch bei `hdInvBoardDeferred && hdInvBoardSurf && hdInvBoardInBlast`
  (`:4969`). Damit erscheint das HD-Brett nur, wenn die 8-Bit-Engine Objekt 114 in
  diesem Bild wirklich zeichnet.

Build ueber den Wrapper: **ok** (`LINK scummvm`, nur Warnungen).

Nachher-Zaehler (`reports/konform/issue52c/run_52c.sh`, Slot 99 / Raum 14, Binary mit Fix,
`HD_TRACE_INVBOARD=1`; `run_after/counts.txt`):

```
nach_laden   room=5  inv=0 invboard_lines=0 invBoardInvActive1=0
baseline_zu  room=14 inv=0 invboard_lines=0 invBoardInvActive1=9
zu_6s        room=14 inv=0 invboard_lines=0 invBoardInvActive1=75
offen        room=14 inv=1 invboard_lines=2 invBoardInvActive1=122
ERGEBNIS brett_geschlossen_neue=0 brett_offen_neue=2
```

- Geschlossen: **0 neue Brett-Zeichnungen**, obwohl `inventoryActive=1` in 75 geloggten
  `INVBOARD obj114`-Zeilen (z. B. `F=200 vis=99760 need=75520 invActive=1`). Das belegt:
  die Pixelzaehlung luegt weiter, wird aber nicht mehr zum Zeichnen benutzt.
- Offen: Brett wird gezeichnet (`F=210/240`), weil `INV-BLAST obj=114` vorhanden ist;
  `step2.6d inv-items-over-board: items=4` bleibt erhalten. Gegenprobe bestanden.

Gegenueber Melder-Log (vorher): Brett-Zeilen ohne Blast 114 = **1.118**, davon mit
leerem Inventar **850** → nach Fix erwartet **0** (im geschlossenen Lauf bestaetigt).
Bei geoeffnetem, gefuelltem Inventar bleibt das Zeichnen (Blast 114 vorhanden).

## 5. Fazit

Ursache ist die Gleichsetzung „Pixel im Brettkasten weichen vom Clean-Background ab“
mit „Inventar offen“. Beim Laden/Menue/Raumwechsel fuellt Dialoginhalt diesen Kasten.
52b machte daraus einen Zirkelschluss (`inventoryActive` aus derselben Zaehlung).
Der 52c-Fix verlangt zusaetzlich den echten 8-Bit-Zeicheneintrag (Objekt 114 in der
Blast-Queue) und beseitigt damit die leeren/falschen Bretter, ohne das echte offene
Inventar anzutasten.
