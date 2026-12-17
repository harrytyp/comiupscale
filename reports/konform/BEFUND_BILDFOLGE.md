# BEFUND BILDFOLGE – Flimmern und Streifenversatz aus h/r-Folgen

Stand 17.12.2026, Lane `bildfolge-probe` von `origin/main` (`58b504a9`), Rolle coder.
Neues Werkzeug: `harness/bildfolge.py`. Vorarbeit; Score 14 offene Issues / 982 HD-Objekte /
0 fehlende State-Dateien bleibt unveraendert. Kein Engine-Start, kein neuer Schalter, keine
Aenderung an `harness/room_by_room.py`, `harness/shift_probe.py` oder `harness/dumps.py`.

## Aufruf

```
python3 harness/bildfolge.py <ordner> [--csv <pfad>] [--max-versatz N]
```

`<ordner>` enthaelt `h*.ppm`/`r*.ppm` (oder es wird `<ordner>/seq` genommen). Ohne
`--max-versatz` gilt 24. Das Werkzeug importiert `load_ppm`/`scale_to` aus
`harness/dumps.py` (keine zweite Skalierung) und `lum` aus `harness/shift_probe.py`; die
Versatzsuche nutzt dasselbe Suchraster wie dort (dx/dy in Zweierschritten, halbe
Ueberlappung, Luma-Mittelabstand).

Je Frame erscheint eine Zeile mit
`idx frame flimmer_px flimmer_share versatz_dx versatz_dy versatz_uneinheitlich md5_h md5_r`
(stdout mit Leerzeichen, `--csv` zusaetzlich mit Komma und Kopfzeile). Frame 0 hat keinen
Vorgaenger und steht mit `flimmer_px=0`, `flimmer_share=0.000000` in der Ausgabe.
Fehlende h- oder r-Dateien werden gezaehlt und mit Dateinamen genannt (`fehlende_paare=N`,
danach je `fehlend idx=...: h....ppm/r....ppm`), nicht still uebersprungen.

## Methode

- **Flimmern:** Pixel, an denen `r[i] == r[i-1]` in allen drei Kanaelen gilt und sich die
  Luma von `h[i]` gegen `h[i-1]` um mehr als `SCHWELLE=25` aendert. Verglichen wird nur das
  gueltige gemeinsame Fenster (Breite `min(rw_i, rw_{i-1})`, Hoehe aus r; vgl.
  `reports/konform/issue60/messung_60wechsel.py`). `flimmer_share` ist `flimmer_px` geteilt
  durch die Zahl der verglichenen Pixel (Anteil 0..1).
- **Streifenversatz:** `h` wird per `dumps.scale_to` auf r-Hoehe heruntergenommen und links
  auf r-Breite beschnitten. Die Hoehe wird in bis zu 16 horizontale Streifen geteilt
  (mindestens 4 Zeilen je Streifen; bei 480 Zeilen also 16 Streifen zu 30 Zeilen). Je
  Streifen wird der beste `(dx, dy)` gegen r gesucht. Ausgegeben werden der Median ueber die
  Streifen als `versatz_dx`/`versatz_dy`; `versatz_uneinheitlich` ist `true`, wenn die
  Streifen nicht alle denselben besten Versatz haben. Bei exakt gleichem Fehler wird der
  kleinere Betrag `|dx|+|dy|` bevorzugt.

## Funktionsprobe (nur Python, im Coder-Lauf)

Mit dem vorhandenen Python mit numpy (`/opt/data/local/comi-hd-repo/.venv-upscale/bin/python`)
und erzeugten 16x12-PPMs in einem temporaeren Ordner:

```
python3 harness/bildfolge.py <tmp>/identisch --max-versatz 4 --csv <tmp>/a.csv
python3 harness/bildfolge.py <tmp>/verschoben --max-versatz 4
python3 harness/bildfolge.py <tmp>/uneinheitlich --max-versatz 4
python3 -m py_compile harness/bildfolge.py   # Exit 0
```

Zahlen der Probe:

| Fall | Aufbau | Ergebnis |
|---|---|---|
| `identisch` | 2 Frames, h und r jeweils identisches Muster | `flimmer_px=0`, `flimmer_share=0.000000`, `versatz_dx=0`, `versatz_dy=0`, `versatz_uneinheitlich=false` (beide Frames) |
| `verschoben` | h gegen r um `dx0=4, dy0=2` gerollt, 1 Frame | `flimmer_px=0`, `versatz_dx=4`, `versatz_dy=2`, `versatz_uneinheitlich=false` |
| `uneinheitlich` | obere Haelfte Versatz 4/0, untere -4/0 | `versatz_uneinheitlich=true` |

Zusatzprobe: 2x hochskaliertes 32x24-h gegen 16x12-r, ein geaenderter Pixel im zweiten
Frame bei gleichem r ergab `flimmer_px=1` und `flimmer_share=0.005208` (1 von 192 Pixeln);
eine uebriggebliebene `h00002.ppm` ohne `r00002.ppm` ergab `fehlende_paare=1` mit Nennung
`r00002.ppm`.

Der volle Lauf auf `reports/sicht/probe-60/seq` (83 Paare) wurde im Coder-Lauf **nicht**
ausgefuehrt und hier nicht gemessen. Der Builder prueft nach der Uebergabe:

```
python3 harness/bildfolge.py reports/sicht/probe-60/seq --csv reports/konform/bildfolge_probe60.csv
```

sowie stichprobenartig die uebrigen Folgen (`reports/sicht/seq-40lang/seq`,
`reports/sicht/satztext-30/seq`, `reports/konform/issue25/room43`), insbesondere dass
82 Folgepaare nach Frame 0 und 0 fehlende Paare auf `probe-60/seq` erscheinen.

## Grenzen

- **Schwelle:** `|Delta L| > 25` ist gesetzt und nicht adaptiv; kleinere HD-Aenderungen
  zaehlen nicht, starke Aenderungen an einzeln gemeldeten Pixeln zaehlen voll. Das Mass
  beruecksichtigt nur, ob das 8-Bit-Bild exakt gleich bleibt, nicht ob die HD-Aenderung
  beabsichtigt (Animation, Wasser, Licht) oder ein Fehler ist.
- **Aufloesung:** h wird mit `scale_to` ganzzahlig per naechstem Nachbar auf r-Hoehe
  gebracht; Subpixel- und Kantenverschiebungen sowie Effekte, die nur in der 2x-Aufloesung
  sichtbar sind, werden dadurch gedaempft. Versatz wird nur auf einem 2-Pixel-Raster bis
  `--max-versatz` (Default 24) und nur mit mindestens halber Ueberlappung je Streifen
  gesucht; ein Versatz ausserhalb des Suchbereichs oder ein Sprung ohne ausreichende
  Ueberlappung wird nicht gefunden.
- **Fenstergrenzen:** Bei scrollenden Raeumen zaehlt nur die gemeinsame Breite der beiden
  r-Bilder; veraenderte Breiten (cw) koennen daher am Rand Pixel aus dem Vergleich nehmen.
- **Was das Mass nicht sagt:** Es liefert Zahlen je Frame, keine Ursache und kein Urteil;
  `versatz_uneinheitlich=true` kann auch von texturarmen/glatten Streifen mit mehreren
  gleich guten Versaetzen kommen. Flackern innerhalb eines Einzelbilds, Farb-/Helligkeits-
  aenderungen unter der Schwelle und zeitliche Muster ueber mehr als zwei Frames werden
  nicht bewertet.
- Keine Aussage ueber #41/#60/#51/#28/#20 in diesem Lauf: Der Folgelauf soll die
  Bildfolgen dieser Issues mit diesem Werkzeug sichtbar machen und die Score-Zahlen
  (14 / 982 / 0) erst dann bewerten.
