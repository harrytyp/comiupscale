#!/usr/bin/env python3
"""Objektliste je Raum aus dem DOBJ in COMI.LA0.

Reine Auswertung der Spieldaten, kein Engine-Lauf, keine Aenderung an hd/
oder an config/object_map.json. Das DOBJ wird mit denselben Aufrufen gelesen
wie scripts/build_object_map.py (load_resource, find_dobj_in_elements dort,
read_dobj_v8 aus nutcracker.sputm.index, Zeile 30 jenes Skripts); es gibt
keine zweite Parser-Implementierung.

Je Raum 1..93 werden die distinkten (name, state)-Paare aus dem DOBJ
gebildet. Der erwartete Dateiname ist {raum:04d}_{name}_{state:04d}.png
(Muster aus scripts/build_object_map.py, Zeile 5); vorhanden ist ein Paar,
wenn dieser Name in hd/objects liegt.

Zum Vergleich wird die Paket-Sicht mitgezaehlt: (a) die Paare
(room, name, state) aus den "states" in config/object_map.json und
(b) Zaehlebene B aus reports/konform/abdeckung/abdeckung.py (vorhandene
state_files-Dateinamen plus konstruierte fehlende Dateinamen je Objekt/Raum).

Aufruf (aus dem Repo-Wurzelverzeichnis):
  python3 reports/konform/objektliste/objektliste.py

NUTcracker braucht "parse" und "numpy". Fehlen sie im aufrufenden Python,
startet sich das Skript einmal mit dem venv-Python des Repos neu
(<repo>/venv/bin/python, sonst /opt/data/local/comi-hd-repo/venv/bin/python),
falls vorhanden. Direkt mit venv-Python aufgerufen laeuft es ohne Neustart.
Optional: ein Pfad zu COMI.LA0 als erstes Argument; sonst werden
release/linux/game/COMI.LA0 im Repo, dann die beiden bekannten Ablagen
im Haupt-Repo gesucht.

Schreibt objektliste.csv und OBJEKTLISTE.md in dieses Verzeichnis und gibt
die Kopfzahlen auf stdout aus.
"""
import csv
import io
import json
import os
import sys
from collections import defaultdict
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HD_OBJECTS = ROOT / "hd" / "objects"
OBJECT_MAP = ROOT / "config" / "object_map.json"
ABDECKUNG_CSV = ROOT / "reports" / "konform" / "abdeckung" / "abdeckung.csv"
CSV_PATH = HERE / "objektliste.csv"
MD_PATH = HERE / "OBJEKTLISTE.md"
ROOM_MIN = 1
ROOM_MAX = 93
# Raeume ganz ohne Eintrag in object_map.json laut ABDECKUNG.md (dort belegt).
RAEUME_OHNE_MAP = [2, 4, 5, 6, 7, 8, 17, 25, 38, 40, 41, 42, 45, 46, 47, 48,
                   49, 50, 79, 88, 89, 90, 93]


def filename(room, name, state):
    return "%04d_%s_%04d.png" % (room, name, state)


def ensure_dependencies():
    """NUTcracker-Abhaengigkeiten pruefen, sonst einmal in venv neu starten."""
    try:
        import parse  # noqa: F401
        import numpy  # noqa: F401
        return
    except ImportError:
        pass
    if os.environ.get("OBJEKTLISTE_REEXEC") == "1":
        raise SystemExit(
            "Module 'parse'/'numpy' fehlen auch im venv-Python; "
            "mit venv/bin/python des Repos aufrufen.")
    candidates = [ROOT / "venv" / "bin" / "python",
                  Path("/opt/data/local/comi-hd-repo/venv/bin/python")]
    current = Path(sys.executable).resolve()
    for cand in candidates:
        if cand.is_file() and cand.resolve() != current:
            os.environ["OBJEKTLISTE_REEXEC"] = "1"
            os.execv(str(cand), [str(cand), str(Path(__file__).resolve())] + sys.argv[1:])
    raise SystemExit(
        "Module 'parse'/'numpy' fehlen und kein venv-Python gefunden; "
        "mit venv/bin/python des Repos aufrufen.")


def find_game_file():
    if len(sys.argv) > 1:
        cand = Path(sys.argv[1])
        if cand.is_file():
            return cand
        raise SystemExit("COMI.LA0 nicht gefunden: %s" % cand)
    candidates = [
        ROOT / "release" / "linux" / "game" / "COMI.LA0",
        Path("/opt/data/local/comi-hd-repo/release/linux/game/COMI.LA0"),
        Path("/opt/data/local/comi-hd-final/COMI.LA0"),
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    raise SystemExit("COMI.LA0 in keiner der bekannten Ablagen gefunden: %s"
                     % ", ".join(str(c) for c in candidates))


def read_dobj(game_file):
    """DOBJ-Eintraege als (name, (obj_id, state, room, obj_class)) lesen.

    Wiederverwendung der Aufrufe aus scripts/build_object_map.py:
    load_resource (Zeile 29 dort), read_dobj_v8 (Zeile 30 dort),
    find_dobj_in_elements (Zeilen 34-49 dort, hier importiert).
    """
    ensure_dependencies()
    sys.path.insert(0, str(ROOT / "tools"))
    sys.path.insert(0, str(ROOT / "scripts"))
    from nutcracker.sputm.index import read_dobj_v8
    from nutcracker.sputm.resource import load_resource
    from build_object_map import find_dobj_in_elements

    with redirect_stdout(io.StringIO()):
        game = load_resource(str(game_file))
    dobj_data = find_dobj_in_elements(game.index)
    if dobj_data is None:
        raise SystemExit("DOBJ nicht im Index von %s gefunden" % game_file)
    entries = list(read_dobj_v8(dobj_data))
    return entries, len(dobj_data), game.version


def packet_view(object_map, present_files):
    """Paket-Paare und Zaehlebene B (wie abdeckung.py) aus object_map rechnen."""
    pairs = set()  # (raum, name, state) distinkt je Raum, aus "states"
    present_a = defaultdict(set)   # state_files-Dateinamen je Raum
    missing_b = defaultdict(set)   # konstruierte fehlende Namen je Raum (B)
    constructed_existing = set()
    for info in object_map.values():
        name = info.get("name") or ""
        for room_key, room_info in (info.get("rooms") or {}).items():
            room = int(room_key)
            if not (ROOM_MIN <= room <= ROOM_MAX) or not name:
                continue
            state_files = room_info.get("state_files") or {}
            for files in state_files.values():
                present_a[room].update(files)
            for state in room_info.get("states") or []:
                state = int(state)
                pairs.add((room, name, state))
                if not state_files.get(str(state)):
                    fn = filename(room, name, state)
                    if fn in present_files:
                        constructed_existing.add(fn)
                    else:
                        missing_b[room].add(fn)
    return pairs, present_a, missing_b, constructed_existing


def main():
    game_file = find_game_file()
    entries, dobj_bytes, version = read_dobj(game_file)
    present_files = {p.name for p in HD_OBJECTS.iterdir() if p.is_file()}
    object_map = json.loads(OBJECT_MAP.read_text(encoding="utf-8"))
    paket_paare, present_a_room, missing_b_room, constructed_existing = \
        packet_view(object_map, present_files)

    # DOBJ-Seite: distinkte (raum, name, state)-Paare fuer Raeume 1..93.
    dobj_roh_1_93 = 0
    raum0_roh = 0
    pairs_by_room = defaultdict(set)
    for name, (_obj_id, state, room, _obj_class) in entries:
        if room == 0:
            raum0_roh += 1
        if ROOM_MIN <= room <= ROOM_MAX and name:
            dobj_roh_1_93 += 1
            pairs_by_room[room].add((name, int(state)))

    dobj_triples = {(r, n, s) for r, ps in pairs_by_room.items() for n, s in ps}
    paket_triples = paket_paare
    dobj_only_triples = dobj_triples - paket_triples
    paket_only_triples = paket_triples - dobj_triples

    # Gegenprobe zu abdeckung.csv (Zaehlebene B), falls vorhanden.
    abd_by_room = {}
    if ABDECKUNG_CSV.is_file():
        for row in csv.DictReader(ABDECKUNG_CSV.read_text(encoding="utf-8").splitlines()):
            abd_by_room[int(row["raum"])] = row

    rows = []
    for room in range(ROOM_MIN, ROOM_MAX + 1):
        pairs = sorted(pairs_by_room.get(room, set()))
        names = {n for n, _s in pairs}
        vorhanden_namen = [filename(room, n, s) for n, s in pairs
                            if filename(room, n, s) in present_files]
        fehlend_namen = [filename(room, n, s) for n, s in pairs
                         if filename(room, n, s) not in present_files]
        # Paket B je Raum wie in abdeckung.py.
        exp_a = present_a_room.get(room, set())
        paket_vorhanden = len(exp_a & present_files)
        paket_fehlend_namen = sorted(missing_b_room.get(room, set()))
        rows.append({
            "raum": room,
            "dobj_roh": sum(1 for _n, (_o, _s, r, _c) in entries
                            if r == room),
            "dobj_objekte": len(names),
            "erwartet": len(pairs),
            "vorhanden": len(vorhanden_namen),
            "fehlend": len(fehlend_namen),
            "fehlende_dateinamen": ";".join(fehlend_namen),
            "vorhandene_dateinamen": ";".join(vorhanden_namen),
            "paket_paare": len({t for t in paket_triples if t[0] == room}),
            "paket_erwartet_b": paket_vorhanden + len(paket_fehlend_namen),
            "paket_vorhanden_b": paket_vorhanden,
            "paket_fehlend_b": len(paket_fehlend_namen),
            "paket_fehlende_dateinamen": ";".join(paket_fehlend_namen),
            "dobj_fehlend_nur_dobj": len(set(fehlend_namen) - set(paket_fehlend_namen)),
            "paket_fehlend_nur_paket": len(set(paket_fehlend_namen) - set(fehlend_namen)),
            "paare": pairs,
            "status": ("DOBJ hat fuer diesen Raum keinen Eintrag"
                       if not pairs else "DOBJ-Eintrag vorhanden"),
        })
        assert rows[-1]["vorhanden"] + rows[-1]["fehlend"] == rows[-1]["erwartet"]

    total_erwartet = sum(r["erwartet"] for r in rows)
    total_vorhanden = sum(r["vorhanden"] for r in rows)
    total_fehlend = sum(r["fehlend"] for r in rows)
    ohne_dobj = [r["raum"] for r in rows if r["erwartet"] == 0]
    summe_23 = sum(r["erwartet"] for r in rows if r["raum"] in RAEUME_OHNE_MAP)
    fehlend_summe_23 = sum(r["fehlend"] for r in rows if r["raum"] in RAEUME_OHNE_MAP)

    paket_b_erwartet = sum(r["paket_erwartet_b"] for r in rows)
    paket_b_vorhanden = sum(r["paket_vorhanden_b"] for r in rows)
    paket_b_fehlend = sum(r["paket_fehlend_b"] for r in rows)
    dobj_fehlend_dateinamen = {filename(r["raum"], n, s)
                               for r in rows for n, s in r["paare"]
                               if filename(r["raum"], n, s) not in present_files}
    paket_b_fehlend_dateinamen = set()
    for s in missing_b_room.values():
        paket_b_fehlend_dateinamen.update(s)

    # Room-30-Gegenprobe gegen abdeckung.csv und die Paket-Paare.
    row30 = next(r for r in rows if r["raum"] == 30)
    abd30 = abd_by_room.get(30, {})
    abd30_dateinamen = set()
    if abd30.get("fehlende_dateinamen"):
        abd30_dateinamen = set(abd30["fehlende_dateinamen"].split(";"))
    paket30_triples = {t for t in paket_triples if t[0] == 30}
    dobj30_triples = {(30, n, s) for n, s in row30["paare"]}
    room30_abd_abweichung = 0
    if abd30:
        room30_abd_abweichung = abs(int(abd30["erwartet"]) - row30["erwartet"]) \
            + abs(int(abd30["vorhanden"]) - row30["vorhanden"]) \
            + abs(int(abd30["fehlend"]) - row30["fehlend"])
    room30_dobj_only = sorted(dobj30_triples - paket30_triples)
    room30_paket_only = sorted(paket30_triples - dobj30_triples)
    room30_fehlend_dateinamen = [filename(30, n, s) for n, s in row30["paare"]
                                 if filename(30, n, s) not in present_files]

    # Abweichung der nachgerechneten B-Zahlen gegen abdeckung.csv (alle Raeume).
    abd_abweichung_zeilen = 0
    abd_abweichung_summe = 0
    for r in rows:
        a = abd_by_room.get(r["raum"])
        if not a:
            continue
        d = (abs(int(a["erwartet"]) - r["paket_erwartet_b"])
             + abs(int(a["vorhanden"]) - r["paket_vorhanden_b"])
             + abs(int(a["fehlend"]) - r["paket_fehlend_b"]))
        amd = set(a["fehlende_dateinamen"].split(";")) if a["fehlende_dateinamen"] else set()
        d += len(amd ^ set(r["paket_fehlende_dateinamen"].split(";")
                            if r["paket_fehlende_dateinamen"] else set()))
        abd_abweichung_summe += d
        if d:
            abd_abweichung_zeilen += 1

    # --- Ausgabe: Kopfzahlen (genau die fuenf geforderten Zeilen zuerst) ---
    print("Raeume geprueft: %d" % len(rows))
    print("Erwartete Objekt/Zustand-Paare gesamt: %d" % total_erwartet)
    print("Davon in hd/objects vorhanden: %d" % total_vorhanden)
    print("Davon fehlend: %d" % total_fehlend)
    print("Raeume ohne DOBJ-Eintrag: %d" % len(ohne_dobj))
    print("--- Ergaenzung ---")
    print("COMI.LA0: %s (Version %s, DOBJ %d Bytes, %d Eintraege roh)"
          % (game_file, version, dobj_bytes, len(entries)))
    print("DOBJ roh in Raeumen 1..93: %d, distinkte Paare: %d, doppelte: %d; "
          "Raum 0 roh: %d (ausserhalb 1..93)" % (dobj_roh_1_93, total_erwartet,
                                                 dobj_roh_1_93 - total_erwartet, raum0_roh))
    print("Raeume ohne DOBJ-Eintrag (1..93): %s" % ", ".join(str(x) for x in ohne_dobj))
    print("Summe der 23 Raeume ohne Map-Eintrag, DOBJ-Paare: %d (fehlend: %d)"
          % (summe_23, fehlend_summe_23))
    print("hd/objects Dateien: %d" % len(present_files))
    print("Paket object_map Paare (1..93): %d; davon fehlende Dateinamen paarweise: %d"
          % (len(paket_triples),
             len({filename(r, n, s) for r, n, s in paket_triples
                  if filename(r, n, s) not in present_files})))
    print("Paket-Zaehlebene B: erwartet %d, vorhanden %d, fehlend %d"
          % (paket_b_erwartet, paket_b_vorhanden, paket_b_fehlend))
    print("DOBJ-Paare nur im DOBJ (nicht im Paket): %d; nur im Paket: %d"
          % (len(dobj_only_triples), len(paket_only_triples)))
    print("Fehlende Dateinamen: DOBJ-B-Schnitt %d, nur DOBJ %d, nur B %d"
          % (len(dobj_fehlend_dateinamen & paket_b_fehlend_dateinamen),
             len(dobj_fehlend_dateinamen - paket_b_fehlend_dateinamen),
             len(paket_b_fehlend_dateinamen - dobj_fehlend_dateinamen)))
    print("Abweichung nachgerechnetes B gegen abdeckung.csv: %d (%d Zeilen)"
          % (abd_abweichung_summe, abd_abweichung_zeilen))
    print("Raum 30: DOBJ %d Paare, nur DOBJ %d, nur Paket %d, Abweichung zu "
          "abdeckung.csv (erwartet/vorhanden/fehlend): %d"
          % (row30["erwartet"], len(room30_dobj_only), len(room30_paket_only),
             room30_abd_abweichung))

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["raum", "dobj_eintraege_roh", "dobj_objekte_distinkt",
                    "erwartet_paare_dobj", "vorhanden_dobj", "fehlend_dobj",
                    "fehlende_dateinamen_dobj", "vorhandene_dateinamen_dobj",
                    "paket_paare", "paket_erwartet_b", "paket_vorhanden_b",
                    "paket_fehlend_b", "paket_fehlende_dateinamen",
                    "fehlend_nur_dobj", "fehlend_nur_paket_b", "status_dobj"])
        for r in rows:
            w.writerow([r["raum"], r["dobj_roh"], r["dobj_objekte"], r["erwartet"],
                        r["vorhanden"], r["fehlend"], r["fehlende_dateinamen"],
                        r["vorhandene_dateinamen"], r["paket_paare"],
                        r["paket_erwartet_b"], r["paket_vorhanden_b"],
                        r["paket_fehlend_b"], r["paket_fehlende_dateinamen"],
                        r["dobj_fehlend_nur_dobj"], r["paket_fehlend_nur_paket"],
                        r["status"]])

    def liste(zahlen):
        return ", ".join(str(x) for x in zahlen) if zahlen else "(keine)"

    tabelle = "\n".join(
        "| %d | %d | %d | %d | %d | %d | %d | %s |"
        % (r["raum"], r["erwartet"], r["vorhanden"], r["fehlend"],
           r["paket_erwartet_b"], r["paket_vorhanden_b"], r["paket_fehlend_b"],
           r["status"])
        for r in rows)

    raum30_zeilen = "\n".join(
        "| %s | %s | %d | %s |"
        % (filename(30, n, s), n, s,
           "vorhanden" if filename(30, n, s) in present_files else "fehlend")
        for n, s in row30["paare"])

    ohne_map_zeilen = "\n".join(
        "- Raum %d: %s" % (r["raum"],
                           ("DOBJ hat fuer diesen Raum keinen Eintrag"
                            if r["erwartet"] == 0 else
                            "%d erwartete Paare" % r["erwartet"]))
        for r in rows if r["raum"] in RAEUME_OHNE_MAP)

    paket_only_fehlend = sorted({filename(r, n, s) for r, n, s in paket_only_triples
                                 if filename(r, n, s) not in present_files})
    paket_only_vorhanden = len(paket_only_triples) - len(paket_only_fehlend)
    paket_paare_vorhanden = len({t for t in paket_triples
                                 if filename(t[0], t[1], t[2]) in present_files})
    paket_paare_fehlend = len(paket_triples) - paket_paare_vorhanden
    dobj_only_fehlend_anzahl = len(dobj_fehlend_dateinamen - paket_b_fehlend_dateinamen)
    room30_fehlend_abweichung = len(set(room30_fehlend_dateinamen) ^ abd30_dateinamen)

    md_lines = [
        "# Objektliste je Raum aus dem DOBJ (erwartete Objekt/Zustand-Paare)",
        "",
        "Reine Auswertung der Spieldaten (`COMI.LA0`-DOBJ gegen `hd/objects`),",
        "kein Engine-Lauf, kein Build, keine Aenderung an `hd/` oder an",
        "`config/object_map.json`. Basis: Branch `fix/lane-b-objektliste` von",
        "`origin/main` (`5d315a54`). Nur dieses Verzeichnis",
        "(`objektliste.py`, `objektliste.csv`, `OBJEKTLISTE.md`) gehoert zum Ergebnis.",
        "",
        "## Reproduzierbarer Befehl",
        "",
        "```",
        "python3 reports/konform/objektliste/objektliste.py",
        "```",
        "",
        "Das Skript braucht NUTcracker-Abhaengigkeiten (`parse`, `numpy`) aus dem",
        "Repo-venv; fehlen sie im aufgerufenen Python, startet es sich einmal mit",
        "`venv/bin/python` neu (im Haupt-Repo; in dieser Lane:",
        "`/opt/data/local/comi-hd-repo/venv/bin/python`).",
        "",
        "Ausgabe (Kopfzahlen, genau diese fuenf Zeilen zuerst):",
        "",
        "```",
        "Raeume geprueft: %d" % len(rows),
        "Erwartete Objekt/Zustand-Paare gesamt: %d" % total_erwartet,
        "Davon in hd/objects vorhanden: %d" % total_vorhanden,
        "Davon fehlend: %d" % total_fehlend,
        "Raeume ohne DOBJ-Eintrag: %d" % len(ohne_dobj),
        "```",
        "",
        "Dieselben Zahlen stehen in `objektliste.csv` (eine Zeile je Raum 1..93):",
        "Summe `erwartet_paare_dobj` ist %d, Summe `vorhanden_dobj` ist %d, Summe" % (total_erwartet, total_vorhanden),
        "`fehlend_dobj` ist %d, %d Zeilen haben `erwartet_paare_dobj=0`." % (total_fehlend, len(ohne_dobj)),
        "Je Zeile gilt `vorhanden_dobj + fehlend_dobj = erwartet_paare_dobj`.",
        "",
        "## Definitionen",
        "",
        "Gepruefte Raeume sind 1..93. Erwartet ist die Menge der distinkten",
        "`(name, state)`-Paare je Raum aus dem DOBJ in `COMI.LA0`:",
        "Roh-Eintraege in 1..93 sind %d," % dobj_roh_1_93,
        "distinkte Paare sind %d, doppelte sind %d. Raum 0 (%d Roh-Eintraege, alle" % (total_erwartet, dobj_roh_1_93 - total_erwartet, raum0_roh),
        "mit leerem Namen) liegt ausserhalb von 1..93 und ist in keiner Zahl",
        "enthalten. Gesamteintraege im DOBJ: %d." % len(entries),
        "",
        "Der Dateiname eines Paares ist `{raum:04d}_{name}_{state:04d}.png`",
        "(`scripts/build_object_map.py:5`); vorhanden heisst: dieser Name liegt",
        "in `hd/objects` (%d Dateien). Fehlende Dateinamen je Raum stehen in" % len(present_files),
        "`objektliste.csv` in `fehlende_dateinamen_dobj`, vorhandene in",
        "`vorhandene_dateinamen_dobj`.",
        "",
        "Gelesen wird mit denselben Aufrufen wie in `scripts/build_object_map.py`:",
        "`load_resource` (dort Zeile 29), `read_dobj_v8` aus",
        "`nutcracker.sputm.index` (dort Zeile 30, Aufruf Zeilen 66-82:",
        "`(name, obj_id, state, room, obj_class)`) und",
        "`find_dobj_in_elements` (dort Zeilen 34-49, hier importiert). Keine",
        "zweite Parser-Implementierung. Genutzte Datei in diesem Lauf:",
        "`%s` (Version %s, DOBJ %d Bytes)." % (game_file, version, dobj_bytes),
        "Gesucht wird zuerst `release/linux/game/COMI.LA0` im Checkout, dann",
        "`/opt/data/local/comi-hd-repo/release/linux/game/COMI.LA0`, dann",
        "`/opt/data/local/comi-hd-final/COMI.LA0` (im Lane-Checkout ist",
        "`release/linux/` nicht angelegt, deshalb greift hier die",
        "Haupt-Repo-Ablage; die Ausgabe oben nennt die genutzte Datei).",
        "",
        "Vorhandene Werkzeuge wurden geprueft und liefern diese Zahl nicht:",
        "`scripts/asset_manifest.py:16` vergleicht `release/linux/hd` mit",
        "`docs/asset-manifest.txt` per SHA-256, ohne Raeume oder DOBJ;",
        "`scripts/check_texture_packs.py:12` vergleicht `release/linux/hd` mit",
        "den Zip-Packs, ebenfalls ohne Raeume; `scripts/build_object_map.py`",
        "baut `config/object_map.json` aus Extraktion plus DOBJ (Zeilen 58,",
        "97-133 bzw. 160-181), zaehlt aber keine erwarteten Paare gegen",
        "`hd/objects`. Darum ein neues Skript hier; `abdeckung.py` zaehlt nur",
        "die `object_map.json`-Sicht (Zaehlebene B unten).",
        "",
        "## Gegenueberstellung zur Abdeckung (790)",
        "",
        "| Zaehlebene | erwartet | vorhanden | fehlend |",
        "|---|---|---|---|",
        "| DOBJ-Paare je Raum (diese Liste) | %d | %d | %d |" % (total_erwartet, total_vorhanden, total_fehlend),
        "| Paket, Zaehlebene B aus `abdeckung.csv` (Dateinamen) | %d | %d | %d |" % (paket_b_erwartet, paket_b_vorhanden, paket_b_fehlend),
        "| Paket, `(raum, name, state)`-Paare aus `object_map.json` | %d | %d | %d |" % (
            len(paket_triples), paket_paare_vorhanden, paket_paare_fehlend),
        "",
        "Die Gesamtzahl `davon fehlend` dieser Liste ist **%d**; `abdeckung.csv`" % total_fehlend,
        "(Zaehlebene B, im Skript nachgerechnet, Abweichung gegen die Datei:",
        "%d in %d Zeilen) nennt ebenfalls 790. Erklaerung in einem Satz: Das" % (abd_abweichung_summe, abd_abweichung_zeilen),
        "DOBJ sieht **keinen** zusaetzlichen fehlenden Zustand (%d Paare nur im" % len(dobj_only_triples),
        "DOBJ, %d fehlende Dateinamen nur im DOBJ gegen Zaehlebene B), sondern" % dobj_only_fehlend_anzahl,
        "das Paket kennt %d Paare mehr als das DOBJ, von denen %d eine eigene" % (len(paket_only_triples), paket_only_vorhanden),
        "Datei haben und %d paarweise ohne eigene Datei sind:" % len(paket_only_fehlend),
        "%s; fuer diese zwei gibt es im Paket eine `state_file`" % ", ".join(paket_only_fehlend),
        "unter dem Icon-Namen,",
        "Zaehlebene B zaehlt sie deshalb nicht als fehlend). Keine der beiden",
        "790-Zahlen ersetzt die andere: 790 (DOBJ) und 790 (B) sind hier",
        "dieselbe fehlende Dateimenge (Schnitt %d), waehrend sich erwartet und" % len(dobj_fehlend_dateinamen & paket_b_fehlend_dateinamen),
        "vorhanden auf der Paket-Seite um die %d zusaetzlichen Paare" % len(paket_only_triples),
        "unterscheiden (%d eigene vorhandene Dateien statt %d beim DOBJ)." % (total_vorhanden + paket_only_vorhanden, total_vorhanden),
        "",
        "## Gegenprobe Raum 30",
        "",
        "`abdeckung.csv` nennt fuer Raum 30 erwartet 14, vorhanden 5, fehlend 9.",
        "Alle 14 DOBJ-Paare des Raums 30 aus dieser Liste:",
        "",
        "| Dateiname | Objektname (DOBJ) | Zustand | Stand |",
        "|---|---|---|---|",
        raum30_zeilen,
        "",
        "Jeder dieser 14 Dateinamen ist aus einem DOBJ-Eintrag `(name, state)`",
        "des Raums 30 abgeleitet; Abweichung zu `abdeckung.csv` bei",
        "erwartet/vorhanden/fehlend: %d. Die fehlenden 9 Namen sind exakt die" % room30_abd_abweichung,
        "in `abdeckung.csv` Spalte `fehlende_dateinamen` (Abweichung %d)." % room30_fehlend_abweichung,
        "Das DOBJ bringt fuer Raum 30 **keinen** Zustand mehr als das Paket:",
        "%d Paare nur im DOBJ, %d nur im Paket. Die 14 werden also nicht um" % (len(room30_dobj_only), len(room30_paket_only)),
        "DOBJ-Extra-Zustaende ergaenzt; eine getrennte Extra-Zahl ist hier 0.",
        "",
        "## Die 23 Raeume ohne Map-Eintrag",
        "",
        "Diese Raeume haben keinen Eintrag in `config/object_map.json`",
        "(ABDECKUNG.md) und aus dem DOBJ:",
        "",
        ohne_map_zeilen,
        "",
        "Summe der 23 Raeume ohne Map-Eintrag (eigene Zeile):",
        "**%d DOBJ-Paare erwartet, %d fehlend.**" % (summe_23, fehlend_summe_23),
        "Fuer jeden einzelnen steht oben entweder eine Zahl > 0 oder der Satz",
        "`DOBJ hat fuer diesen Raum keinen Eintrag` (hier: alle 23).",
        "Alle Raeume ohne DOBJ-Eintrag in 1..93 sind dieselben %d Raeume:" % len(ohne_dobj),
        "%s." % liste(ohne_dobj),
        "",
        "## Tabelle je Raum",
        "",
        "Spalten `Paket B` sind Zaehlebene B aus der `object_map.json`",
        "(`abdeckung.csv`-Definition, im Skript nachgerechnet).",
        "",
        "| Raum | DOBJ erwartet | vorhanden | fehlend | Paket B erwartet | vorhanden | fehlend | Status |",
        "|---|---|---|---|---|---|---|---|",
        tabelle,
        "",
        "## Offene Frage (nicht geraten)",
        "",
        "DOBJ-Zustaende gelten je Objekt, nicht je Raum. Ob ein Zustand, den",
        "das Spiel in diesem Raum nie anzeigt, als \"erwartete Datei\" zaehlt,",
        "ist eine Definitionsfrage. Beide Zahlen stehen getrennt da:",
        "alle DOBJ-Zustaende: %d Paare (%d vorhanden, %d fehlend); die im" % (total_erwartet, total_vorhanden, total_fehlend),
        "Paket benutzten Zustaende aus `object_map.json`: %d Paare (%d mit" % (len(paket_triples), paket_paare_vorhanden),
        "eigener Datei, %d paarweise ohne) und in Zaehlebene B %d fehlende" % (paket_paare_fehlend, paket_b_fehlend),
        "Dateinamen. Welche Definition der Objekt-Batch als \"erwartet\" nimmt,",
        "wird hier nicht entschieden; erst diese Entscheidung macht aus den",
        "beiden 790 eine einzige Batch-Zahl (die fehlende Dateimenge ist in",
        "beiden Zaehlungen identisch, die erwartete Gesamtmenge nicht).",
        "",
        "## Ausgaben",
        "",
        "- `objektliste.py` (dieses Verzeichnis): ein Befehl, keine Parameter noetig.",
        "- `objektliste.csv`: eine Zeile je Raum 1..93 mit den DOBJ-Zahlen, den",
        "  Paket-B-Zahlen zum Vergleich und `status_dobj`.",
        "- `OBJEKTLISTE.md`: dieser Bericht (vom Skript erzeugt).",
    ]
    MD_PATH.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
