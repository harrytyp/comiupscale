#!/usr/bin/env python3
"""Baut die Uebersichtsseite fuer die Sichtfreigabe.

Eine Seite, ein Abschnitt je offenem Punkt: was das Problem ist, was geaendert
wurde, was gemessen wurde, und eine Frage mit drei Antworten in ganzen Saetzen.
Bilder werden relativ eingebunden, damit die Seite klein bleibt.
"""
import html
from pathlib import Path

SICHT = Path(__file__).resolve().parent.parent / "reports" / "sicht"
OUT = SICHT / "uebersicht.html"

UML = {
    "Stueck": "Stück", "fuehrt": "führt", "Gegenstaende": "Gegenstände",
    "ueberspringen": "überspringen", "geaendert": "geändert", "Groesse": "Größe",
    "gross": "groß", "ueberein": "überein", "gehoert": "gehört", "haengt": "hängt",
    "spaete": "späte", "geoeffnet": "geöffnet", "Flaechen": "Flächen",
    "faellt": "fällt", "schliessen": "schließen", "liess": "ließ",
    "koennen": "können", "Kostueme": "Kostüme", "unveraendert": "unverändert",
    "vergroessert": "vergrößert", "hoechstens": "höchstens", "zurueck": "zurück",
    "Vergroesserung": "Vergrößerung", "Schliessen": "Schließen",
}


def de(s: str) -> str:
    for k, v in UML.items():
        s = s.replace(k, v)
    return s

PUNKTE = [
    {
        "nr": 16,
        "titel": "Ein aufgenommener Gegenstand bleibt an seiner Stelle stehen",
        "worum": "Im Schatzraum kann man einen Diamanten aufnehmen. Danach blieb an der alten Stelle weiter ein "
                 "Stueck Diamant zu sehen, einmal als alte 8-Bit-Grafik, einmal als HD-Textur. Der Gegenstand war "
                 "weg, das Bild aber nicht.",
        "geaendert": "Das Spiel fuehrt aufgenommene Gegenstaende weiter in einer Liste, obwohl sie nicht mehr im Raum "
                     "liegen. Wir ueberspringen diese Eintraege jetzt, sowohl beim Zeichnen der alten Grafik als auch "
                     "beim Zeichnen der HD-Textur.",
        "gemessen": "Vorher waren 1627 von 2304 Pixeln im Diamant-Rechteck deutlich anders als der Hintergrund, "
                    "nachher 0 von 2304. Der Beutel daneben ist unveraendert und deckt sich mit der Originalgrafik.",
        "bild": "Links die alte 8-Bit-Grafik, rechts der HD-Stand nach dem Fix. Du siehst den Schatzraum; der "
                "Diamant ist an seiner Stelle nicht mehr doppelt vorhanden.",
        "frage": "Ist der Fehler damit fuer dich erledigt?",
        "optionen": [
            "Ja, ich sehe keinen Rest mehr, der Punkt kann geschlossen werden.",
            "Ich will es erst im normalen Spielverlauf sehen, also Raum betreten, Diamant aufnehmen, weiterlaufen.",
            "Nein, es ist noch etwas zu sehen. Dann beschreibe bitte kurz wo, ich messe dort weiter.",
        ],
    },
    {
        "nr": 20,
        "titel": "Der Strand wurde doppelt vergroessert dargestellt",
        "worum": "Der erste Raum, in dem das Bild seitlich scrollt, ist der Strand. Dort war alles zu gross: die "
                 "Grafik wurde zweimal skaliert, einmal vom HD-Pack und einmal vom Spiel.",
        "geaendert": "Die Skalierung wird jetzt nur noch einmal angewendet. Im Log steht der Faktor 4 und die "
                     "erwartete Groesse, nicht mehr das Doppelte.",
        "gemessen": "Die beiden Bilder des Strandes stimmen zu 90,7 Prozent ueberein; 8,2 Prozent der Pixel weichen "
                    "stark ab, vor allem an Kanten. Das Kriterium dafuer steht jetzt in der Messdatei.",
        "bild": "Links die alte 8-Bit-Grafik, rechts der HD-Stand. Achte auf die Groesse der Palmen und auf den "
                "Boden, nicht auf einzelne Pixel.",
        "frage": "Sieht der Strand fuer dich richtig aus?",
        "optionen": [
            "Ja, die Groesse stimmt, der Punkt kann geschlossen werden.",
            "Ich will es mit bewegter Kamera sehen, also einmal durch den Raum laufen.",
            "Nein, es ist noch zu gross oder zu klein. Dann beschreibe bitte, was nicht passt.",
        ],
    },
    {
        "nr": 26,
        "titel": "Auf den Schiffskarten wanderte eine Flagge mit der Kamera",
        "worum": "In den Kartenkaempfen mit dem Schiff gab es zwei Fehler: um das Boot herum lag ein Rechteck, in dem "
                 "das Meer anders aussah, und ein Windsack bewegte sich mit der Kamera mit, obwohl er zum Boden gehoert.",
        "geaendert": "Die Flagge haengt jetzt am Ort und nicht mehr an der Kamera. Ausserdem wird die zweite, "
                     "verschobene Flagge nicht mehr gezeichnet.",
        "gemessen": "Vorher gab es 10 Zeilen im Log, in denen die zweite Flagge um 18 Pixel versetzt gezeichnet wurde, "
                    "nachher 0. Die regulaere Flagge steht bei y=383, die Angabe y=346 im alten Bericht war falsch.",
        "bild": "Links die alte 8-Bit-Grafik, rechts der HD-Stand. Die Flagge ist der kleine Windsack am Rand.",
        "frage": "Stimmt die Position der Flagge jetzt?",
        "optionen": [
            "Ja, die Flagge steht fest, der Punkt kann geschlossen werden.",
            "Ich will das Meer-Rechteck nochmal sehen, das war der zweite Teil des Fehlers.",
            "Nein, es wandert noch etwas mit. Dann beschreibe bitte, welches Objekt.",
        ],
    },
    {
        "nr": 15,
        "titel": "Inventarsymbole blitzten im Spiel auf",
        "worum": "Wenn das Inventar geschlossen war, waren trotzdem manchmal Inventarsymbole im Spielbild zu sehen. "
                 "Ausserdem wurden Kostueme ueber den Inventarhintergrund gezeichnet, statt dahinter zu liegen.",
        "geaendert": "Das Inventarbrett liegt jetzt als spaete Ebene oben, und Symbole von Gegenstaenden, die nicht "
                     "mehr im Inventar sind, werden nicht mehr gezeichnet.",
        "gemessen": "Das Brett deckt 1.034.000 Pixel, der Unterschied zur Vorlage liegt im Mittel bei 2,04 von 255. "
                    "In 18 von 18 Aufnahmen ist das Ergebnis gleich. Ehrliche Grenze: mit den vorhandenen "
                    "Spielstaenden ist das Inventar leer, deshalb liess sich das Aufblitzen nicht nachstellen.",
        "bild": "Links die alte 8-Bit-Grafik, rechts der HD-Stand. Beide zeigen dieselbe Szene mit geoeffnetem "
                "Inventar, weil sich der Fehler nur dort zeigt.",
        "frage": "Reicht dir das als Beleg, oder soll ich es mit einem echten Spielverlauf nachstellen?",
        "optionen": [
            "Ja, das reicht, der Punkt kann geschlossen werden.",
            "Nein, ich will es mit einem Spielstand sehen, in dem Gegenstaende im Inventar liegen.",
            "Ich sehe noch etwas anderes. Dann beschreibe bitte, was genau.",
        ],
    },
    {
        "nr": 4,
        "titel": "An einigen Stellen scheint die alte Grafik durch",
        "worum": "An Stellen, an denen HD-Grafik liegt, waren einzelne Flaechen in der alten Farbe zu sehen, oft "
                 "magenta. Das faellt vor allem an Figuren auf, die keine HD-Vorlage haben.",
        "geaendert": "In diesem Punkt wurde nichts am Code geaendert, wir haben nur gemessen, wo die Reste herkommen.",
        "gemessen": "Im Raum 12 sind 2297 von 4.915.200 Pixeln magenta, im Raum 44 sind es 3879, im Raum 9 nur 102. "
                    "Im Raum 25 sind es 68.592, und die verschwinden alle, wenn man die Figuren abschaltet. Das ist "
                    "also die Banjo-Figur und gehoert zum Punkt 27, nicht hierher.",
        "bild": "Links die alte 8-Bit-Grafik, rechts der HD-Stand. Die magenta Flaeche ist das, was fehlt.",
        "frage": "Kann der Punkt als erledigt gelten, wenn nur noch Figuren betroffen sind?",
        "optionen": [
            "Ja, schliessen. Der Rest sind Figuren ohne HD-Vorlage, das ist ein eigener Punkt.",
            "Nein, ich will zuerst die Figuren mit HD-Vorlage versehen.",
            "Ich sehe eine magenta Flaeche, die keine Figur ist. Dann beschreibe bitte, wo.",
        ],
    },
    {
        "nr": 35,
        "titel": "Der Mauszeiger flackerte, bis man einmal geklickt hat",
        "worum": "Der Zeiger flackerte beim Start, bis man das erste Mal geklickt hat. Nach der Schiffansicht kam das "
                 "Flackern zurueck. Ausserdem erschien bei jedem Raumwechsel kurz ein Wartesymbol.",
        "geaendert": "Am Verhalten haben wir nichts geaendert, weil der Fehler auf dem aktuellen Stand nicht mehr "
                     "auftritt. Wir haben eine Messhilfe eingebaut, die nur auf Wunsch aktiv ist und die Cursorflaeche "
                     "aufzeichnet.",
        "gemessen": "Die beiden Cursorflaechen unterscheiden sich in 37 von 4480 Pixeln, hoechstens 6 Stufen pro "
                    "Kanal. Das Wartesymbol erscheint genau einmal je Raumwechsel und ist 105 bis 391 Millisekunden "
                    "sichtbar.",
        "bild": "Links die alte 8-Bit-Grafik, rechts der HD-Stand. Der Zeiger ist klein, deshalb ist der Unterschied "
                "auf dem Bild schwer zu sehen.",
        "frage": "Soll der Punkt geschlossen werden, obwohl wir den Fehler nicht mehr nachstellen koennen?",
        "optionen": [
            "Ja, schliessen. Wenn er wieder auftritt, mache ich einen neuen Punkt auf.",
            "Nein, ich sehe das Flackern noch. Dann beschreibe bitte, wann genau.",
            "Nur das Wartesymbol beim Raumwechsel soll noch untersucht werden.",
        ],
    },
]


def bild(nr: int, name: str) -> str:
    p = SICHT / str(nr) / name
    return f"{nr}/{name}" if p.exists() else ""


def main() -> int:
    teile = []
    for p in PUNKTE:
        nr = p["nr"]
        links = bild(nr, "8bit.png")
        rechts = bild(nr, "hd.png")
        opts = "".join(
            f'<li><span class="k">{chr(97 + i)})</span> {html.escape(de(o))}</li>'
            for i, o in enumerate(p["optionen"])
        )
        bildblock = ""
        if links and rechts:
            bildblock = (
                '<div class="paar">'
                f'<figure><img src="{links}" alt="8bit"><figcaption>alt, ohne HD-Pack</figcaption></figure>'
                f'<figure><img src="{rechts}" alt="hd"><figcaption>neu, mit HD-Pack</figcaption></figure>'
                "</div>"
            )
        teile.append(f"""
<section>
  <h2><span class="nr">#{nr}</span> {html.escape(de(p['titel']))}</h2>
  <h3>Worum es geht</h3>
  <p>{html.escape(de(p['worum']))}</p>
  <h3>Was wir geändert haben</h3>
  <p>{html.escape(de(p['geaendert']))}</p>
  <h3>Was gemessen wurde</h3>
  <p>{html.escape(de(p['gemessen']))}</p>
  {bildblock}
  <p class="hinweis">{html.escape(de(p['bild']))}</p>
  <div class="frage">
    <p class="qt">{html.escape(de(p['frage']))}</p>
    <ol class="opts">{opts}</ol>
  </div>
</section>""")

    doc = f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sichtfreigabe, sechs offene Punkte</title>
<style>
 body {{ font: 17px/1.6 system-ui, sans-serif; max-width: 980px; margin: 0 auto; padding: 24px; color: #1a1a1a; background: #fff; }}
 h1 {{ font-size: 28px; margin-bottom: 8px; }}
 .lead {{ font-size: 18px; color: #333; }}
 section {{ border-top: 3px solid #1a1a1a; margin-top: 48px; padding-top: 20px; }}
 h2 {{ font-size: 23px; margin: 0 0 12px; }}
 h2 .nr {{ background: #1a1a1a; color: #fff; padding: 2px 10px; border-radius: 4px; margin-right: 8px; font-size: 20px; }}
 h3 {{ font-size: 15px; text-transform: uppercase; letter-spacing: .06em; color: #666; margin: 22px 0 4px; }}
 p {{ margin: 0 0 10px; }}
 .paar {{ display: flex; gap: 12px; flex-wrap: wrap; margin: 14px 0 6px; }}
 figure {{ margin: 0; flex: 1 1 300px; }}
 figure img {{ width: 100%; border: 1px solid #bbb; image-rendering: pixelated; }}
 figcaption {{ font-size: 14px; color: #555; margin-top: 4px; }}
 .hinweis {{ font-size: 15px; color: #444; }}
 .frage {{ background: #f2f4f7; border-left: 5px solid #1a1a1a; padding: 14px 18px; margin-top: 18px; }}
 .qt {{ font-weight: 600; font-size: 18px; }}
 .opts {{ margin: 8px 0 0; padding-left: 0; list-style: none; }}
 .opts li {{ margin: 8px 0; }}
 .k {{ font-weight: 700; margin-right: 6px; }}
 footer {{ margin-top: 60px; border-top: 1px solid #ccc; padding-top: 12px; font-size: 14px; color: #666; }}
</style></head><body>
<h1>Sichtfreigabe: sechs Punkte, eine Entscheidung pro Punkt</h1>
<p class="lead">Jeder Abschnitt beschreibt einen Fehler, was wir geändert haben und was gemessen wurde. Am Ende
steht eine Frage mit drei Antworten. Antworte einfach mit Nummer und Buchstabe, zum Beispiel "16 a, 20 c".</p>
<p class="lead">Die Bilder zeigen links den alten Stand ohne HD-Pack und rechts den neuen Stand. Beide zeigen
denselben Raum, aber nicht immer genau denselben Moment, weil die Kamera im Spiel weiterläuft.</p>
<p class="lead">Wichtig: bei den Punkten 4 und 35 wurde nichts am Code geändert. Dort steht nur, was gemessen
wurde. Wenn dir das als Beleg nicht reicht, sag es, dann messe ich weiter.</p>
{''.join(teile)}
<footer>Erzeugt von tools/sicht_uebersicht.py. Die Einzelseiten der alten Form liegen weiter unter
reports/sicht/&lt;nummer&gt;/index.html.</footer>
</body></html>
"""
    OUT.write_text(doc)
    print(f"geschrieben: {OUT} ({OUT.stat().st_size} Bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
