# Befund #41h – Raum 14: Frame-Paar-Pruefung auf zeitweises Verschwinden

Stand 2026-12-04, Branch `fix/lane-a41h` (Basis `3a83291b`).
Nur Auswertung der vorhandenen Dumps, kein Spielstart, kein Build.

## Datengrundlage und Nachrechnen

Rohdaten: `/opt/data/projects/comi-hd/work/dumps/hd_seq/_run3_a41g/`
(40x `h*.ppm` HD-Komposit 1280x960, 40x `r*.ppm` 8-Bit 640x480, `cam.txt`, `frames.txt`)
sowie der HD-Zeichenlog des Laufs `run_a41g_c/hd_state.log` (nur gelesen).

```
python3 reports/konform/issue41/issue41h/measure_issue41h.py
```

Das Skript schreibt `hen_positionen_issue41h.csv`, `paare_issue41h.csv`,
`zusammenfassung_issue41h.txt` und `fenster_vergleich_shot10.png` in
`reports/konform/issue41/issue41h/`. Alle Zahlen unten stammen aus diesem Lauf.

Methode: Hintergrund ist `game/hd/backgrounds/0014_fortbase.png`, auf das
jeweilige Fenster zugeschnitten. Vordergrund = maximale Kanaldifferenz zum
Hintergrund **> 16**; "verschwunden" = in Frame N Vordergrund und in Frame N+1
Hintergrund. Gezaehlt wird nur bei gleicher Kamera. Huhn = Kostuem 0070,
HD-Box aus `DRAW kostuem` (`hd=(x,y) blit=WxH`, halbiert fuer 1280x960),
8-Bit-Screenbox aus `8bit=(x,y)` plus `blit/4`.

## 1. cam.txt / frames.txt und Kameragruppen

Beide Dateien haben **40 Zeilen**. Kamera je Aufnahme (Spalte `sdX,sdTop`):

- `0,0`: Shots 0..1 (Frames 1..2), 2 Aufnahmen.
- `800,0`: Shots 2..39 (Frames 3..40), 38 Aufnahmen.

Damit gibt es **39 Paare**, davon **38 mit gleicher Kamera**. Nur das Paar
`01->02` (Frames 2->3) ist ein Kamerawechsel und wird nicht gezaehlt.

## 2. Wichtige Einschraenkung der 8-Bit-Seite in diesem Dump

Fuer Shots 2..39 liest `r*.ppm` nachweislich **Fenster 0**, waehrend `h*.ppm`
das Fenster `sdX=800` zeigt. Das Skript prueft je Aufnahme die Median-Abweichung
zum Hintergrund fuer Fenster 0 und Fenster 800; fuer alle 38 Aufnahmen gewinnt
Fenster 0 (Spalte `r_win` in `paare_issue41h.csv`). Ursache ist der
Debugstand `HD_REF_WINDOW_ZERO` des Vorgaengers (`refCol=0`). Beispiel Shot 10:
`r*.ppm` Median-Abweichung 8 gegen Fenster 0, aber 114 gegen Fenster 800;
`h*.ppm` umgekehrt 1 gegen Fenster 800, 118 gegen Fenster 0.
Bild: `reports/konform/issue41/issue41h/fenster_vergleich_shot10.png`.

Damit sind HD und 8-Bit fuer 36 der 38 gleiche-Kamera-Paare **nicht dasselbe
Fenster**. Ein direkter Pixelvergleich HD/8-Bit ist dort nicht zulaessig. Die
Zaehlung wird deshalb je Seite in ihrem eigenen Fenster gemacht und nur
innerhalb derselben Kamera verglichen. Die Debug-Aenderung wurde nicht benutzt,
vor dem Commit gesichert und zurueckgenommen
(`.lane-a41h-backup/gfx-HD_REF_WINDOW_ZERO.diff`).

## 3. Huhn-Flaeche je Frame

Kostuem 0070 wird in 38 Frames auf dem Schirm gezeichnet (Frames 2..39);
2 Aufrufe sind off-screen. HD-Box `584,600..730,731` (Frames 2..36) bzw.
`586,604..732,734` (Frames 37..40), 8-Bit-Screenbox `292,300..365,365` bzw.
`293,302..366,367`.

- **HD-Huhnpixel je Frame:** Frame 2 = **432**, Frames 3..39 = **0**.
  Das Huhn ist im HD-Komposit des Fensters 800 also durchgehend nicht sichtbar.
- **8-Bit-Boxpixel je Frame (Fenster 0):** Frames 2..36 = **881**,
  Frames 37..39 = **872**. Das ist jedoch Inhalt des Fensters 0, nicht das Huhn
  bei Raum-x ~1065; es belegt keine Huhn-Praezenz auf der 8-Bit-Seite.

## 4. Verschwundene Pixel je Paar (gleiche Kamera)

"Huhn-Flaeche, in N Huhn und in N+1 Hintergrund": **HD max = 0, Summe = 0;
8-Bit max = 0, Summe = 0** in allen **37** gleiche-Kamera-Paaren, deren
Frame N ein Huhn hat. Das Paar `00->01` (Frames 1->2) hat in Frame 1 noch
keinen Huhn-Zeichenaufruf und daher keinen Huhn-Anteil. Es gibt also keinen
Hennausfall zwischen zwei Frames gleicher Kamera.

Ganzbild (jeder Vordergrund, nicht nur das Huhn), Pixel in N Vordergrund und
in N+1 Hintergrund:

| Paar | Frames | Kamera | HD verschwunden | 8-Bit verschwunden |
|---|---|---|---:|---:|
| 00->01 | 1->2 | 0,0 | 4330 | 514 |
| 01->02 | 2->3 | 0,0->800,0 | Kamerawechsel, nicht gezaehlt | - |
| 02->03 | 3->4 | 800,0 | 79 | 31 |
| 03->04 | 4->5 | 800,0 | 35 | 5 |
| 04->05 | 5->6 | 800,0 | 42 | 8 |
| 05->06 | 6->7 | 800,0 | 27 | 4 |
| 06->07 | 7->8 | 800,0 | 89 | 11 |
| 07->08 | 8->9 | 800,0 | 59 | 10 |
| 08->09 | 9->10 | 800,0 | 45 | 10 |
| 09->10 | 10->11 | 800,0 | 68 | 12 |
| 10->11 | 11->12 | 800,0 | 91 | 16 |
| 11->12 | 12->13 | 800,0 | 148 | 22 |
| 12->13 | 13->14 | 800,0 | 92 | 18 |
| 13->14 | 14->15 | 800,0 | 182 | 26 |
| 14->15 | 15->16 | 800,0 | 120 | 17 |
| 15->16 | 16->17 | 800,0 | 63 | 5 |
| 16->17 | 17->18 | 800,0 | 63 | 7 |
| 17->18 | 18->19 | 800,0 | 126 | 20 |
| 18->19 | 19->20 | 800,0 | 235 | 34 |
| 19->20 | 20->21 | 800,0 | 83 | 10 |
| 20->21 | 21->22 | 800,0 | 151 | 21 |
| 21->22 | 22->23 | 800,0 | 81 | 12 |
| 22->23 | 23->24 | 800,0 | 63 | 11 |
| 23->24 | 24->25 | 800,0 | 125 | 12 |
| 24->25 | 25->26 | 800,0 | 44 | 6 |
| 25->26 | 26->27 | 800,0 | 73 | 12 |
| 26->27 | 27->28 | 800,0 | 29 | 5 |
| 27->28 | 28->29 | 800,0 | 6 | 0 |
| 28->29 | 29->30 | 800,0 | 25 | 3 |
| 29->30 | 30->31 | 800,0 | 89 | 8 |
| 30->31 | 31->32 | 800,0 | 130 | 22 |
| 31->32 | 32->33 | 800,0 | 49 | 5 |
| 32->33 | 33->34 | 800,0 | 79 | 10 |
| 33->34 | 34->35 | 800,0 | 35 | 5 |
| 34->35 | 35->36 | 800,0 | 42 | 8 |
| 35->36 | 36->37 | 800,0 | 1511 | 120 |
| 36->37 | 37->38 | 800,0 | 293 | 26 |
| 37->38 | 38->39 | 800,0 | 159 | 19 |
| 38->39 | 39->40 | 800,0 | 45 | 10 |

Die beiden grossen HD-Werte sind **kein Huhn**: `00->01` (4330) verteilt sich
ueber die Bildbreite `87..627` in Screen-x, `35->36` (1511) liegt bei
Screen-x `5..291`, also links der Huhn-Box `292..365`. Alle uebrigen
gleiche-Kamera-Paare liegen bei hoechstens 293 HD- bzw. 34 8-Bit-Pixeln.
Das Huhn selbst hat in der HD-Box 0 verschwundene Pixel.

## Befund

**Kein Ausfall in Hennengroesse** zwischen Frames gleicher Kamera. In allen
37 gleiche-Kamera-Paaren mit Huhn in Frame N: Huhn-Flaeche verschwunden
HD **0** / 8-Bit **0**;
groesster Ganzbild-Verlust HD 4330 Pixel (Paar 1->2, ueber die ganze Breite,
keine Huhnform), danach 1511 (Paar 36->37, links der Huhn-Box). Ein
zeitweises Verschwinden des Huhns oder eines huhngrossen Bildteils ist in
diesem Dump nicht belegt.

Nebenbefund, nicht Teil der Paar-Aussage: Das Huhn ist im HD-Komposit der
Frames 3..40 **durchgehend** nicht sichtbar (HD-Huhnflaeche 0), nicht nur
zeitweise. Ob die 8-Bit-Seite es im selben Fenster 800 zeigt, kann dieser
Dump wegen des Fenster-Versatzes von `r*.ppm` (Fenster 0) **nicht** entscheiden.
Fuer diese Frage waere eine Aufnahme ohne `HD_REF_WINDOW_ZERO` bzw. mit
korrektem Referenzfenster noetig.

## Dateien

- `reports/konform/BEFUND_41h.md` (dieser Befund)
- `reports/konform/issue41/issue41h/measure_issue41h.py`
- `reports/konform/issue41/issue41h/hen_positionen_issue41h.csv`
- `reports/konform/issue41/issue41h/paare_issue41h.csv`
- `reports/konform/issue41/issue41h/zusammenfassung_issue41h.txt`
- `reports/konform/issue41/issue41h/fenster_vergleich_shot10.png`
