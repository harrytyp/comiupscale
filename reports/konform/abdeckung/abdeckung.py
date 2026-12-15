#!/usr/bin/env python3
"""Abdeckung der HD-Objekte je Raum: erwartete, vorhandene und fehlende HD-Dateien.

Bestandsaufnahme am Paket plus frischer 1x-Bildquellen-Decode aus den Spieldaten,
kein Engine-Lauf, keine Aenderung an hd/.

Zaehlebene A (woertliche Definition aus dem Auftrag, Vorgehen 2):
  erwartet_r = Vereinigung aller in config/object_map.json fuer Raum r in
  state_files genannten Dateinamen (Dubletten innerhalb eines Raums nur einmal),
  vorhanden_r = davon in hd/objects vorhanden, fehlend_r = erwartet_r - vorhanden_r.

Zaehlebene B (Objekt/Zustand mit 1x-Bildquelle in den Spieldaten):
  Fuer jeden in object_map gefuehrten (obj_nr, Raum, Zustand) aus "states",
  zu dem es im Raum keine state_file gibt, wird der Dateiname
  {raum:04d}_{name}_{state:04d}.png (Muster aus scripts/build_object_map.py)
  konstruiert und gegen einen frischen Decode der Spieldaten geprueft (gleicher
  Pfad wie scripts/extract_all_raw.py/raum69: tools/nutcracker read_objects).
  Nur Namen MIT 1x-Bildquelle zaehlen als fehlend_r(B) = erwartet - vorhanden.
  Namen OHNE Bildquelle werden getrennt als ohne_bildquelle_r gefuehrt und
  nicht als fehlend gezaehlt (Entscheidung raum69-objekte.md:8, "bereinigen").
  erwartet_r(B) = vorhanden_r + fehlend_r(B).

Geprueft werden die Raume 1..93. Raum 0 der object_map (100 Eintraege mit
leerem Namen) liegt ausserhalb und wird nur vermerkt, nicht mitgezaehlt.

Aufruf (aus dem Repo-Wurzelverzeichnis):
  python3 reports/konform/abdeckung/abdeckung.py
Schreibt abdeckung.csv und ABDECKUNG.md in dieses Verzeichnis.
"""
import contextlib
import csv
import io
import json
import logging
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OBJECT_MAP = ROOT / "config" / "object_map.json"
HD_OBJECTS = ROOT / "hd" / "objects"
GAME_FILE = ROOT / "game" / "COMI.LA0"
TOOLS_DIR = ROOT / "tools"
CSV_PATH = HERE / "abdeckung.csv"
MD_PATH = HERE / "ABDECKUNG.md"

ROOM_MIN = 1
ROOM_MAX = 93


def bildquelle_stems():
    """Frische 1x-Bildquellen aus den Spieldaten als Dateinamens-Stems.

    Gleicher Decode-Pfad wie scripts/extract_all_raw.py und die raum69-
    Untersuchung: tools/nutcracker, read_room_settings/read_objects(version 8),
    room_id aus dem LFLF-Eintrag, Name {room:04d}_{obj_name}_{frame:04d}.png.
    Es wird nichts geschrieben. Rueckgabe: (eindeutige Stems, Frame-Anzahl).
    """
    if str(TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(TOOLS_DIR))
    logging.disable(logging.CRITICAL)

    if not GAME_FILE.exists():
        raise FileNotFoundError("Spieldatei fehlt: %s" % GAME_FILE)

    stems = set()
    frames = 0
    with contextlib.redirect_stdout(io.StringIO()):
        from nutcracker.sputm.tree import open_game_resource
        from nutcracker.sputm.room.pproom import get_rooms, read_room_settings, read_objects

        game = open_game_resource(str(GAME_FILE))
        for t in game.read_resources():
            for lflf in get_rooms(t.children()):
                room_id = lflf.attribs.get("gid", 0) or 0
                header, _palette, room, _rmim = read_room_settings(lflf)
                for _path, name, _im, _x, _y in read_objects(header, room, 8):
                    stems.add("%04d_%s.png" % (room_id, name))
                    frames += 1
    return stems, frames


def main():
    objects = json.loads(OBJECT_MAP.read_text(encoding="utf-8"))
    present_files = {p.name for p in HD_OBJECTS.iterdir() if p.is_file()}
    source_stems, source_frames = bildquelle_stems()
    stems_nur_spiel = source_stems - present_files
    stems_nur_hd = present_files - source_stems

    # Zaehlebene A: erwartete Dateinamen aus state_files je Raum (Vereinigung).
    expected_a = defaultdict(set)
    # Zaehlebene B: konstruierte Namen MIT 1x-Bildquelle, die in hd/objects fehlen.
    missing_b = defaultdict(set)
    # Konstruierte Namen OHNE 1x-Bildquelle (getrennt, nicht als fehlend gezaehlt).
    ohne_bildquelle = defaultdict(set)
    eintrag = defaultdict(bool)
    objekte_im_raum = defaultdict(set)
    constructed_existing = set()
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
                    elif filename in source_stems:
                        missing_b[room].add(filename)
                    else:
                        ohne_bildquelle[room].add(filename)

    rows = []
    for room in range(ROOM_MIN, ROOM_MAX + 1):
        exp_a = expected_a.get(room, set())
        vorhanden = len(exp_a & present_files)
        fehlend_a = len(exp_a - present_files)
        assert vorhanden + fehlend_a == len(exp_a), room
        fehlend_b = len(missing_b.get(room, set()))
        ohne_quelle = len(ohne_bildquelle.get(room, set()))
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
            "ohne_bildquelle": ohne_quelle,
            "namen_ohne_bildquelle": ";".join(sorted(ohne_bildquelle.get(room, set()))),
        })

    raeume_geprueft = len(rows)
    raeume_null = [r for r in rows if r["vorhanden"] == 0]
    raeume_luecke = [r for r in rows if r["fehlend"] > 0]
    raeume_ohne_quelle = [r for r in rows if r["ohne_bildquelle"] > 0]
    fehlende_insgesamt = sum(r["fehlend"] for r in rows)
    ohne_quelle_insgesamt = sum(r["ohne_bildquelle"] for r in rows)
    fehlende_a_insgesamt = sum(r["fehlend_state_files"] for r in rows)
    ohne_eintrag = [r["raum"] for r in rows if not r["eintrag"]]
    mit_eintrag_ohne_datei = [r["raum"] for r in raeume_null if r["eintrag"]]
    top5 = sorted(raeume_ohne_quelle,
                  key=lambda r: (-r["ohne_bildquelle"], r["raum"]))[:5]

    alle_erwartet_a = set()
    for rs in expected_a.values():
        alle_erwartet_a.update(rs)

    print("Raeume geprueft: %d" % raeume_geprueft)
    print("Raeume mit 0 HD-Datei: %d" % len(raeume_null))
    print("Raeume mit mindestens einer Luecke: %d" % len(raeume_luecke))
    print("Fehlende Dateien insgesamt: %d" % fehlende_insgesamt)
    print("Namen ohne Bildquelle: %d" % ohne_quelle_insgesamt)
    print("Raeume mit Namen ohne Bildquelle: %d" % len(raeume_ohne_quelle))
    print("Bildquellen-Decode: %d Frames, %d eindeutige Stems; "
          "nur Spieldaten: %d; nur hd/objects: %d"
          % (source_frames, len(source_stems), len(stems_nur_spiel), len(stems_nur_hd)))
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
        print("Top ohne Bildquelle: Raum %d: %d" % (r["raum"], r["ohne_bildquelle"]))

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["raum", "eintrag_in_object_map", "objekte_im_raum",
                    "erwartet_state_files", "vorhanden", "fehlend_state_files",
                    "fehlend", "erwartet", "fehlende_dateinamen",
                    "ohne_bildquelle", "namen_ohne_bildquelle"])
        for r in rows:
            w.writerow([r["raum"], "ja" if r["eintrag"] else "nein", r["objekte"],
                        r["erwartet_state_files"], r["vorhanden"], r["fehlend_state_files"],
                        r["fehlend"], r["erwartet"], r["fehlende_dateinamen"],
                        r["ohne_bildquelle"], r["namen_ohne_bildquelle"]])

    by_room = {r["raum"]: r for r in rows}

    def fmt_liste(zahlen):
        return ", ".join(str(x) for x in zahlen) if zahlen else "(keine)"

    tabelle = "\n".join(
        "| %d | %d | %d | %d | %d |"
        % (r["raum"], r["erwartet"], r["vorhanden"], r["fehlend"], r["ohne_bildquelle"])
        for r in rows)
    top5_zeilen = "\n".join(
        "- Raum %d: %d Namen ohne Bildquelle" % (r["raum"], r["ohne_bildquelle"])
        for r in top5)

    md = f"""# Abdeckung: HD-Objekte je Raum (erwartet, vorhanden, fehlend, ohne Bildquelle)

Bestandsaufnahme am Paket (`config/object_map.json` gegen `hd/objects`) plus
frischer 1x-Bildquellen-Decode aus den Spieldaten, kein Engine-Lauf, keine
Aenderung an `hd/`. Basis: Branch `abdeckung-b` von `origin/main` (`54ee387c`).
Nur dieses Verzeichnis (`abdeckung.py`, `abdeckung.csv`, `ABDECKUNG.md`) und
der Befund `reports/konform/BEFUND_ABDECKUNG.md` gehoeren zum Ergebnis.

## Reproduzierbarer Befehl

```
python3 reports/konform/abdeckung/abdeckung.py
```

Ausgabe (Kopfzahlen, Zaehlebene B mit Quellpruefung):

```
Raeume geprueft: {raeume_geprueft}
Raeume mit 0 HD-Datei: {len(raeume_null)}
Raeume mit mindestens einer Luecke: {len(raeume_luecke)}
Fehlende Dateien insgesamt: {fehlende_insgesamt}
Namen ohne Bildquelle: {ohne_quelle_insgesamt}
Raeume mit Namen ohne Bildquelle: {len(raeume_ohne_quelle)}
Bildquellen-Decode: {source_frames} Frames, {len(source_stems)} eindeutige Stems; nur Spieldaten: {len(stems_nur_spiel)}; nur hd/objects: {len(stems_nur_hd)}
```

Dieselben Zahlen ergeben sich aus `abdeckung.csv` (eine Zeile je Raum 1..93):
Summe der Spalte `fehlend` (Index 6) ist {fehlende_insgesamt}, Summe der
Spalte `ohne_bildquelle` ist {ohne_quelle_insgesamt}; Raum 69 hat
{by_room[69]['ohne_bildquelle']} Namen ohne Bildquelle. Je Zeile gilt
`vorhanden + fehlend = erwartet`.

## Definitionen

Gepruefte Raeume sind 1..93. Raum 0 der `object_map` mit {raum0_eintraege}
DOBJ-Eintraegen (davon {raum0_leere_namen} mit leerem Namen) liegt ausserhalb
und ist in keiner Zahl enthalten.

Zaehlebene A (woertliche `state_files`-Definition): erwartete eindeutige
Dateinamen {len(alle_erwartet_a)}, vorhanden {len(alle_erwartet_a & present_files)},
fehlend {fehlende_a_insgesamt}. `scripts/build_object_map.py` baut `state_files`
aus dem vorhandenen PNG-Verzeichnis; die {len(present_files)} Dateien in
`hd/objects` sind genau diese Namen, ohne Waisen in beiden Richtungen.

Zaehlebene B: Fuer jeden in `object_map.json` gefuehrten (`obj_nr`, Raum,
Zustand) aus `states`, zu dem es im Raum kein `state_file` gibt, wird der
Dateiname `{{raum4}}_{{name}}_{{state4}}.png` konstruiert. `abdeckung.py`
prueft jeden solchen Namen gegen einen frischen Decode der Spieldaten
(`bildquelle_stems()`, gleicher Pfad wie `scripts/extract_all_raw.py:87` und
die raum69-Untersuchung: `tools/nutcracker` `read_room_settings` +
`read_objects(version 8)`, `room_id` aus dem LFLF-Eintrag). Nur Namen MIT
1x-Bildquelle zaehlen als `fehlend`; Namen OHNE Bildquelle stehen getrennt in
`ohne_bildquelle` / `namen_ohne_bildquelle` und werden nicht als fehlend
gezaehlt. Entscheidung: `autopilot/decisions/pending/raum69-objekte.md:8`
("Ja/Nein: bereinigen"). Es wird keine Datei erfunden.

Der Decode liefert {source_frames} Frames und {len(source_stems)} eindeutige
Stems; Vergleich mit `hd/objects`: {len(source_stems & present_files)} gemeinsam,
{len(stems_nur_spiel)} nur Spieldaten, {len(stems_nur_hd)} nur `hd/objects`
(0 Abweichungen in beide Richtungen). Keiner der konstruierten Namen liegt
trotz fehlendem `state_file` auf Platte ({len(constructed_existing)} Faelle).

## Tabelle je Raum (Zaehlebene B mit Quellpruefung)

| Raum | erwartet | vorhanden | fehlend | ohne Bildquelle |
|---|---|---|---|---|
{tabelle}

## Raeume mit 0 HD-Datei und groesste Gruppen ohne Bildquelle

Raeume mit 0 HD-Datei ({len(raeume_null)}): {fmt_liste([r['raum'] for r in raeume_null])}.
Davon getrennt: {len(ohne_eintrag)} Raeume ganz ohne Eintrag in
`object_map.json` ({fmt_liste(ohne_eintrag)}) und {len(mit_eintrag_ohne_datei)}
Raeume mit Eintrag, aber ohne jede Datei ({fmt_liste(mit_eintrag_ohne_datei)}).

Die fuenf Raeume mit den meisten Namen ohne Bildquelle:
{top5_zeilen}

## Ausgaben

- `abdeckung.py` (dieses Verzeichnis): ein Befehl, keine Parameter noetig.
- `abdeckung.csv`: eine Zeile je Raum 1..93 mit `erwartet`, `vorhanden`,
  `fehlend` (nur Namen mit 1x-Quelle), zusaetzlich `erwartet_state_files` und
  `fehlend_state_files` (Zaehlebene A), `fehlende_dateinamen`,
  `ohne_bildquelle` (Anzahl) und `namen_ohne_bildquelle` (Namen).
- `ABDECKUNG.md`: dieser Bericht.
- `reports/konform/BEFUND_ABDECKUNG.md`: Umsetzungsbericht mit Vorher/Nachher.
"""
    MD_PATH.write_text(md, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
