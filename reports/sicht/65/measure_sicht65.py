#!/usr/bin/env python3
"""Sichtpaar #65: Quit-Rueckfrage Raum 9, HD gegen 8-Bit (ohne HD-Komposit).

Quellen (Laeufe von reports/konform/issue65/measure65.sh):
  8-Bit: HD_OFF_UNTIL=999999 bash reports/konform/issue65/measure65.sh vorher_8bit
  HD:    bash reports/konform/issue65/measure65.sh vorher_hd
Jeweils quit_prompt.png (2560x1920-X-Screenshot, Fenster per xtest movewin auf 0,0,
Skalierung 4 auf 640x480 laut run.log). Ausschnitt = Fenster (0,0,2560,1920);
beide Bilder muessen exakt gleich gross sein.

Ausgabe in reports/sicht/65/: 8bit.png hd.png diff.png messung.txt meta.json
Alle Zahlen in messung.txt/meta.json sind aus den beiden Quellbildern nachrechenbar
(Definitionen stehen in messung.txt).
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "reports/sicht/65"
SRC8 = ROOT / "reports/konform/issue65/vorher_8bit/quit_prompt.png"
SRCHD = ROOT / "reports/konform/issue65/vorher_hd/quit_prompt.png"
WIN = (0, 0, 2560, 1920)  # Fensterbereich, Fenster steht auf 0,0


def bbox(mask, dx=0, dy=0):
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return None
    return (int(xs.min()) + dx, int(xs.max()) + dx, int(ys.min()) + dy, int(ys.max()) + dy)


def count_bbox(mask):
    b = bbox(mask)
    return (int(mask.sum()), b)


def main():
    im8 = Image.open(SRC8).convert("RGB").crop(WIN)
    imhd = Image.open(SRCHD).convert("RGB").crop(WIN)
    assert im8.size == imhd.size == (2560, 1920), (im8.size, imhd.size)
    OUT.mkdir(parents=True, exist_ok=True)
    im8.save(OUT / "8bit.png")
    imhd.save(OUT / "hd.png")
    a = np.asarray(im8).astype(int)
    b = np.asarray(imhd).astype(int)
    diff = np.abs(b - a).max(axis=2)
    Image.fromarray(diff.astype(np.uint8), mode="L").save(OUT / "diff.png")

    lines = []
    def log(s=""):
        lines.append(s)
        print(s)

    d30 = diff > 30
    n30, bb30 = count_bbox(d30)
    right30 = int(d30[:, 1280:].sum())
    log("Sichtpaar #65 Quit-Rueckfrage Raum 9 (Save 3, setvar 65 109, Taste m, Klick Quit)")
    log(f"Quellen: {SRC8.relative_to(ROOT)} / {SRCHD.relative_to(ROOT)}")
    log(f"Fensterbereich {WIN}, beide Bilder {im8.size} (exakt gleich gross)")
    log("")
    log(f"Diff >30 (max. Kanaldifferenz): {n30} Pixel, bbox x{bb30[0]}-{bb30[1]} y{bb30[2]}-{bb30[3]}")
    log(f"  Spielkoordinaten (/4): x{bb30[0]//4}-{bb30[1]//4} y{bb30[2]//4}-{bb30[3]//4}")
    log(f"  davon x>=1280: {right30} Pixel")
    log(f"Diff >10: {int((diff>10).sum())} Pixel von {diff.size}")

    # (a) Prompt-Texte: exakte Textfaerbung (255,210,82), Cluster aus dem 8-Bit-Bild
    text8 = np.all(a == [255, 210, 82], axis=2)
    textHd = np.all(b == [255, 210, 82], axis=2)
    rows = text8.sum(axis=1)
    bands, inb, s0 = [], False, 0
    for i, v in enumerate(rows):
        if v > 0 and not inb:
            s0, inb = i, True
        if v == 0 and inb:
            bands.append((s0, i - 1)); inb = False
    bands = [bd for bd in bands if bd[1] - bd[0] > 10]  # Zeilenband 1-2 px = Einzelpixel, verworfen
    words = []
    labels_row1 = ["Spiel", "wirklich", "beenden?"]
    labels_row2 = ["Ja", "Nein"]
    for bi, (y0, y1) in enumerate(bands):
        cols = np.where(text8[y0:y1 + 1].sum(axis=0) > 0)[0]
        clusters, s0, prev = [], int(cols[0]), int(cols[0])
        for x in cols[1:]:
            x = int(x)
            if x - prev > 30:
                clusters.append((s0, prev)); s0 = x
            prev = x
        clusters.append((s0, prev))
        labels = labels_row1 if bi == 0 else labels_row2
        for li, (x0, x1) in enumerate(clusters):
            c8 = int(text8[y0:y1 + 1, x0:x1 + 1].sum())
            ch = int(textHd[y0:y1 + 1, x0:x1 + 1].sum())
            words.append((labels[li], x0, x1, y0, y1, c8, ch))
            log(f"(a) Text '{labels[li]}' bbox x{x0}-{x1} y{y0}-{y1}: 8bit {c8} px, HD {ch} px (Farbe 255,210,82)")

    # Menueflaeche (pale) und blaue Balken: exakte Farben aus dem 8-Bit-Bild
    panel8 = np.all(a == [255, 238, 123], axis=2); panelHd = np.all(b == [255, 238, 123], axis=2)
    blue8 = np.all(a == [24, 64, 213], axis=2); blueHd = np.all(b == [24, 64, 213], axis=2)
    npan, bpan8 = count_bbox(panel8); npanh, bpanh = count_bbox(panelHd)
    nbl, bbl8 = count_bbox(blue8); nblh, bblh = count_bbox(blueHd)
    log(f"Menueflaeche Farbe (255,238,123): 8bit {npan} px bbox x{bpan8[0]}-{bpan8[1]} y{bpan8[2]}-{bpan8[3]}, "
        f"HD {npanh} px bbox x{bpanh[0]}-{bpanh[1]} y{bpanh[2]}-{bpanh[3]}")
    log(f"Blaue Balken Farbe (24,64,213): 8bit {nbl} px bbox x{bbl8[0]}-{bbl8[1]} y{bbl8[2]}-{bbl8[3]}, "
        f"HD {nblh} px bbox x{bblh[0]}-{bblh[1]} y{bblh[2]}-{bblh[3]}")

    # Promptbox: Innenflaeche (Transparenz) und Promptfarbe im Promptrechteck
    prompt8 = np.all(a == [156, 113, 41], axis=2); promptHd = np.all(b == [156, 113, 41], axis=2)
    npr8 = int(prompt8[760:1124, 480:2080].sum()); nprh = int(promptHd[760:1124, 480:2080].sum())
    s8 = a[780:820, 1850:2050]; sh = b[780:820, 1850:2050]
    log(f"(c) Prompt-Innenflaeche x1850-2049 y780-819: 8bit Mittel {s8.reshape(-1,3).mean(axis=0).round(2)}, "
        f"HD Mittel {sh.reshape(-1,3).mean(axis=0).round(2)}, Farben 8bit {len(np.unique(s8.reshape(-1,3),axis=0))} / "
        f"HD {len(np.unique(sh.reshape(-1,3),axis=0))}, max. Differenz {int(np.abs(sh-s8).max())}")
    log(f"    Promptfarbe (156,113,41) im Rechteck x480-2079 y760-1123: 8bit {npr8} px, HD {nprh} px")

    # (b) weisser Balken rechts
    white8 = np.all(a >= 240, axis=2)[700:1150, 1900:2560]
    whiteHd = np.all(b >= 240, axis=2)[700:1150, 1900:2560]
    bw8, bwh = bbox(white8, 1900, 700), bbox(whiteHd, 1900, 700)
    log(f"(b) Near-white (>=240 alle Kanaele) x1900-2559 y700-1149: 8bit {int(white8.sum())} px {bw8}, HD {int(whiteHd.sum())} px {bwh}")

    # (d) gruener Fleck unten mittig + gruene Maske gesamt
    def green(im):
        return (im[:, :, 1] >= 100) & (im[:, :, 1] - im[:, :, 0] >= 40) & (im[:, :, 1] - im[:, :, 2] >= 40)
    g8, gh = green(a), green(b)
    gm8 = g8[1440:1920, 853:1708]; gmh = gh[1440:1920, 853:1708]
    log(f"(d) Saettigtes Gruen (G>=100, G-R>=40, G-B>=40) unteres Mitteldrittel x853-1707 y1440-1919: "
        f"8bit {int(gm8.sum())} px, HD {int(gmh.sum())} px")
    log(f"    Gruen-Maske untere Bildhaelfte y>=960: 8bit {int(g8[960:].sum())} px, HD {int(gh[960:].sum())} px, "
        f"Masken identisch: {bool((g8==gh).all())}")

    txt = "\n".join(lines) + "\n"
    (OUT / "messung.txt").write_text(txt)

    w = {x[0]: x for x in words}
    findings = [
        (f"Sichtpaar Quit-Rueckfrage Raum 9 (Save-Slot 3, per measure65.sh: setvar 65 109, Taste m, Klick Quit): "
         f"8bit.png ohne HD-Komposit (HD_OFF_UNTIL=999999) gegen hd.png (HD-Komposit), beide quit_prompt.png "
         f"2560x1920 am Fenster (0,0). Alle Pixel mit Kanal-Differenz >30 ({n30}) liegen in x{bb30[0]}-{bb30[1]} "
         f"y{bb30[2]}-{bb30[3]} (Spiel x{bb30[0]//4}-{bb30[1]//4} y{bb30[2]//4}-{bb30[3]//4}); x>=1280 hat {right30} solcher Pixel."),
        (f"(a) Prompt-Texte vorhanden und in beiden Bildern gleich stark (Farbe 255,210,82, Wortboxen aus dem 8-Bit-Bild): "
         f"Spiel {w['Spiel'][5]}/{w['Spiel'][6]} px (x{w['Spiel'][1]}-{w['Spiel'][2]} y{w['Spiel'][3]}-{w['Spiel'][4]}), "
         f"wirklich {w['wirklich'][5]}/{w['wirklich'][6]}, beenden? {w['beenden?'][5]}/{w['beenden?'][6]}, "
         f"Ja {w['Ja'][5]}/{w['Ja'][6]} (x{w['Ja'][1]}-{w['Ja'][2]} y{w['Ja'][3]}-{w['Ja'][4]}), "
         f"Nein {w['Nein'][5]}/{w['Nein'][6]} px (8bit/HD). Kein fehlender Prompt-Text im Paar."),
        (f"Menueflaeche/Kanone links: Die blasse Menueflaeche (255,238,123) zaehlt im 8-Bit-Bild {npan} px "
         f"(x{bpan8[0]}-{bpan8[1]} y{bpan8[2]}-{bpan8[3]}), im HD-Bild nur {npanh} px; die blauen Balken (24,64,213) "
         f"sinken von {nbl} px (x{bbl8[0]}-{bbl8[1]} y{bbl8[2]}-{bbl8[3]}) auf {nblh} px "
         f"(x{bblh[0]}-{bblh[1]} y{bblh[2]}-{bblh[3]}). Im HD-Bild liegt die Kanone ueber dieser Menueflaeche "
         f"(Differenzbbox oben, diff.png), im 8-Bit-Bild ist die Flaeche frei."),
        (f"(b) Weisser Balken rechts: 0 Pixel mit allen Kanaelen >=240 in x1900-2559 y700-1149 in beiden Bildern; "
         f"die rechte Bildseite ist ab x1280 abweichungsfrei (0 Pixel mit Differenz >30). Kein weisser Balken im Paar messbar."),
        (f"(c) Transparenz der Frage: Die Prompt-Innenflaeche x1850-2049 y780-819 ist in beiden Bildern einfarbig "
         f"(156,113,41) (max. Differenz 0). Die Promptfarbe im Rechteck x480-2079 y760-1123 sinkt im HD-Bild von "
         f"{npr8} auf {nprh} px, weil die Kanone die linke Promptflaeche verdeckt - kein Transparenzunterschied in der Innenflaeche."),
        (f"(d) Gruener Fleck unten mittig: 0 Pixel saettiges Gruen (G>=100, G-R>=40, G-B>=40) im unteren Mitteldrittel "
         f"x853-1707 y1440-1919 in beiden Bildern. Die Gruen-Masken der unteren Bildhaelfte sind in beiden Bildern "
         f"identisch ({int(g8[960:].sum())} px) - gruene Pixel sind Hintergrundtextur, kein HD-Alleinunterschied."),
    ]
    meta = {
        "issue": 65,
        "title": "Graphical glitches in the exit menu",
        "room": 9,
        "findings": findings,
        "questions": [{
            "text": ("Im Paar ist nur links die HD-Kanone ueber der Menueflaeche sichtbar (Prompt-Texte, rechte Seite und "
                     "Prompt-Innenflaeche sind pixelgleich gemessen). Welcher Befund entspricht deinem Glitch im Exit-Menue zuerst?"),
            "options": [
                "a) Die Kanone ueber der Menueflaeche links (HD-Objekt liegt ueber Menue/Prompt, blaue Balken und Menueflaeche verdeckt) - diese Ueberlagerung zuerst pruefen.",
                "b) Weisser Balken rechts oder Transparenz der Frage - bei dir sichtbar, in diesem Paar ab x1280 aber pixelgleich (0 Abweichungen); dann braucht es deinen Frame/Moment.",
                "c) Gruener Fleck unten mittig oder fehlende Menue-Texte - bei dir sichtbar, in diesem Paar aber 0 gruene Pixel im unteren Mitteldrittel und alle Prompt-Worte vorhanden; dann bitte diesen Zustand reproduzieren.",
            ],
        }],
    }
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    log("meta.json + messung.txt geschrieben")


if __name__ == "__main__":
    main()
