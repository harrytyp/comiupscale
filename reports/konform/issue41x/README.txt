Issue #41x: Warum die rechte Henne in Raum 14 durchscheinend gezeichnet wird
Lane comi-c, Branch fix/lane-c41x, Stand 2026-12-09. Kein Fix, nur Ursache.
Alle Zahlen eigene Messung, ausser wo ausdruecklich "uebernommen" steht.

1. Kurzfassung
Die rechte Henne des gelieferten Ausschnitts ist Kostuem 0070, Cel 6, nicht
0068. Ihre HD-Textur ist zu 78,27 Prozent voll transparent (Alpha 0) und nur
zu 6,83 Prozent voll deckend (Alpha 255); die restlichen 14,90 Prozent liegen
zwischen 1 und 254. Der HD-Zeichner nimmt deshalb den Alpha-Pfad: deckende
Punkte schreibt er voll, Teilpunkte blendet er mit ihrem Textur-Alpha ein, und
Alpha-0-Punkte holen den HD-Hintergrund zurueck (Palmen). Der Schattenzweig
wird nicht benutzt, weil _shadowMode 3 ist und der Code nur Modus 1 als echten
Schatten behandelt (gfx.cpp:4234). Es wird auch kein Alpha-Wert vom Zeichenweg
gesetzt; die Durchsichtigkeit steckt in der Textur und wird im Alpha-Zweig nur
ausgelesen und angewendet.

Damit ist die Vorgabe "Durchsichtigkeit kommt nicht aus der Textur" auf 0068
gestuetzt, aber nicht auf die tatsaechlich betroffene Henne. Die transparente
Zahl 68.606 aus der Vorgabe ist genau die Alpha-0-Zahl von 0068/Cel 6 (eigene
Nachzaehlung). Die rechte Henne traegt jedoch 0070/Cel 6, und dort ist die
Alpha-0-Zahl 128.639. Der Irrtum ist die Kostuem-Nummer, nicht der Zeichenweg.

2. Welche Henne im gelieferten Bild steht
Der gelieferte Ausschnitt reports/konform/issue41w/hd_raum14_hennen_detail.png
ist ein 2x-Ausschnitt aus reports/konform/issue41w/hd_raum14_hennen_h00131.png.
Nachgerechnet per Rastervergleich: Ausschnitt 1880x560 bei Skalierung 2 ist der
Bereich (180,520) bis (1120,840) der 1280x960-Aufnahme, mittlere absolute
Farbabweichung 1,79. h00131 ist Frame 394, Kamera xstart=600 (frames.txt,
cam.txt). Das ist nicht Frame 131 und nicht xstart=200.

Der Trace des 41w-Laufs nennt fuer Frame 394:
  F=394 DRAW kostuem actor=18 costume=0070 cel=6 hd=(1968,1200) 8bit=(492,300) blit=293x263 sort=365
Diese Zeile steht in reports/konform/issue41w/force_hd_state.log und passt zur
Lage im Ausschnitt (rechte Henne). Die linke Henne ist actor=19, costume=0068,
Cel 0 an hd=(608,1204), also ein anderes Kostuem.

Hinweis zur Auftragslage: Die Vorgabe nennt "Frame 131, xstart=200, Akteur 19,
Kostuem 0068, Cel 6". Im 41w-Lauf gibt es bei Frame 131 tatsaechlich einen
DRAW von actor=19/costume=0068/cel=6. Das gelieferte Detailbild stammt aber
nachweislich aus h00131 (Frame 394, xstart=600) und zeigt rechts 0070/Cel 6.
Beides ist unten belegt; ich habe die Vorgabe nicht neu gesucht, sondern nur
die im Bild sichtbare Henne mit dem Trace abgeglichen.

3. Trace-Einbau (nur env-gated)
In scummvm/fork/engines/scumm/gfx.cpp im HD-Kostuempfad, direkt nach Auswahl
und Abdunkeln der HD-Flaeche, vor der Gueltigkeitspruefung:
  gfx.cpp:4279  sampleHdAlpha(...) sucht ab der Bildmitte die erste Zeile mit
                einem gedeckten Punkt und dort den mittleren gedeckten Punkt.
  gfx.cpp:4353  hdPrintf("TRACE41 actor=... number=... akos=... cel=...
                shadowMode=... sichtbar=... layer=... alphaBody=...
                alphaOrig=... body=(x,y) surf=WxH branch=...")
Nur mit HD_TRACE_DRAW=1. Ohne die Variable bleibt der Normallauf unveraendert.
Reproduktion des Builds:
  bash /opt/data/projects/comi-hd/autopilot/build-lane.sh \
    /opt/data/worktrees/comi-c/scummvm/fork/build-x11

4. Laeufe
Kurzlauf (in reports/konform/issue41x/run_41x.sh):
  HD_TRACE_DRAW=1 HD_SPY=1 HD_SCROLL_TEST=1 HD_SCROLL_HOLD=40
  HD_SCROLL_STEP=200 HD_CAPTURE_ROOM=14 HD_CAPTURE_MS=25000
  HD_DUMP_DIV=1 HD_DUMP_SEQ=1 HD_EXIT_AFTER=400
  --boot-param=14 comi
Ergebnis: 134 HD-Aufnahmen, Kamera xstart 0/200/400/600. In diesem Lauf wurde
0070 nicht sichtbar gezeichnet (Actor 19/0070 stand ausserhalb).

Langlauf (run_41x_long.sh, gleiche Umgebung, HD_EXIT_AFTER=640): 200
HD-Aufnahmen, zusaetzlich xstart=800. Hier wird 0070/Cel 6 ab Frame 239
sichtbar gezeichnet. Die entscheidenden Zeilen stehen in trace_41x.txt.

5. Logzeile aus dem echten Frame
Aus reports/konform/issue41x/run_long/hd_state.log:
  F=394 TRACE41 actor=18 number=18 akos=0070 cel=6 shadowMode=3 sichtbar=1
        layer=0 alphaBody=32 alphaOrig=32 body=(318,192) surf=428x384 branch=alpha
  F=394 DRAW kostuem actor=18 costume=0070 cel=6 hd=(1968,1200)
        8bit=(492,300) blit=293x263 sort=365
Fuer die Kamera xstart=200 (erste gezeichnete Stelle, F=239/240):
  F=239 TRACE41 actor=18 number=18 akos=0070 cel=6 shadowMode=3 sichtbar=1
        layer=0 alphaBody=32 alphaOrig=32 body=(318,192) surf=428x384 branch=alpha
  F=239 DRAW kostuem actor=18 costume=0070 cel=6 hd=(2768,1200)
        8bit=(692,300) blit=85x263 sort=365
Bei F=131/xstart=200 ist dieselbe Textur im Trace vorhanden (alphaBody=32,
branch=alpha), aber noch nicht gezeichnet, weil der Akteur in diesem Moment
ausserhalb des Fensters steht. Der erste gezeichnete 0070/Cel-6-Frame mit
xstart=200 ist F=239.

Die Felder im Klartext: actor=18 (auch number=18), akos=0070, cel=6,
shadowMode=3, sichtbar=1, layer=0, Alpha an der Koerperstelle (318,192) ist 32
vor und nach einer eventuellen Schattenbehandlung, Flaeche 428x384.
Zweig: alpha (Alpha-Blend), nicht schatten, nicht normal.

6. Gemessene Textur (eigene Zaehlung, Alpha-Kanal, Cel 6, 428x384 = 164.352)
  Datei hd/costumes/LFLF_0014_AKOS_0067_aframe_6.png: 85.726 deckend,
    100.117 transparent, 14.461 teiltransparent
  LFLF_0014_AKOS_0068_aframe_6.png: 83.928 deckend,
    68.606 transparent, 11.818 teiltransparent
  LFLF_0014_AKOS_0069_aframe_6.png: 85.726 deckend,
    100.117 transparent, 14.461 teiltransparent
  LFLF_0014_AKOS_0070_aframe_6.png: 11.218 deckend (6,83 Prozent),
    128.639 transparent (78,27 Prozent), 24.495 teiltransparent
    (14,90 Prozent), davon 8.670 mit Alpha 1..64 und 15.825 mit 65..254;
    mittleres Alpha der nichttransparenten Punkte 160,6.
Nachrechnen:
  python3 - <<'PY'
  from PIL import Image
  import numpy as np
  for akos in ['0067','0068','0069','0070']:
      a = np.asarray(Image.open(
          f'/opt/data/local/comi-hd-repo/hd/costumes/LFLF_0014_AKOS_{akos}_aframe_6.png'
      ).convert('RGBA'))[:,:,3]
      print(akos, int((a==255).sum()), int((a==0).sum()),
            int(((a>0)&(a<255)).sum()))
  PY
Die Zahl 68.606 aus der Vorgabe (uebernommen, nicht von mir) ist identisch mit
der Alpha-0-Zahl von 0068/Cel 6. Das bestaetigt, dass dort 0068 gemessen wurde.

7. Bildbeleg
reports/konform/issue41x/hd_raum14_henne_0070_cel6_f391_original.png ist der
1:1-Ausschnitt (500x420) aus h00130, Frame 391, Kamera xstart=600, rechte Henne
0070/Cel 6 an HD (1968,1200). Im 300x293-Blitzfeld sind nur 186 Punkte (0,21
Prozent) mehr als 8 Farbstufen vom HD-Hintergrund entfernt; 99,79 Prozent
liegen innerhalb 8 Stufen. Die Palmen bleiben also fast ueberall stehen, nur
ein schwacher Rand/Umriss ist zu sehen. Nachrechnen mit dem Vergleich gegen
hd/backgrounds/bg_0014.png an x+2400 (camX bei xstart=600):
  Schwelle 0: 99,71 Prozent gleich Hintergrund
  Schwelle 2: 99,72 Prozent
  Schwelle 8: 99,79 Prozent
  Schwelle 24: 99,85 Prozent
Die entsprechende 41w-Aufnahme h00131 (Frame 394) liegt bei 85,77 Prozent
innerhalb 2 Stufen und 96,51 Prozent innerhalb 8 Stufen, hat also denselben
Charakter (fast durchsichtig, nur wenige Randpunkte). Der Unterschied zwischen
beiden Laeufen ist die Animationsphase der Henne.

8. Zeichenzweig und Codezeilen
- Schatten wird nur bei _shadowMode == 1 behandelt: gfx.cpp:4234
  `const bool istSchatten = (a->_shadowMode == 1);`
  Hier ist _shadowMode 3, also ist istSchatten false. Der Schatten-Alpha-Setzer
  gfx.cpp:4324 `const uint32 a = (c >> 24) * 55 / 100; row[sx2] = (a << 24);`
  wird nicht ausgefuehrt.
- Alpha wird aus der Textur gelesen: gfx.cpp:4631
  `uint8 alpha = (pix >> 24) & 0xFF;`
- Teilpunkte laufen in den Alpha-Blend: gfx.cpp:4700
  `} else if (alpha > 0) {` ... `dstRow[ox] = ((sr*alpha + dr*(255-alpha))/255) | ...`
  Der Alpha-Wert ist dort der Texturwert, kein vom Zeichner gesetzter Faktor.
- Alpha-0-Punkte holen den HD-Hintergrund zurueck: gfx.cpp:4721 ff., konkret
  gfx.cpp:4818 `dstRow[ox] = bgPix[0] | (bgPix[1] << 8) | (bgPix[2] << 16) | (0xFF << 24);`
  Deshalb scheinen die Palmen durch den Koerper: es ist derselbe HD-Hintergrund,
  der an diesen Stellen wieder eingesetzt wird.
- Voll deckende Punkte (Alpha 255) werden normal geschrieben: gfx.cpp:4689
  `if (alpha == 255) { ... dstRow[ox] = pix; ... }`. Das sind bei 0070/Cel 6
  nur 6,83 Prozent der Textur, daher steht fast nur die Kontur.

9. Ergebnis
Die rechte Henne wird nicht wegen _shadowMode 1 und nicht wegen eines vom
Zeichenweg gesetzten Alphas durchscheinend gezeichnet, sondern weil ihre
HD-Textur 0070/Cel 6 fast vollstaendig Alpha 0 und nur niedriges Teilalpha
traegt. Der HD-Zeichner wendet diese Texturwerte im Alpha-Pfad an; Alpha-0
holt den Hintergrund zurueck. Ein Fix muesste an der Textur 0070/Cel 6
ansetzen (Extraktion/Pack) oder pruefen, ob 0070 ueberhaupt als sichtbare
Figur gemeint ist. In diesem Lauf wurde nichts davon geaendert, hd/ blieb
unangetastet.

10. Dateien
  reports/konform/issue41x/README.txt
  reports/konform/issue41x/trace_41x.txt
  reports/konform/issue41x/run_41x.sh
  reports/konform/issue41x/run_41x_long.sh
  reports/konform/issue41x/hd_raum14_henne_0070_cel6_f391_original.png
  reports/konform/issue41x/run/        (Logs Kurzlauf, untracked)
  reports/konform/issue41x/run_long/   (Logs Langlauf, untracked)
  reports/sicht/41/meta.json           (Befund #41x ergaenzt)
  reports/sicht/41/index.html          (neu gebaut)
  reports/sicht/41/hd_raum14_henne_0070_cel6_f391_original.png
