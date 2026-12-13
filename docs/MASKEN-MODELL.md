# Masken- und Ebenen-Modell fuer COMI HD

Papiermodell, 13.12.2026. Kein Code, keine Lane. Zweck: die Durchstanz-Logik in
`gfx.cpp` durch eine Regel ersetzen, die aus Daten folgt (Layer-ID, Maske, Alpha),
statt aus Umgebungsvariablen.

## Ausgangslage, gezaehlt

`scummvm/fork/engines/scumm/gfx.cpp`, Stand `22262f6d`:

- **79 verschiedene Schalternamen**, **124 `getenv`-Aufrufe** auf **115 Zeilen**
  (neun Zeilen fragen zwei Schalter). Die Zahl 115 in `ZIEL.md` und in den
  Briefings ist eine Zeilenzahl, keine Schalterzahl.
- Die Aufrufe liegen ueber die ganze Datei, ein erheblicher Teil im Bildpunkt-
  und Objektpfad. Der Code selbst haelt fest, was das kostet: Kommentar bei
  `gfx.cpp:2777` nennt 75.019 `getenv`-Fragen fuer Raum 85.
- Verbindliche Reihenfolge seit 12.12.: 8-Bit-Szene, dann HD komponieren, dann
  UI. Schrift liegt immer ueber allen Assets.

## Das Modell

Sieben Layer, feste Nummern, aufsteigende Zeichenreihenfolge. Die Nummer ist die
einzige Wahrheit fuer Reihenfolge und fuer den Vergleich mit der 8-Bit-Ebene.

| ID | Layer | Inhalt | Quelle |
|----|-------|--------|--------|
| 0 | `CLEAN_BG` | saubere 8-Bit-Szene ohne Objekte | `_hdCleanBackground` |
| 10 | `SZENE_8BIT` | Vordergrundobjekte der 8-Bit-Szene | Z-Buffer, `getClipZPlane` |
| 20 | `AKTEURE` | Akteure und ihre Gliedmassen | Actor-Z-Ebene |
| 30 | `HD_OBJEKTE` | HD-Sprites aus `hd/objects` | `config/object_map.json` |
| 40 | `UI` | Verben, Inventar, Satzzeile | Scumm-UI |
| 50 | `CURSOR` | Mauszeiger | `CursorMan` |
| 60 | `SCHRIFT` | Dialog- und Objekttext | Zeichensatz-Pfad, `gfx.cpp:5364` |

Eine Alpha-Regel fuer alle Layer, ersetzt jede Sonderbehandlung:

    maske8     = 8-Bit-Maske des Pixels (Z-Puffer bzw. Clean-Background-Differenz)
    hd_alpha   = Alpha der HD-Kontur, sonst 1.0
    alpha      = max(maske8, hd_alpha * (1 - maske8))

Die 8-Bit-Maske gewinnt, wo sie existiert. HD-Alpha wirkt nur ausserhalb davon.
Das Ergebnis ist reihenfolgeunabhaengig und braucht keinen Fallschalter.

Z-Regel: hat das Pixel einen 8-Bit-Z-Wert, gilt der. Sonst entscheidet die
Layer-ID. Ein Vergleich pro Pixel, nicht einer pro Objekt und Schalter.

Obergrenze bleibt `SCHRIFT` bei 60. Es kommt **keine Schicht darueber**, auch
keine fuers Debuggen oder fuer Sonderraeume.

## Verhaeltnis zu `docs/RENDER-RULES.md`

`docs/RENDER-RULES.md` bleibt gueltig und geht vor. Zwei Regeln, die auch im
Modell stehen muessen:

- Regel 1, Gegenstaende ausserhalb des Raums werden nicht gezeichnet
  (`gfx.cpp:2214` Maske, `:2877` HD-Textur). Im Modell heisst das: das Objekt
  bekommt keine Layer-Freigabe, es wandert nicht in `HD_OBJEKTE`.
- Regel 2, ein Schatten dunkelt ab und malt keine eigene Flaeche
  (`gfx.cpp:3682` ff., `_shadowMode == 1`). Im Modell ist der Schatten eine
  Alpha-Operation auf `CLEAN_BG`, kein Layer.

Das Modell ersetzt keine dieser Regeln, es nimmt ihnen die Sonderabfragen.


## Was das Modell abloest, Gruppe fuer Gruppe

Summe der Gruppen: 79 Namen, 124 Aufrufe.

### Gruppe 1, Messung und Protokoll: 43 Namen, 79 Aufrufe

`HD_TRACE_*` (13 Namen, u.a. `HD_TRACE_DRAW` mit 10 Aufrufen), `HD_SPY` (7),
`HD_DUMP_*` (12), `HD_CAPTURE_*` (6), `HD_MASK_SPY`, `HD_ALPHA_SPY`,
`HD_FG_DIRTY`, `HD_LOG_FLUSH`, `HD_AUTO_SHOTS`, `HD_REFRESH_ALWAYS`,
`HD_SCROLL_TEST`, `HD_STATE_LOG_OFF`, `HD_STATE_OFFSET`, `HD_VERIFY_OBJECTS`.

Abloesung: ein `HD_DEBUG`-Bitmaskenwert, einmal beim Init gelesen, plus der
bestehende `SICHT_CMD`-FIFO-Kanal fuer Aufnahmen. Kein `getenv` mehr im
Zeichenweg und im Bildpunktpfad. Alle 79 Aufrufe verschwinden.

### Gruppe 2, Ebenen, Masken, Alpha: 16 Namen, 20 Aufrufe

`HD_EBENEN_FIX` (2), `HD_GUI_OVER_HD` (2), `HD_MASK_ALLE`, `HD_NO_MASKW`,
`HD_NO_REST8`, `HD_NO_A0RESTORE`, `HD_NO_RING`, `HD_NO_SHADOWBLEND`,
`HD_NO_CLIPMASK`, `HD_CLIP_8BIT`, `HD_CLIP8_TOL`, `HD_SPAN_MARGIN`,
`HD_NO_ROWSPAN`, `HD_NO_ACTORMAP`, `HD_ACTOR_ROOM_GATE`, `HD_TINT_8BIT`.

Abloesung: Layer-ID plus die eine Alpha-Regel. `HD_EBENEN_FIX` und
`HD_GUI_OVER_HD` werden durch die Reihenfolge selbst gegenstandslos,
`HD_ACTOR_ROOM_GATE` und `HD_NO_ACTORMAP` werden ein Attribut je Akteur in
`config/object_map.json`. Alle 20 Aufrufe verschwinden.

### Gruppe 3, Objekt- und Raumeinzelfaelle: 12 Namen, 17 Aufrufe

`HD_66_FIX` (2), `HD_OBJ_QUEUE`, `HD_OBJ_TREFFER_MIN`, `HD_SUPPRESS_OBJ` (2),
`HD_OFF_UNTIL`, `HD_HEAL_SKIP_INV` (2), `HD_LEGACY_CAMX`, `HD_PF_SET`,
`HD_PF_ENTRY_ASYNC`, `HD_PF_ASYNC`, `HD_PF_FEST`, `HD_PF_ROOM_WINDOW`.

Abloesung: Attribute je Objekt in `config/object_map.json` (Layer, Alpha-Modus,
Raum-Gate, Unterdrueckung) und die Sortierung ueber Layer-ID plus Z statt ueber
eine Queue-Variable. Wo ein Schalter nur einen alten Fehler ueberdeckt hat,
verschwindet er ohne Ersatz, mit Sichtpaar als Beleg.

### Gruppe 4, Cursor: 8 Namen, 8 Aufrufe

`HD_CURSOR_FIX_OFF`, `HD_CURSOR_HOLD`, `HD_CURSOR_NEAREST`, `HD_CURSOR_OBJ`,
`HD_MOUSE_AT`, `HD_MOUSE_AT2`, `HD_SD_CURSOR_ONLY`, `HD_SUPPRESS_CURSOR`.

Abloesung: Cursor ist Layer 50 mit fester Prioritaet. Filter und Sichtbarkeit
sind Attribute des Cursor-Layers. `HD_MOUSE_AT`/`AT2` gehoeren zur Messung und
wandern in den `SICHT_CMD`-Kanal.

## Zielbild

- **0 `getenv` im Zeichenweg.** Erlaubt bleiben: ein `HD_DEBUG`-Bitmaskenwert,
  einmal gelesen, und der Aufnahmekanal.
- **Genau ein Umschalter fuer die Migration**: `HD_LAYER_MODEL` (Default aus),
  der das neue Modell gegen den alten Weg stellt. Nicht ein Schalter je Gruppe.
  Er wird nach Etappe 3 entfernt.
- Kein neuer Layer, keine neue Schicht, keine Ausnahme oberhalb von `SCHRIFT`.

## Etappen, jede mit Beleg

Jede Etappe ist ein eigener Lauf von hoechstens 45 Minuten, mit Sichtpaar und
`harness/regress.py` gruen. Kein Schritt ohne Messung.

1. **Messung aus dem Zeichenweg ziehen** (Gruppe 1). Ziel: `HD_DEBUG`-Bitmaske,
   `getenv`-Aufrufe in `gfx.cpp` von 124 auf 45. Erfolg: `regress.py` gruen,
   Sichtbilder identisch (`diff_share` 0).
2. **Alpha-Regel einfuehren** hinter `HD_LAYER_MODEL`, Messung beider Wege
   (Gruppe 2a: `HD_MASK_ALLE`, `HD_NO_MASKW`, `HD_NO_REST8`, `HD_NO_A0RESTORE`,
   `HD_NO_RING`, `HD_NO_SHADOWBLEND`, `HD_CLIP_8BIT`). Erfolg: Pixelzahl
   an/aus null in drei Raeumen, davon einer mit Text.
3. **Reihenfolge auf Layer-IDs umstellen** (Gruppe 2b: `HD_EBENEN_FIX`,
   `HD_GUI_OVER_HD`) und `HD_LAYER_MODEL` auf an stellen. Erfolg: sechs Issues
   aus der Ebenen-Gruppe pruefbar, `diff_share` zwischen alter und neuer
   Reihenfolge im Sichtpaar belegt.
4. **Einzelfaelle in Daten ueberfuehren** (Gruppe 3 und 4). Erfolg: die
   zugehoerigen Schalternamen kommen in `gfx.cpp` nicht mehr vor.

## Risiken, offen benannt

- **Reihenfolge-Modell gegen gewachsene Ausnahmen.** Die 20 Aufrufe aus Gruppe 2
  sind nicht sauber getrennt; mehrere wirken gleichzeitig. Etappe 2 und 3
  brauchen je ein Sichtpaar, sonst ist die Ursache einer Aenderung nicht
  zuzuordnen.
- **Performance nach beiden Seiten.** `getenv` pro Pixel ist teuer, ein
  Bitmaskenwert ist billiger. Die Alpha-Regel kostet dagegen einen `max` pro
  Pixel. Zahl vor und nach Etappe 2 messen, nicht schaetzen.
- **Textebene.** `SCHRIFT` bei 60 ist gesetzt. Wer sie spaeter hoeher legt,
  bricht die Ebenen-Entscheidung vom 12.12.
- **Aufwand.** Vier Etappen sind vier Laeufe. Wer die Zahl `issues` schneller
  senken will, bekommt sie hier nicht schneller, sondern sauberer.
