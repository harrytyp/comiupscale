# Befund Wasser28: #28 Wasserflackern Raum 40/41 — Gegenprobe Bit20 + Schluss

Frage: Bedeutet die 0-px-Nachmessung von 03:05Z (heute, Fix aktiv)
etwas, wenn die alte Reihe 1 941 854 px (Raum 40) / 3 499 197 px
(Raum 41) hatte? Antwort mit Zahlen: **ja, Messung empfindlich und
heute 0 px** — Gegenprobe Raum 40 mit Bit20 (altes Verhalten)
liefert auf demselben Binary 6 608 242 px
`changed_ohne_strip_summe` (> 200 px Schwelle vorher), heute
Raum 40/41 je 0 px. #28 wird geschlossen (Issues 23 -> 22).

Lane `comi-b`, HEAD `c5f38a87`, Binary
`scummvm/fork/build-x11/scummvm`. Kein Code angefasst, kein neuer
Schalter, kein Merge/Push. `gfx.cpp` `getenv(`-Zahl unveraendert
17 (`grep -c 'getenv(' gfx.cpp` = 17, vor und nach dem Lauf).

## Fix (steht im Code, hier nicht geaendert)

`scummvm/fork/engines/scumm/gfx.cpp:1562-1566`:
`refreshAlways = hdDbg(kHdDbgRefreshAlways)` (Bit 20,
`kHdDbgRefreshAlways = 1u << 20`, `gfx.cpp:131`, Name
`HD_REFRESH_ALWAYS` in der Schalterliste `gfx.cpp:192`);
`if (bgRedrawn || refreshAlways) hdRefreshCleanBackground();`
Ohne Streifenzeichnung bleibt die Vorlage unveraendert und wird
nur per `hdShiftCleanBackground` mitgefuehrt (Begruendung im
Kommentar `gfx.cpp:1550-1562`).

## Schwelle vorher (Briefing, vor der Gegenprobe festgelegt)

Gegenprobe Raum 40 mit Bit20: Erwartung **> 200 px**
`changed_ohne_strip_summe` = Messung empfindlich. Faellt sie auf
**<= 20 px**, ist der Messweg untauglich: nicht schliessen,
Issues bleibt 23.

## Zahlen

| Lauf | Bit20 | `measure_refresh.py` Ergebnis |
|---|---|---|
| heute40 (03:05Z) | aus | `bgareas=63 strip=3 refresh=3`, `refresh_bg_ohne_strip=0`, `changed_ohne_strip_summe=0`, `changed_ohne_strip_max=0`; `h_dumps=103 r_dumps=103` |
| heute41 (03:05Z) | aus | `bgareas=284 strip=17 refresh=17`, `refresh_bg_ohne_strip=0`, `changed_ohne_strip_summe=0`; `h_dumps=108 r_dumps=108` |
| **gegenprobe40 (dieser Lauf)** | **an, `HD_DEBUG=1048576`** | **`bgareas=458 strip=60 refresh=458`, `refresh_bg_ohne_strip=398`, `changed_ohne_strip_summe=6608242`, `changed_ohne_strip_max=81175`**; `h_dumps=101 r_dumps=101`, `anim_lines=976` |

Alte Reihe zum Vergleich: Raum 40 vorher
`changed_ohne_strip_summe=1941854` -> nachher 0; Raum 41
vorher 3499197 -> 0 (`reports/konform/issue28/refresh_room4*_*.txt`).

Aufruf Gegenprobe (neu gelaufen, Script unveraendert):
`bash reports/konform/issue28/heute/run_heute.sh 40 gegenprobe40 1048576`,
danach `python3 reports/konform/issue28/measure_refresh.py
reports/konform/issue28/heute/gegenprobe40/anim.log`.
Ergebnis: **6 608 242 px > 200 px** — die Messung sieht den alten
Fehler auf dem heutigen Binary noch, sobald Bit20 das alte
Verhalten wiederherstellt. Damit ist die 0-px-Messung heute
aussagekraeftig (kein neuer Schalter noetig; Bit20 existierte).

## Sichtpaar

`reports/sicht/wasser28/index.html` (Weg wie `a35-bit52/`:
`meta.json` + `sicht_html.py`, Builder
`reports/sicht/wasser28/build_sicht28.py`, Zahlen in
`messung_wasser28.txt`), Anzeige auf 1280 px skaliert, Messzahlen
auf voller 2560er-Aufloesung:

- Hauptpaar Raum 40 heute, Fix aktiv: `h00070/r00070`,
  Korrelation 0.975, `abweichung>25=23428`, `diff_share=0.004766`.
- Raum 41 heute, Fix aktiv: `h00070/r00070`, Korrelation 0.977,
  `abweichung>25=42485`, `diff_share=0.008644`.
- Gegenprobe Raum 40 Bit20 (Kontrast): `h00070/r00070`
  HD-Ausschnitt (r 296 px, Versatz 0 = beste Korrelation),
  Korrelation 0.818, `abweichung>25=13366` auf dem Ausschnitt.
- Je Raum zwei native r-Frames im selben Stand (`r00070`,
  `r00071`) in der HTML; Folgeframe `h00071` je Raum 40 heute
  und Gegenprobe. Folgeframe-Differenz `>75`: heute40 6682 px,
  heute41 4555 px, gegenprobe40 106067 px (volle HD-Frames;
  die Einzelbilder selbst sind ruhiges Wasser — das Flackern
  ist zeitlich, die Zahl oben ueber `refresh_bg_ohne_strip`
  ist der primaere Beleg).

Sichtpruefung durch den Agenten an `hd.png`/`raum41_hd.png`/
`gegenprobe40_hd.png` und den Folgeframes: ruhiges
Wasserbild ohne 8-Bit-Flecken im Einzelbild.

## Schluss und Regression

- #28: ein englischer Kommentar (3 Saetze, Zahlen 0 px heute
  Raum 40/41 und 6 608 242 px Gegenprobe > 200, Fix-Ort
  `gfx.cpp:1562-1566`), Issue geschlossen.
- `autopilot/done.json` (kanonisch
  `/opt/data/projects/comi-hd/autopilot/done.json`, von
  `scripts/issue_autopilot.py` gelesen) um Eintrag `28`
  ergaenziert; `state.json` nicht geschrieben.
- `harness/regress.py`: das Skript liegt im Haupt-Repo
  (`/opt/data/projects/comi-hd/harness/regress.py`, Aufruf mit
  Baseline-Arg). Ergebnis vor und nach dem Sichtpaar: Exit 0,
  „33 Baseline, 38 jetzt, 5 neu (19, 30, 65, 66, 67), keine
  Regression“ — `wasser28` ist kein numerischer Fall und
  aendert die Zaehlung nicht (wie `a35-bit52`).
- Unveraendert: `hd/`, `config/object_map.json`, Assets,
  `release/`; Dumps und alte Berichte liegen geblieben.
  Erwartete Score-Bewegung: COMI-Issues 23 -> 22,
  `hd_objekte` 982, `luecken` 790 und `getenv(` 17 unveraendert.
