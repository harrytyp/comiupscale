# Befund #47f2 – fehlt das Huhn 24 im HD-Bild wirklich?

**Antwort: Nein. In den 191 Offscreen-Frames verliert das HD-Bild kein sichtbares Huhn:** 189 davon sind der Randfall `costume 0068 ... pos=0,372 ... blit=0x225` (sichtbare Breite 0), und in den Frames, in denen der 8-Bit-Pfad tatsaechlich einen sichtbaren Randstreifen malt, sind alle diese Pixel auch im HD-Bild vorhanden (F173: 11 von 11, F175: 14 von 14).

## Ausgangsdaten (47e)

Akteur 24 wird laut Spur vom 8-Bit-Pfad in 191 Frames gezeichnet und vom HD-Pfad als `offscreen` uebersprungen; der HD-Pfad zeichnet ihn in den Bereichen 14-40, 95-156, 158-161, 225-228 und 292-295. Die 191 Offscreen-Frames sind also **nicht** zusammenhaengend F=157..359, sondern schliessen die HD-Zeichenframes 158-161 usw. aus.

```
grep -a 'DRAWHC' reports/konform/issue47e/hd_trace.txt | grep ' i=24 ' | grep -c 'skip=offscreen'
# 191
grep -a 'DRAWHC' reports/konform/issue47e/hd_trace.txt | grep ' i=24 ' | grep 'skip=-' \
  | sed -E 's/.* f=([0-9]+) .*/\1/' \
  | awk 'NR==1{s=$1;p=$1;next} $1==p+1{p=$1;next} {printf "%s-%s ",s,p;s=$1;p=$1} END{print s"-"p}'
# 14-40 95-156 158-161 225-228 292-295
```

Der Randfall selbst steht im 47e-Lauf als Warnung: 189-mal

```
WARNING: hd_trace: costume 0068 frame 18 off-screen (pos=0,372 surf=428x384 blit=0x225)!
```

```
grep -ac 'costume 0068 frame 18 off-screen (pos=0,372 surf=428x384 blit=0x225)' reports/konform/issue47e/run/run.log
# 189
```

`pos=0` ist Bildschirm-x=0, `blit=0x225` heisst sichtbare Blitbreite **0**. In 47e ist Akteur 24 der einzige 0068-Akteur am linken Rand; alle anderen 0068-Akteure stehen bei x=429..568 (Auszug in `reports/konform/issue47f/trace_ausschnitt.txt`, Abschnitt 5). Im Bereich F157-224 wird Akteur 24 nur in F158-161 sichtbar (8bit-x=18, 11, 18, 1; Blitbreite 72, 44, 72, 4); in genau diesen Frames zeichnet auch der HD-Pfad (`skip=-`). Die spaeteren HD-Zeichenfenster sind 225-228 und 292-295.

## Dump-Lauf und Pixelmessung

Der Dump-Lauf mit denselben FIFO-Befehlen (room 9 nach F=60, room 14 nach F=90) musste ab F=14 pausieren, weil das Schreiben der PPMs den Lauf verlangsamt und dadurch der Raum-14-Wiedereintritt eine andere Spielzeit trifft. Dabei verteilt Skript 88 die Huhn-Kostueme neu auf die Akteur-Slots: Im ausgewerteten Lauf ist das Randhuhn **Akteur 22** (costume 0068), nicht 24. Der Randzustand ist derselbe wie bei 47e; Akteur 24 steht in diesem Lauf rechts bei x=569.

Verwendet wurde `run_match_82_112` (FIFO room 9 nach F=82, room 14 nach F=112), damit der Wiedereintritt zeitlich nahe an 47e liegt:

```
RUN=$PWD/reports/konform/issue47f/run_match_82_112 ROOM9_F=82 ROOM14_F=112 \
  reports/konform/issue47f/run_capture_match.sh
python3 reports/konform/issue47f/make_crops.py
python3 reports/konform/issue47f/analyse_pixel.py
```

Die Crops sind mitcommittet; `python3 reports/konform/issue47f/analyse_pixel.py` allein rechnet die folgende Tabelle aus dem Commit nach (der globale Dump-Ordner wird dafuer nicht gebraucht).

Ergebnis im Ausschnitt **Display x=0..40, y=110..150** (F153 = Hintergrundaufnahme ohne sichtbares Randhuhn; Schwelle 25 pro RGB-Kanal):

```
Frame  R_Huhn  H_Huhn  gemeinsam  R_nur(Hintergrund im HD)  H_nur
  153       0       0         0                       0      0
  173      11      11        11                       0      0   (R-Pixel exakt gleich im HD: 11/11)
  175      14      25        14                       0     11   (R-Pixel exakt gleich im HD: 12/14)
```

In allen drei Frames sagt die Spur `DRAW8 ... skip=-` und `DRAWHC ... skip=offscreen` (Auszug `trace_ausschnitt.txt`, Abschnitt 1). Trotzdem ist **kein** 8-Bit-Huhn-Pixel im HD-Bild Hintergrund (`R_nur = 0`). Die 8-Bit-Silhouette liegt bei F173 in Crop-Koordinaten x=0..1, y=12..27, also Display x=0..1, y=122..137 (im 1280x960-HD-Dump x=0..3, y=244..275).

Bilder:
- `reports/konform/issue47f/crops/8bit_F173_links.png` – 8-Bit-Ausschnitt (8x)
- `reports/konform/issue47f/crops/hd_F173_links.png` – HD-Ausschnitt (8x)
- `reports/konform/issue47f/region_marked_F173.png` – HD-Ausschnitt, Huhn-Region rot markiert
- entsprechend fuer F153 (Randfall Breite 0) und F175

## Fazit

Die Differenz `DRAW8 2520` gegen `DRAWHC 2329` ist kein sichtbarer Figurenverlust. `DRAW8 skip=-` ist nur der 8-Bit-Sichtbarkeitstest; am linken Rand ist die sichtbare Blitbreite 0 (bzw. ein 1-4 px schmaler Streifen). Wo der 8-Bit-Pfad wirklich Pixel malt, behaelt das HD-Komposit sie. Ein Fix ist damit nicht belegt und bleibt uncommittet.
