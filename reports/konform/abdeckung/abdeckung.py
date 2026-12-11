#!/usr/bin/env python3
"""Abdeckung der HD-Objekte je Raum: erwartete, vorhandene und fehlende HD-Dateien.

Reine Bestandsaufnahme am Paket, kein Engine-Lauf, keine Aenderung an hd/.

Zaehlebene A (woertliche Definition aus dem Auftrag, Vorgehen 2):
  erwartet_r = Vereinigung aller in config/object_map.json fuer Raum r in
  state_files genannten Dateinamen (Dubletten innerhalb eines Raums nur einmal),
  vorhanden_r = davon in hd/objects vorhanden, fehlend_r = erwartet_r - vorhanden_r.

Zaehlebene B (fuer den Objekt-Batch benoetigte Datei pro Objekt/Zustand):
  Fuer jeden in object_map gefuehrten (obj_nr, Raum, Zustand) aus "states",
  zu dem es im Raum keine state_file gibt, fehlt eine HD-Datei mit dem Namen
  {raum:04d}_{name}_{state:04d}.png (Muster aus scripts/build_object_map.py).
  fehlend_r(B) = Zahl distinkter solcher Dateinamen je Raum,
  erwartet_r(B) = vorhanden_r + fehlend_r(B).

Geprueft werden die Raume 1..93 (Nenner der zu pruefenden ZIEL-Behauptung).
Raum 0 der object_map (100 Eintraege mit leerem Namen) liegt ausserhalb und
wird nur vermerkt, nicht mitgezaehlt (keine Datei ableitbar).

Aufruf (aus dem Repo-Wurzelverzeichnis):
  python3 reports/konform/abdeckung/abdeckung.py
Schreibt abdeckung.csv und ABDECKUNG.md in dieses Verzeichnis.
"""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OBJECT_MAP = ROOT / "config" / "object_map.json"
HD_OBJECTS = ROOT / "hd" / "objects"
OLD_FILE = ROOT / "docs" / "fehlende-objekte.txt"
CSV_PATH = HERE / "abdeckung.csv"
MD_PATH = HERE / "ABDECKUNG.md"

ROOM_MIN = 1
ROOM_MAX = 93
OLD_ROOMS = [15, 33, 41, 44, 86]


def parse_old_file():
    """Alter Stand: MASKE-Zeilen und distinkte (Objekt, Zustand) je Raum."""
    header = {}
    mask_lines = defaultdict(int)
    distinct = defaultdict(set)
    room = None
    for line in OLD_FILE.read_text(encoding="utf-8").splitlines():
        m = re.match(r"### Raum (\d+): (\d+) Objekte ohne HD-Bild, (\d+) HD-Assets", line)
        if m:
            room = int(m.group(1))
            header[room] = (int(m.group(2)), int(m.group(3)))
            continue
        m = re.search(r"MASKE obj=(\d+).*?\bstate=(\d+)\b", line)
        if m and room is not None:
            mask_lines[room] += 1
            distinct[room].add((m.group(1), m.group(2)))
    return header, mask_lines, distinct


def main():
    objects = json.loads(OBJECT_MAP.read_text(encoding="utf-8"))
    present_files = {p.name for p in HD_OBJECTS.iterdir() if p.is_file()}

    # Zaehlebene A: erwartete Dateinamen aus state_files je Raum (Vereinigung).
    expected_a = defaultdict(set)
    # Zaehlebene B: pro Raum fehlende (Objekt, Zustand) -> konstruierter Dateiname.
    missing_b = defaultdict(set)
    eintrag = defaultdict(bool)
    objekte_im_raum = defaultdict(set)
    constructed_existing = set()  # konstruierte Namen, die trotz fehlendem Eintrag auf Platte liegen
    raum0_eintraege = 0
    raum0_leere_namen = 0

    for _obj_nr, info in objects.items():
        name = info.get("name") or ""
        for room_key, room_info in (info.get("rooms") or {}).items():
            room = int(room_key)
            if room == 0:
                raum0_eintraege += 1
                raum0_leere_namen += 1 if not name else 0
                continue
            if not (ROOM_MIN <= room <= ROOM_MAX):
                continue
            eintrag[room] = True
            objekte_im_raum[room].add(_obj_nr)
            state_files = room_info.get("state_files") or {}
            for _state, files in state_files.items():
                expected_a[room].update(files)
            for state in room_info.get("states") or []:
                if not state_files.get(str(state)):
                    filename = "%04d_%s_%04d.png" % (room, name, int(state))
                    if filename in present_files:
                        constructed_existing.add(filename)
                    else:
                        missing_b[room].add(filename)

    rows = []
    for room in range(ROOM_MIN, ROOM_MAX + 1):
        exp_a = expected_a.get(room, set())
        vorhanden = len(exp_a & present_files)
        fehlend_a = len(exp_a - present_files)
        assert vorhanden + fehlend_a == len(exp_a), room
        fehlend_b = len(missing_b.get(room, set()))
        rows.append({
            "raum": room,
            "eintrag": eintrag.get(room, False),
            "objekte": len(objekte_im_raum.get(room, set())),
            "erwartet_state_files": len(exp_a),
            "vorhanden": vorhanden,
            "fehlend_state_files": fehlend_a,
            "fehlend": fehlend_b,
            "erwartet": vorhanden + fehlend_b,
            "fehlende_dateinamen": ";".join(sorted(missing_b.get(room, set()))),
        })

    raeume_geprueft = len(rows)
    raeume_null = [r for r in rows if r["vorhanden"] == 0]
    raeume_luecke = [r for r in rows if r["fehlend"] > 0]
    fehlende_insgesamt = sum(r["fehlend"] for r in rows)
    fehlende_a_insgesamt = sum(r["fehlend_state_files"] for r in rows)
    ohne_eintrag = [r["raum"] for r in rows if not r["eintrag"]]
    mit_eintrag_ohne_datei = [r["raum"] for r in raeume_null if r["eintrag"]]
    top5 = sorted(raeume_luecke, key=lambda r: (-r["fehlend"], r["raum"]))[:5]

    alle_erwartet_a = set()
    for rs in expected_a.values():
        alle_erwartet_a.update(rs)

    # Kopfzahlen: genau diese vier Zahlen (Zaehlebene B, siehe Bericht).
    print("Raeume geprueft: %d" % raeume_geprueft)
    print("Raeume mit 0 HD-Datei: %d" % len(raeume_null))
    print("Raeume mit mindestens einer Luecke: %d" % len(raeume_luecke))
    print("Fehlende Dateien insgesamt: %d" % fehlende_insgesamt)
    print("--- Ergaenzung: woertliche state_files-Definition (Zaehlebene A) ---")
    print("Fehlende Dateien laut state_files-Definition insgesamt: %d" % fehlende_a_insgesamt)
    print("Raeume ohne Eintrag in object_map (1..93): %d: %s"
          % (len(ohne_eintrag), ", ".join(str(x) for x in ohne_eintrag)))
    print("Raeume mit Eintrag aber 0 HD-Datei: %d: %s"
          % (len(mit_eintrag_ohne_datei), ", ".join(str(x) for x in mit_eintrag_ohne_datei)))
    print("hd/objects Dateien: %d; erwartete eindeutige state_files-Dateinamen: %d; "
          "davon vorhanden: %d; Dateien in hd/objects ohne state_files-Nennung: %d"
          % (len(present_files), len(alle_erwartet_a),
             len(alle_erwartet_a & present_files), len(present_files - alle_erwartet_a)))
    print("Konstruierte Namen, die trotz fehlendem state_file auf Platte liegen: %d"
          % len(constructed_existing))
    for r in top5:
        print("Top: Raum %d fehlend: %d" % (r["raum"], r["fehlend"]))

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["raum", "eintrag_in_object_map", "objekte_im_raum",
                    "erwartet_state_files", "vorhanden", "fehlend_state_files",
                    "fehlend", "erwartet", "fehlende_dateinamen"])
        for r in rows:
            w.writerow([r["raum"], "ja" if r["eintrag"] else "nein", r["objekte"],
                        r["erwartet_state_files"], r["vorhanden"], r["fehlend_state_files"],
                        r["fehlend"], r["erwartet"], r["fehlende_dateinamen"]])

    header, mask_lines, distinct = parse_old_file()
    by_room = {r["raum"]: r for r in rows}

    def fmt_liste(zahlen):
        return ", ".join(str(x) for x in zahlen) if zahlen else "(keine)"

    gegenprobe = []
    for room in OLD_ROOMS:
        alt_objekte, alt_assets = header.get(room, (0, 0))
        gegenprobe.append(
            "| %d | %d | %d | %d | %d | %d |"
            % (room, alt_objekte, len(distinct.get(room, set())), alt_assets,
               by_room[room]["fehlend_state_files"], by_room[room]["fehlend"]))

    tabelle = "\n".join(
        "| %d | %d | %d | %d |" % (r["raum"], r["erwartet"], r["vorhanden"], r["fehlend"])
        for r in rows)
    top5_zeilen = "\n".join(
        "- Raum %d: %d fehlende Dateien" % (r["raum"], r["fehlend"]) for r in top5)

    md = f"""# Abdeckung: HD-Objekte je Raum (erwartet, vorhanden, fehlend)

Reine Bestandsaufnahme am Paket (`config/object_map.json` gegen `hd/objects`),
kein Engine-Lauf, keine Aenderung an `hd/`. Basis: Branch
`fix/lane-b-abdeckung` von `origin/main` (`cba775b0`). Nur dieses Verzeichnis
(`abdeckung.py`, `abdeckung.csv`, `ABDECKUNG.md`) gehoert zum Ergebnis.

## Reproduzierbarer Befehl

```
python3 reports/konform/abdeckung/abdeckung.py
```

Ausgabe (Kopfzahlen, Zaehlebene B unten):

```
Raeume geprueft: {raeume_geprueft}
Raeume mit 0 HD-Datei: {len(raeume_null)}
Raeume mit mindestens einer Luecke: {len(raeume_luecke)}
Fehlende Dateien insgesamt: {fehlende_insgesamt}
```

Dieselben vier Zahlen ergeben sich aus `abdeckung.csv` (eine Zeile je Raum):
93 Zeilen (Raeume 1..93), {len(raeume_null)} Zeilen mit `vorhanden=0`,
{len(raeume_luecke)} Zeilen mit `fehlend>0`, Summe der Spalte `fehlend` ist
{fehlende_insgesamt}. Je Zeile gilt `vorhanden + fehlend = erwartet`.

## Definitionen

Gepruefte Raeume sind die Raeume 1..93. Das ist der Nenner der zu pruefenden
ZIEL-Behauptung (29 von 93 Raeumen, rund 400 fehlende Dateien); eine Datei
`ZIEL.md` liegt in diesem Checkout (`cba775b0`) nicht vor, die Zahlen sind
daher als Vorgabe aus dem Auftrag uebernommen und werden unten gegen die
Messung geprueft.

Zaehlebene A (woertliche Definition: Erwartet = Vereinigung der in
`state_files` genannten Dateinamen je Raum, Dubletten innerhalb eines Raums
nur einmal gezaehlt, dann Existenz gegen `hd/objects`): erwartete eindeutige
Dateinamen {len(alle_erwartet_a)}, vorhanden {len(alle_erwartet_a & present_files)},
fehlend {fehlende_a_insgesamt} in jedem Raum. Diese Null ist kein Messfehler,
sondern Konstruktion: `scripts/build_object_map.py` baut `state_files` aus
dem vorhandenen PNG-Verzeichnis (Dateiliste bei Zeile 97, Zuordnung Zeilen
131-133); DOBJ-Objekte ohne Bilddatei bekommen einen Raum-/Zustandseintrag
mit leerer `state_files`-Liste (Zeilen 160-181). Die 982 Dateien in
`hd/objects` sind exakt die 982 erwarteten Namen, ohne Waisen in beiden
Richtungen. Unter dieser Definition gibt es nichts fuer einen Objekt-Batch
zu schneiden.

Zaehlebene B (Haupttabelle unten; die fuer den Batch benoetigte fehlende
Datei je Objekt und Zustand): Fuer jeden in `object_map.json` gefuehrten
(`obj_nr`, Raum, Zustand) aus `states`, zu dem es im Raum kein `state_file`
gibt, fehlt eine HD-Datei. Ihr Name folgt dem im Repo verwendeten Muster
`{{raum4}}_{{name}}_{{state4}}.png` (`scripts/build_object_map.py` Zeile 5,
Beispiele in `state_files`). `fehlend` je Raum ist die Zahl distinkter
solcher Dateinamen (Duplikat innerhalb eines Raums nur einmal; im Bestand
betrifft das nur Raum 3, wo `0003_tofu-mask-icon_0000/0001.png` von zwei
Objekten geteilt wird: 984 Verweise, 982 eindeutige Namen).
`erwartet = vorhanden + fehlend` mit `vorhanden` wie in Zaehlebene A.
Keiner der konstruierten Namen liegt trotz fehlendem `state_file` auf
Platte ({len(constructed_existing)} Faelle). Die fehlenden Dateinamen je
Raum stehen in `abdeckung.csv`, Spalte `fehlende_dateinamen`.

Vorhandene Werkzeuge wurden geprueft und liefern diese Zahl nicht:
`scripts/asset_manifest.py` (Zeile 16) vergleicht `release/linux/hd` mit
`docs/asset-manifest.txt` per SHA-256, ohne Raeume oder Objekte;
`scripts/check_texture_packs.py` (Zeile 12) vergleicht `release/linux/hd`
mit den Zip-Packs, ebenfalls ohne Raeume; `scripts/build_object_map.py`
erzeugt `object_map.json` selbst (aus `COMI.LA0` und Extraktion), zaehlt
aber keine Abdeckung. Darum das eine neue Skript `abdeckung.py` in diesem
Verzeichnis.

Ausserhalb der geprueften Menge: Raum 0 mit {raum0_eintraege} DOBJ-Eintragen,
alle mit leerem Namen ({raum0_leere_namen} Faelle). Fuer
Raum 0 ist kein Dateiname konstruierbar; er ist in keiner der vier Zahlen
enthalten.

## Tabelle je Raum (Zaehlebene B)

| Raum | erwartet | vorhanden | fehlend |
|---|---|---|---|
{tabelle}

## Raeume mit 0 HD-Datei und groesste Luecken

Raeume mit 0 HD-Datei ({len(raeume_null)}): {fmt_liste([r['raum'] for r in raeume_null])}.
Davon getrennt (offene Frage unten): {len(ohne_eintrag)} Raeume ganz ohne
Eintrag in `object_map.json` ({fmt_liste(ohne_eintrag)}) und
{len(mit_eintrag_ohne_datei)} Raeume mit Eintrag, aber ohne jede Datei
({fmt_liste(mit_eintrag_ohne_datei)}).

Die fuenf Raeume mit den meisten fehlenden Dateien (Zaehlebene B):
{top5_zeilen}

## Gegenprobe gegen den alten Stand

`docs/fehlende-objekte.txt`, Stand 2026-10-24 (`4cc19588`, nur zitiert,
nicht geaendert), zaehlt MASKE-Zeilen eines Engine-Laufs, nicht Dateien.
Gegenprobe (Alt: MASKE-Zeilen, distinkte `(objekt, zustand)` daraus,
HD-Assets laut Altstand):

| Raum | alt MASKE-Zeilen | alt distinkt (Objekt, Zustand) | alt HD-Assets | Zaehlebene A fehlend | Zaehlebene B fehlend |
|---|---|---|---|---|---|
{chr(10).join(gegenprobe)}

- Raum 15: alt 25 MASKE-Zeilen = 25 distinkte (Objekt, Zustand), 21 HD-Assets.
  Zaehlebene A findet dieselben 21 vorhandenen Dateien und 0 fehlende;
  Zaehlebene B meldet {by_room[15]['fehlend']} fehlende Dateien und damit
  mindestens die geforderten 25: 24 der 25 distinkten Alt-Faelle sind auch
  in B enthalten, dazu kommen 5 Objekte, die der alte Lauf im Schnappschuss
  nicht gezeichnet hat; ein Alt-Fall (Objekt 438, Zustand 1) ist in `states`
  gar nicht gefuehrt und fehlt in B.
- Raum 33: alt 3 distinkte, 4 HD-Assets; B meldet
  {by_room[33]['fehlend']}, A wie ueberall 0.
- Raum 41: alt 393 MASKE-Zeilen, aber nur 9 distinkte (Objekt, Zustand):
  105, 115, 116, 188, 189 (Heimatraum 3) und 828, 829, 839, 842
  (Heimatraum 39), alle Zustand 0, mit vorhandenen HD-Dateien unter ihrem
  Heimatraum. Raum 41 hat gar keinen Eintrag in `object_map.json`;
  A und B melden 0. Die geforderte Zahl 393 ist als Dateizahl nicht
  erreichbar: 393 zaehlt Zeichenvorgaenge ueber Frames/Scrollpositionen
  (im Altstand u. a. negative Koordinaten), nicht 393 Dateien oder
  393 Objekte. Abweichung = anderer Zaehlbegriff (Masken vs. Dateien);
  die 9 Objekte selbst sind keine fehlenden Raum-41-Dateien, sondern
  raumuebergreifend gezeichnete Objekte, deren Engine-Suche im Raum 41
  scheitert.
- Raum 44: alt 3 distinkte (188 und 189 aus Raum 3, 849 aus Raum 44);
  B meldet {by_room[44]['fehlend']} heimische Raum-44-Dateien
  (`0044_armsdlr-kenny_0000.png`, `0044_armsdlr-cannon-pile_0000.png`,
  `0044_armsdlr-your-ship-object_0000.png`).
- Raum 86: alt 21 distinkte, 6 HD-Assets; B meldet
  {by_room[86]['fehlend']}, A findet die 6 vorhandenen Dateien.

## Urteil zur ZIEL-Zahl

Die ZIEL-Zahl (29 Raeume / rund 400 Dateien) liegt mit 29 knapp ueber den
gemessenen {len(raeume_null)} Raeumen mit 0 HD-Datei, mit rund 400 deutlich
unter den gemessenen {fehlende_insgesamt} fehlenden Dateien
(Zaehlebene B in {len(raeume_luecke)} Raeumen) und ueber den
{fehlende_a_insgesamt} fehlenden Dateien der woertlichen
`state_files`-Definition.

## Offene Frage (nicht geraten)

Ob Raeume ohne jeden Eintrag in `object_map.json` als "ohne HD-Objekt"
zaehlen oder ausgenommen werden, ist eine Definitionsfrage und oben
getrennt ausgewiesen: {len(ohne_eintrag)} Raeume ohne Eintrag
({fmt_liste(ohne_eintrag)}) gegen {len(mit_eintrag_ohne_datei)} Raeume mit
Eintrag aber ohne Datei ({fmt_liste(mit_eintrag_ohne_datei)}). Erst die
Entscheidung, ob die erste Gruppe mitzaehlt, macht aus den
{len(raeume_null)} Raeumen mit 0 HD-Datei eine einzige Zahl. Zusaetzlich
bleibt offen, wie raumuebergreifend gezeichnete Objekte (Beispiel Raum 41:
Objekte mit Heimatraum 3/39) gezaehlt werden sollen; `object_map.json`
allein kann daraus keine Raum-41-Datei ableiten.

## Ausgaben

- `abdeckung.py` (dieses Verzeichnis): ein Befehl, keine Parameter noetig.
- `abdeckung.csv`: eine Zeile je Raum 1..93 mit `erwartet`, `vorhanden`,
  `fehlend` (Zaehlebene B), zusaetzlich `erwartet_state_files` und
  `fehlend_state_files` (Zaehlebene A) sowie `fehlende_dateinamen`.
- `ABDECKUNG.md`: dieser Bericht.
"""
    MD_PATH.write_text(md, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
