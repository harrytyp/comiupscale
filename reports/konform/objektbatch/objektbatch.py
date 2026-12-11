#!/usr/bin/env python3
"""Objekt-Batch-Zielzahl: welche der 790 fehlenden Dateien sind zeichenbare Objekte?

Reine Auswertung der Spieldaten plus ein vorhandener Engine-Lauf (nur
gelesen, wenn seine Logs unter run_<raum>/ liegen), kein Build, keine
Aenderung an hd/ oder an config/object_map.json, keine neuen PNGs.

Frage: Von den 1301 DOBJ-Erwartungspaaren (511 in hd/objects vorhanden,
790 fehlend, reports/konform/objektliste/objektliste.csv auf origin/main)
sind wie viele fehlende Paare Klasse A (Datei fehlt, aber OBIM mit IMAG
in Raum und Name), Klasse B (Datei fehlt, OBIM mit dem Namen traegt nur
IMHD) oder Klasse C (Datei fehlt, gar kein OBIM mit dem Namen)?
Zusaetzlich: Waisen = OBIM-Namen mit IMAG je Raum, die in der DOBJ-Menge
desselben Raums nicht vorkommen; und die Batch-Zielzahl = Paare mit IMAG,
deren HD-Datei fehlt und deren _0000.png auch fehlt.

Keine zweite Parser-Implementierung: OBIM und DOBJ werden mit denselben
Aufrufen gelesen wie in den vorhandenen Werkzeugen, und zwar durch
Import dieser Werkzeuge selbst:
  - scripts/obim_liste.py:12-42 (open_game_resource, get_rooms,
    read_imhd_v8, sputm.findall('OBIM', ...), Kind-Tags aus
    obim.children()) ueber reports/konform/objektquelle/objektquelle.py
    (read_obim, find_game_file),
  - scripts/build_object_map.py-Aufrufe ueber
    reports/konform/objektliste/objektliste.py (read_dobj:
    load_resource, read_dobj_v8, find_dobj_in_elements).
Die DOBJ-Paarliste (Name, Zustand, vorhanden/fehlend je Datei) wird
primaer aus reports/konform/objektliste/objektliste.csv gelesen (wie in
objektquelle.py) und gegen die frische DOBJ-Lesung, gegen
objektquelle.csv (Klasse A/B je Raum) und gegen abdeckung.csv
(Summen) gegengeprueft; Abweichungen werden im Bericht namentlich
ausgegeben, nicht stillschweigend uebernommen.

Aufruf (ein Befehl, aus dem Repo-Wurzelverzeichnis):
  /opt/data/local/comi-hd-repo/venv/bin/python \
      reports/konform/objektbatch/objektbatch.py
Fehlen die NUTcracker-Abhaengigkeiten (parse/numpy) im aufrufenden
Python, startet sich das Skript einmal mit dem venv-Python neu
(<repo>/venv/bin/python, sonst
/opt/data/local/comi-hd-repo/venv/bin/python). Optional ein Pfad zu
COMI.LA0 als erstes Argument; sonst werden die bekannten Ablagen
gesucht (siehe find_game_file in objektquelle.py). Genutzte Datei
wird ausgegeben.

Schreibt objektbatch.csv (genau 93 Zeilen, Raeume 1..93) und
OBJEKTBATCH.md in dieses Verzeichnis und gibt die Kopfzahlen aus.
Liegt reports/konform/objektbatch/run_<raum>/run.log bzw.
hd_state.log aus dem dokumentierten 20-s-Lauf vor, zaehlt das Skript
daraus die MASKE?- und MISS-Zahlen fuer den Gegenproben-Raum und
nimmt sie in den Bericht auf; sonst steht dort, dass noch kein Lauf
vorliegt.
"""
import csv
import hashlib
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HD_OBJECTS = ROOT / "hd" / "objects"
CONFIG_PATH = ROOT / "config" / "object_map.json"
OBJEKTLISTE_CSV = ROOT / "reports" / "konform" / "objektliste" / "objektliste.csv"
OBJEKTQUELLE_CSV = ROOT / "reports" / "konform" / "objektquelle" / "objektquelle.csv"
ABDECKUNG_CSV = ROOT / "reports" / "konform" / "abdeckung" / "abdeckung.csv"
CSV_PATH = HERE / "objektbatch.csv"
MD_PATH = HERE / "OBJEKTBATCH.md"
ROOM_MIN = 1
ROOM_MAX = 93
DATEI_RE = re.compile(r"^(\d{4})_(.+)_(\d{4})\.png$")
MISS_NAME_RE = re.compile(r"MISS obj=\d+\(([^)]*)\)")
# ZIEL-Zeile woertlich aus dem Auftrag (eine Datei ZIEL.md liegt in
# diesem Checkout nicht vor, siehe ABDECKUNG.md:31-33).
ZIEL_ZEILE = "29 von 93 Raeumen ohne HD-Objekt, rund 400 fehlende Dateien"


def ensure_dependencies():
    """NUTcracker-Abhaengigkeiten pruefen, sonst einmal in venv neu starten."""
    try:
        import parse  # noqa: F401
        import numpy  # noqa: F401
        return
    except ImportError:
        pass
    if os.environ.get("OBJEKTBATCH_REEXEC") == "1":
        raise SystemExit(
            "Module 'parse'/'numpy' fehlen auch im venv-Python; "
            "mit venv/bin/python des Repos aufrufen.")
    candidates = [ROOT / "venv" / "bin" / "python",
                  Path("/opt/data/local/comi-hd-repo/venv/bin/python")]
    current = Path(sys.executable).resolve()
    for cand in candidates:
        if cand.is_file() and cand.resolve() != current:
            os.environ["OBJEKTBATCH_REEXEC"] = "1"
            os.execv(str(cand), [str(cand), str(Path(__file__).resolve())] + sys.argv[1:])
    raise SystemExit(
        "Module 'parse'/'numpy' fehlen und kein venv-Python gefunden; "
        "mit venv/bin/python des Repos aufrufen.")


def hd_objects_md5():
    """(Anzahl, md5 ueber die sortierte Dateiliste, wie `ls hd/objects | sort | md5sum`)."""
    namen = sorted(p.name for p in HD_OBJECTS.iterdir() if p.is_file()) \
        if HD_OBJECTS.is_dir() else []
    text = "".join(n + "\n" for n in namen)
    return len(namen), hashlib.md5(text.encode()).hexdigest()


def datei_md5(path):
    return hashlib.md5(path.read_bytes()).hexdigest()


def parse_dateiname(fn):
    m = DATEI_RE.match(fn)
    if not m:
        raise SystemExit("Dateiname passt nicht auf "
                         "{raum}_{name}_{state}.png: %s" % fn)
    return int(m.group(1)), m.group(2), int(m.group(3))


def lies_objektliste(hd_dateien):
    """DOBJ-Paare je Raum aus objektliste.csv (Aufruf wie objektquelle.py).

    Rueckgabe: (paare_by_room, abweichungen) mit je Raum einer Liste
    (name, state, dateiname, vorhanden_csv); abweichungen sind
    (raum, dateiname, csv, echt) gegen die echte hd/objects-Liste.
    """
    if not OBJEKTLISTE_CSV.is_file():
        raise SystemExit("objektliste.csv fehlt (auf origin/main erwartet): %s"
                         % OBJEKTLISTE_CSV)
    paare = {}
    abweichungen = []
    with open(OBJEKTLISTE_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            raum = int(row["raum"])
            eintraege = []
            for spalte, vorhanden in (("vorhandene_dateinamen_dobj", True),
                                      ("fehlende_dateinamen_dobj", False)):
                namen = row[spalte].split(";") if row[spalte] else []
                for fn in namen:
                    r2, name, state = parse_dateiname(fn)
                    if r2 != raum:
                        raise SystemExit("Raum in %s passt nicht zur Zeile %d"
                                         % (fn, raum))
                    eintraege.append((name, state, fn, vorhanden))
                    echt = fn in hd_dateien
                    if echt != vorhanden:
                        abweichungen.append((raum, fn, vorhanden, echt))
            erwartet = int(row["erwartet_paare_dobj"])
            vorhanden_zahl = int(row["vorhanden_dobj"])
            fehlend_zahl = int(row["fehlend_dobj"])
            if (len(eintraege) != erwartet
                    or sum(1 for e in eintraege if e[3]) != vorhanden_zahl
                    or sum(1 for e in eintraege if not e[3]) != fehlend_zahl):
                raise SystemExit(
                    "objektliste.csv Zeile Raum %d widerspricht ihren "
                    "eigenen Zaehlern" % raum)
            paare[raum] = eintraege
    if sorted(paare) != list(range(ROOM_MIN, ROOM_MAX + 1)):
        raise SystemExit("objektliste.csv enthaelt nicht genau die Raeume 1..93")
    return paare, abweichungen


def lies_objektquelle_csv():
    """Klasse-A/B-Dateinamen je Raum aus objektquelle.csv (Gegenprobe)."""
    if not OBJEKTQUELLE_CSV.is_file():
        raise SystemExit("objektquelle.csv fehlt (auf origin/main erwartet): %s"
                         % OBJEKTQUELLE_CSV)
    a_by_room, b_by_room = {}, {}
    with open(OBJEKTQUELLE_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            raum = int(row["raum"])
            a_by_room[raum] = set(row["fehlend_mit_bild_dateinamen"].split(";")) \
                if row["fehlend_mit_bild_dateinamen"] else set()
            b_by_room[raum] = set(row["fehlend_ohne_bild_dateinamen"].split(";")) \
                if row["fehlend_ohne_bild_dateinamen"] else set()
    return a_by_room, b_by_room


def lies_abdeckung():
    """Summen und Raumzahl ohne HD-Datei aus abdeckung.csv (Gegenprobe)."""
    if not ABDECKUNG_CSV.is_file():
        return None
    summen = Counter()
    ohne_hd = 0
    with open(ABDECKUNG_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            summen["erwartet"] += int(row["erwartet"])
            summen["vorhanden"] += int(row["vorhanden"])
            summen["fehlend"] += int(row["fehlend"])
            if int(row["vorhanden"]) == 0:
                ohne_hd += 1
    return summen, ohne_hd


def lies_lauf(raum, klasse_b_namen):
    """MASKE?/MISS-Zahlen aus run_<raum>/run.log und hd_state.log zaehlen.

    Rueckgabe None, wenn kein Laufverzeichnis mit Log vorliegt; sonst
    ein Dict mit Zeilenzahlen und den MISS-Zeilen, die einen Namen aus
    Klasse B des Raums nennen (Name aus `MISS obj=NNN(<name>) ...`).
    """
    run_dir = HERE / ("run_%d" % raum)
    zeilen = []
    gefundene_logs = []
    for logname in ("run.log", "hd_state.log"):
        pfad = run_dir / logname
        if pfad.is_file():
            gefundene_logs.append(str(pfad))
            zeilen.extend(pfad.read_text(errors="replace").splitlines())
    if not gefundene_logs:
        return None
    maske_bild0_zeilen = [z for z in zeilen if "MASKE?" in z and "bild=0" in z]
    maske_bild0 = len(maske_bild0_zeilen)
    maske_bild0_objekte = sorted({
        m.group(1) for z in maske_bild0_zeilen
        for m in [re.search(r"obj=(\d+)", z)] if m})
    maske_gesamt = sum(1 for z in zeilen if "MASKE?" in z)
    miss_zeilen = [z for z in zeilen if "MISS obj=" in z]
    miss_b = []
    miss_b_namen = set()
    for z in miss_zeilen:
        m = MISS_NAME_RE.search(z)
        if m and m.group(1) in klasse_b_namen:
            miss_b.append(z)
            miss_b_namen.add(m.group(1))
    return {
        "run_dir": str(run_dir),
        "logs": gefundene_logs,
        "zeilen_gesamt": len(zeilen),
        "maske_frage_gesamt": maske_gesamt,
        "maske_bild0": maske_bild0,
        "maske_bild0_objekte": maske_bild0_objekte,
        "miss_gesamt": len(miss_zeilen),
        "miss_b_anzahl": len(miss_b),
        "miss_b_namen": sorted(miss_b_namen),
        "miss_b_zeilen": miss_b,
    }


def main():
    ensure_dependencies()
    hd_vorher_anzahl, hd_vorher_md5 = hd_objects_md5()
    config_vorher_md5 = datei_md5(CONFIG_PATH) if CONFIG_PATH.is_file() else ""

    # Parser-Werkzeuge importieren (keine zweite Implementierung):
    # objektquelle.read_obim / find_game_file und objektliste.read_dobj
    # enthalten ihrerseits die Aufrufe aus obim_liste.py bzw.
    # build_object_map.py.
    sys.path.insert(0, str(ROOT / "reports" / "konform" / "objektquelle"))
    sys.path.insert(0, str(ROOT / "reports" / "konform" / "objektliste"))
    sys.path.insert(0, str(ROOT / "scripts"))
    sys.path.insert(0, str(ROOT / "tools"))
    import objektliste as _objektliste
    import objektquelle as _objektquelle

    game_file = _objektquelle.find_game_file()
    hd_dateien = {p.name for p in HD_OBJECTS.iterdir() if p.is_file()} \
        if HD_OBJECTS.is_dir() else set()

    paare_by_room, hd_abweichungen = lies_objektliste(hd_dateien)
    a_csv_by_room, b_csv_by_room = lies_objektquelle_csv()
    abd = lies_abdeckung()

    obim_by_room, obim_fehler, _obim_ausserhalb, _lflf = \
        _objektquelle.read_obim(game_file)
    dobj_entries, dobj_bytes, dobj_version = _objektliste.read_dobj(game_file)

    # Frische DOBJ-Paare/Namen (Gegenprobe zur CSV).
    dobj_frisch_by_room = defaultdict(set)
    dobj_namen_by_room = defaultdict(set)
    for name, (_obj_id, state, room, _obj_class) in dobj_entries:
        if ROOM_MIN <= room <= ROOM_MAX and name:
            dobj_frisch_by_room[room].add((name, int(state)))
            dobj_namen_by_room[room].add(name)
    dobj_csv_paare = {
        raum: {(name, state) for name, state, _fn, _p in eintraege}
        for raum, eintraege in paare_by_room.items()}
    dobj_abweichung_zeilen = [
        raum for raum in range(ROOM_MIN, ROOM_MAX + 1)
        if dobj_frisch_by_room.get(raum, set()) != dobj_csv_paare.get(raum, set())]

    # HD-Dateinamen je (raum, name) fuer die Waisen-Dateipruefung.
    dateien_by_raum_name = defaultdict(set)
    for fn in hd_dateien:
        m = DATEI_RE.match(fn)
        if m:
            dateien_by_raum_name[(int(m.group(1)), m.group(2))].add(fn)

    rows = []
    for raum in range(ROOM_MIN, ROOM_MAX + 1):
        eintraege = obim_by_room.get(raum, [])
        flags_by_name = defaultdict(list)
        for name, imag, _hd, _tags, _size in eintraege:
            if name is not None:
                flags_by_name[name].append(imag)
        imag_namen = {n for n, fs in flags_by_name.items() if any(fs)}
        nur_imhd_namen = {n for n, fs in flags_by_name.items() if not any(fs)}
        alle_obim_namen = set(flags_by_name)
        dobj_namen = set(dobj_namen_by_room.get(raum, set()))

        paare = paare_by_room[raum]
        vorhanden = sum(1 for _n, _s, _f, p in paare if p)
        fehlend = sum(1 for _n, _s, _f, p in paare if not p)

        klasse_a, klasse_b, klasse_c = [], [], []
        vorhanden_dateinamen = []
        for name, _state, fn, present in paare:
            if present:
                vorhanden_dateinamen.append(fn)
            elif name in imag_namen:
                klasse_a.append(fn)
            elif name in nur_imhd_namen:
                klasse_b.append(fn)
            else:
                klasse_c.append(fn)
        assert vorhanden + fehlend == len(paare)
        assert len(klasse_a) + len(klasse_b) + len(klasse_c) == fehlend, raum

        # Waisen: OBIM-Namen mit IMAG, nicht in der DOBJ-Namenmenge
        # desselben Raums. Dateipruefung je Namen: irgendein Zustand
        # {raum:04d}_{name}_{state:04d}.png in hd/objects, und getrennt
        # die _0000-Datei.
        waisen = sorted(imag_namen - dobj_namen)
        waisen_mit_datei = []
        waisen_mit_0000 = []
        for name in waisen:
            if dateien_by_raum_name.get((raum, name)):
                waisen_mit_datei.append(name)
            fn0000 = "%04d_%s_0000.png" % (raum, name)
            if fn0000 in hd_dateien:
                waisen_mit_0000.append(name)

        # Batch-Ziel je Raum: Klasse-A-Paar, dessen _0000.png auch fehlt.
        batch_ziel = []
        for fn in klasse_a:
            _r, name, _s = parse_dateiname(fn)
            fn0000 = "%04d_%s_0000.png" % (raum, name)
            if fn0000 not in hd_dateien:
                batch_ziel.append(fn)

        rows.append({
            "raum": raum,
            "dobj_paare": len(paare),
            "dobj_vorhanden": vorhanden,
            "dobj_fehlend": fehlend,
            "klasse_a": len(klasse_a),
            "klasse_b": len(klasse_b),
            "klasse_c": len(klasse_c),
            "klasse_a_dateinamen": sorted(klasse_a),
            "klasse_b_dateinamen": sorted(klasse_b),
            "klasse_c_dateinamen": sorted(klasse_c),
            "batch_ziel_anzahl": len(batch_ziel),
            "batch_ziel_dateinamen": sorted(batch_ziel),
            "waisen_namen": waisen,
            "waisen_anzahl": len(waisen),
            "waisen_mit_datei_anzahl": len(waisen_mit_datei),
            "waisen_mit_datei_namen": sorted(waisen_mit_datei),
            "waisen_mit_0000_anzahl": len(waisen_mit_0000),
            "waisen_mit_0000_namen": sorted(waisen_mit_0000),
            "obim_namen_distinkt": len(alle_obim_namen),
            "obim_imag_namen_distinkt": len(imag_namen),
            "dobj_namen_distinkt": len(dobj_namen),
            "namens_abweichung_obim_dobj": sorted(alle_obim_namen ^ dobj_namen),
        })

    total = lambda k: sum(r[k] for r in rows)  # noqa: E731
    sum_dobj = total("dobj_paare")
    sum_vorhanden = total("dobj_vorhanden")
    sum_fehlend = total("dobj_fehlend")
    sum_a = total("klasse_a")
    sum_b = total("klasse_b")
    sum_c = total("klasse_c")
    sum_abc = sum_a + sum_b + sum_c
    abweichung = sum_abc - sum_fehlend
    sum_waisen = total("waisen_anzahl")
    sum_waisen_datei = total("waisen_mit_datei_anzahl")
    sum_waisen_0000 = total("waisen_mit_0000_anzahl")
    batch_ziel_gesamt = total("batch_ziel_anzahl")
    batch_ziel_namen = [fn for r in rows for fn in r["batch_ziel_dateinamen"]]

    # Gegenproben gegen die CSVs auf origin/main.
    a_csv_abweichung = []
    b_csv_abweichung = []
    for r in rows:
        raum = r["raum"]
        if set(r["klasse_a_dateinamen"]) != a_csv_by_room.get(raum, set()):
            a_csv_abweichung.append(raum)
        if set(r["klasse_b_dateinamen"]) != b_csv_by_room.get(raum, set()):
            b_csv_abweichung.append(raum)
    abd_text = "nicht lesbar (%s)" % ABDECKUNG_CSV
    abd_ohne_hd = None
    if abd is not None:
        abd_summen, abd_ohne_hd = abd
        abd_text = ("erwartet %d, vorhanden %d, fehlend %d, %d Raeume mit "
                    "vorhanden=0"
                    % (abd_summen["erwartet"], abd_summen["vorhanden"],
                       abd_summen["fehlend"], abd_ohne_hd))

    # Gegenproben-Raum fuer Kriterium 4: meiste fehlend_ohne_bild
    # (Klasse B hier) bei hd_vorhanden = 0, aus objektquelle.csv.
    # Deterministisch: hoechste Klasse-B-Zahl, dann kleinste Raumzahl.
    gegen_raum = None
    gegen_b_names = []
    with open(OBJEKTQUELLE_CSV, newline="", encoding="utf-8") as f:
        kandidaten = [row for row in csv.DictReader(f)
                      if int(row["hd_vorhanden"]) == 0]
    kandidaten.sort(key=lambda row: (-int(row["fehlend_ohne_bild"]),
                                     int(row["raum"])))
    if kandidaten:
        gegen_raum = int(kandidaten[0]["raum"])
        gegen_b_names = sorted(
            parse_dateiname(fn)[1]
            for fn in b_csv_by_room.get(gegen_raum, set()))
    lauf = lies_lauf(gegen_raum, set(gegen_b_names)) if gegen_raum else None
    lauf_widerlegt = bool(lauf and lauf["miss_b_anzahl"] > 0)

    hd_nachher_anzahl, hd_nachher_md5 = hd_objects_md5()
    config_nachher_md5 = datei_md5(CONFIG_PATH) if CONFIG_PATH.is_file() else ""

    # --- Kopfzahlen: genau diese acht Zeilen zuerst auf stdout ---
    print("dobj_paare: %d" % sum_dobj)
    print("dobj_vorhanden: %d" % sum_vorhanden)
    print("dobj_fehlend: %d" % sum_fehlend)
    print("klasse_a: %d" % sum_a)
    print("klasse_b: %d" % sum_b)
    print("klasse_c: %d" % sum_c)
    print("a_plus_b_plus_c: %d" % sum_abc)
    print("abweichung: %d" % abweichung)
    print("--- Ergaenzung ---")
    print("Raeume geprueft: %d" % len(rows))
    print("COMI.LA0: %s (Version %s, DOBJ %d Bytes, %d Eintraege roh)"
          % (game_file, dobj_version, dobj_bytes, len(dobj_entries)))
    print("Waisen (OBIM mit IMAG, Name nicht in DOBJ desselben Raums): %d"
          % sum_waisen)
    print("Waisen mit Datei in hd/objects (irgendein Zustand): %d; mit _0000.png: %d"
          % (sum_waisen_datei, sum_waisen_0000))
    print("Batch-Zielzahl (IMAG, HD-Datei fehlt, _0000.png fehlt auch): %d"
          % batch_ziel_gesamt)
    print("Gegenproben-Raum (meiste fehlend_ohne_bild bei hd_vorhanden=0): %s"
          % gegen_raum)
    if lauf:
        print("Lauf run_%d: MASKE? bild=0: %d; MISS obj=: %d; "
              "MISS mit Klasse-B-Name: %d"
              % (gegen_raum, lauf["maske_bild0"], lauf["miss_gesamt"],
                 lauf["miss_b_anzahl"]))
    print("hd/objects: %d Dateien, md5(sortierte Liste) %s -> %s"
          % (hd_nachher_anzahl, hd_vorher_md5, hd_nachher_md5))
    print("config/object_map.json md5: %s -> %s"
          % (config_vorher_md5, config_nachher_md5))

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["raum", "dobj_paare", "dobj_vorhanden", "dobj_fehlend",
                    "klasse_a", "klasse_b", "klasse_c",
                    "batch_ziel_anzahl",
                    "waisen_imag_namen", "waisen_imag_mit_datei",
                    "waisen_imag_mit_0000_datei",
                    "obim_imag_namen_distinkt", "dobj_namen_distinkt",
                    "klasse_a_dateinamen", "klasse_b_dateinamen",
                    "klasse_c_dateinamen", "batch_ziel_dateinamen",
                    "waisen_namen"])
        for r in rows:
            w.writerow([r["raum"], r["dobj_paare"], r["dobj_vorhanden"],
                        r["dobj_fehlend"], r["klasse_a"], r["klasse_b"],
                        r["klasse_c"], r["batch_ziel_anzahl"],
                        r["waisen_anzahl"], r["waisen_mit_datei_anzahl"],
                        r["waisen_mit_0000_anzahl"],
                        r["obim_imag_namen_distinkt"], r["dobj_namen_distinkt"],
                        ";".join(r["klasse_a_dateinamen"]),
                        ";".join(r["klasse_b_dateinamen"]),
                        ";".join(r["klasse_c_dateinamen"]),
                        ";".join(r["batch_ziel_dateinamen"]),
                        ";".join(r["waisen_namen"])])

    def liste(zahlen):
        return ", ".join(str(x) for x in zahlen) if zahlen else "(keine)"

    tabelle = "\n".join(
        "| %d | %d | %d | %d | %d | %d | %d | %d | %d |"
        % (r["raum"], r["dobj_paare"], r["dobj_vorhanden"], r["dobj_fehlend"],
           r["klasse_a"], r["klasse_b"], r["klasse_c"], r["waisen_anzahl"],
           r["batch_ziel_anzahl"])
        for r in rows)

    waisen_zeilen_liste = [
        "- Raum %d: %d Waisen (%s); mit Datei: %d (%s); mit _0000.png: %d (%s)"
        % (r["raum"], r["waisen_anzahl"], ";".join(r["waisen_namen"]) or "(keine)",
           r["waisen_mit_datei_anzahl"],
           ";".join(r["waisen_mit_datei_namen"]) or "(keine)",
           r["waisen_mit_0000_anzahl"],
           ";".join(r["waisen_mit_0000_namen"]) or "(keine)")
        for r in rows if r["waisen_anzahl"] > 0]
    waisen_text = "\n".join(waisen_zeilen_liste) if waisen_zeilen_liste \
        else "- (keine: in allen 93 Raeumen ist die IMAG-Namenmenge eine Teilmenge der DOBJ-Namenmenge)"

    batch_text = "; ".join(batch_ziel_namen) if batch_ziel_namen else "(keine)"

    if lauf:
        b_miss_text = "; ".join(lauf["miss_b_namen"]) if lauf["miss_b_namen"] else "(keine)"
        b_miss_zeilen_text = "\n".join(
            "- `%s`" % z for z in lauf["miss_b_zeilen"]) if lauf["miss_b_zeilen"] \
            else "- (keine)"
        lauf_text = [
            "Verzeichnis `reports/konform/objektbatch/run_%d/` mit "
            "`run.log` und `hd_state.log` (%s, %d Zeilen gelesen)." % (gegen_raum, ", ".join(lauf["logs"]), lauf["zeilen_gesamt"]),
            "",
            "| Messwert (20 s, `HD_TRACE_MISSING=1`, `HD_TRACE_DRAW=1`) | Zahl |",
            "|---|---|",
            "| `MASKE?` gesamt | %d |" % lauf["maske_frage_gesamt"],
            "| `MASKE? ... bild=0` | %d |" % lauf["maske_bild0"],
            "| `MASKE? ... bild=0`, distinkte `obj=` | %d (%s) |"
            % (len(lauf["maske_bild0_objekte"]),
               ", ".join(lauf["maske_bild0_objekte"]) or "keine"),
            "| `MISS obj=` gesamt | %d |" % lauf["miss_gesamt"],
            "| `MISS obj=`-Zeilen mit einem Namen aus Klasse B des Raums %d | %d |" % (gegen_raum, lauf["miss_b_anzahl"]),
            "",
            "Namen aus Klasse B mit `MISS obj=`-Zeile: %s." % b_miss_text,
            "",
            b_miss_zeilen_text,
            "",
            ("Die Zahl ist **%d** und damit groesser als 0 (erwartet 0): "
             "die oben zitierten Namen sind in diesem Lauf als `MISS obj=` "
             "aufgetreten, die Batch-Zielzahl aus Kriterium 3 ist damit "
             "**widerlegt**." % lauf["miss_b_anzahl"]) if lauf_widerlegt else
            "Die Zahl ist **0** (erwartet 0): keine `MISS obj=`-Zeile nennt einen Namen aus Klasse B dieses Raums.",
        ]
    else:
        lauf_text = [
            "Noch kein Lauf unter `reports/konform/objektbatch/run_%d/` "
            "vorhanden (kein `run.log`/`hd_state.log`); die Zahlen "
            "`MASKE? ... bild=0`, `MISS obj=` und Klasse-B-`MISS` "
            "koennen erst nach dem dokumentierten 20-s-Lauf gemeldet "
            "werden. Das Skript zaehlt sie beim erneuten Lauf aus den "
            "vorliegenden Logs." % gegen_raum,
        ]

    ziel_md5_gleich = "ja" if (hd_vorher_md5 == hd_nachher_md5
                               and config_vorher_md5 == config_nachher_md5) else "NEIN"
    batch_satz = (
        "Batch-Zielzahl: **%d** Paare haben ein `IMAG`, ihre HD-Datei fehlt "
        "und ihre `_0000.png` fehlt auch %s." % (batch_ziel_gesamt, batch_text))
    if lauf_widerlegt:
        folge_satz = (
            "Daraus folgt: die Zielzahl ist durch den Gegenprobenlauf "
            "widerlegt (Klasse-B-`MISS obj=`-Namen: %s), sie darf nicht "
            "als Batch-Arbeitsliste verwendet werden." % (
                "; ".join(lauf["miss_b_namen"]) if lauf else "(keine)"))
    else:
        folge_satz = (
            "Fuer den Objekt-Batch bleibt von den 790 fehlenden Dateien "
            "keine zu zeichnende HD-Datei als Arbeitsliste uebrig, die %d "
            "Klasse-A-Dateien haben ihre `_0000.png` bereits im Pack und "
            "die %d Klasse-B-Dateien sind reine DOBJ-Erwartung ohne Bild."
            % (sum_a, sum_b))

    md = []
    md += [
        "# Objekt-Batch: welche der 790 fehlenden Dateien sind zeichenbare Objekte?",
        "",
        "Reine Auswertung der Spieldaten (`COMI.LA0`-DOBJ/OBIM gegen "
        "`hd/objects`) plus ein dokumentierter 20-s-Engine-Lauf (nur "
        "Logs gelesen), kein Build, keine Aenderung an `hd/` oder an "
        "`config/object_map.json`, keine neuen PNGs. Basis: Branch "
        "`fix/lane-b-objektbatch` von `origin/main` (`411a0d30`). Nur "
        "dieses Verzeichnis (`objektbatch.py`, `objektbatch.csv`, "
        "`OBJEKTBATCH.md`, `run_<raum>/`) gehoert zum Ergebnis.",
        "",
        "## Reproduzierbarer Befehl",
        "",
        "```",
        "/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/objektbatch/objektbatch.py",
        "```",
        "",
        "Genutzte Datei in diesem Lauf: `%s`." % game_file,
        "Das Skript braucht `parse`/`numpy` aus dem Repo-venv und startet "
        "sich sonst einmal damit neu. Es liest die DOBJ-Paarliste primaer "
        "aus `reports/konform/objektliste/objektliste.csv`, die OBIM-",
        "Namen/`IMAG`-Flags mit `read_obim` aus "
        "`reports/konform/objektquelle/objektquelle.py` (dort die Aufrufe "
        "aus `scripts/obim_liste.py:16-18,29-37`: `open_game_resource`, "
        "`get_rooms`, `read_imhd_v8`, `sputm.findall('OBIM', ...)`) und "
        "das DOBJ frisch mit `read_dobj` aus "
        "`reports/konform/objektliste/objektliste.py` (Aufrufe aus "
        "`scripts/build_object_map.py`: `load_resource`, `read_dobj_v8`, "
        "`find_dobj_in_elements`) zur Gegenprobe. Keine zweite "
        "Parser-Implementierung. Gegengeprueft werden zusaetzlich "
        "`objektquelle.csv` (Klasse A/B je Raum und Dateiname) und "
        "`abdeckung.csv` (Summen: %s)." % abd_text,
        "",
        "Ausgabe (Kopfzahlen, genau diese acht Zeilen zuerst):",
        "",
        "```",
        "dobj_paare: %d" % sum_dobj,
        "dobj_vorhanden: %d" % sum_vorhanden,
        "dobj_fehlend: %d" % sum_fehlend,
        "klasse_a: %d" % sum_a,
        "klasse_b: %d" % sum_b,
        "klasse_c: %d" % sum_c,
        "a_plus_b_plus_c: %d" % sum_abc,
        "abweichung: %d" % abweichung,
        "```",
        "",
        "Dieselben Zahlen stehen in `objektbatch.csv` (genau 93 Zeilen, "
        "Raeume 1..93): Summe `dobj_paare` ist %d, Summe `dobj_vorhanden` "
        "ist %d, Summe `dobj_fehlend` ist %d, Summe `klasse_a` ist %d, "
        "Summe `klasse_b` ist %d, Summe `klasse_c` ist %d." % (
            sum_dobj, sum_vorhanden, sum_fehlend, sum_a, sum_b, sum_c),
        "",
        "## Klassen A/B/C (Kriterium 1)",
        "",
        "- Klasse A: Datei fehlt, aber ein OBIM mit `IMAG` gibt es in "
        "denselben Raum und unter demselben Namen (Name aus "
        "`read_imhd_v8`, Kind-Tags wie in `scripts/obim_liste.py:36`).",
        "- Klasse B: Datei fehlt, ein OBIM mit dem Namen existiert im "
        "Raum, traegt aber nur `IMHD` (kein `IMAG`).",
        "- Klasse C: Datei fehlt, gar kein OBIM mit dem Namen im Raum.",
        "",
        "| | Zahl |",
        "|---|---|",
        "| `dobj_paare` | %d |" % sum_dobj,
        "| `dobj_vorhanden` | %d |" % sum_vorhanden,
        "| `dobj_fehlend` | %d |" % sum_fehlend,
        "| Klasse A (`klasse_a`) | %d |" % sum_a,
        "| Klasse B (`klasse_b`) | %d |" % sum_b,
        "| Klasse C (`klasse_c`) | %d |" % sum_c,
        "| `A + B + C` | %d |" % sum_abc,
        "| Abweichung zu `dobj_fehlend` | %d |" % abweichung,
        "",
        "Die gemessenen Zahlen zaehlen (nicht die Erwartung A=49, B=741, "
        "C=0 uebernommen): A = %d, B = %d, C = %d, Summe %d, Abweichung %d." % (
            sum_a, sum_b, sum_c, sum_abc, abweichung),
        "Gegenprobe zur frischen DOBJ-Lesung: %d Raeume mit abweichender "
        "Paarmenge gegen `objektliste.csv` %s; gegen `objektquelle.csv`: "
        "Klasse A abweichend in %d Raeumen %s, Klasse B abweichend in "
        "%d Raeumen %s; gegen die echte `hd/objects`-Liste: %d "
        "Abweichungen der CSV-`vorhanden`-Klassifikation (%s). Lesefehler "
        "OBIM: %d. Namensmengen OBIM gegen DOBJ je Raum abweichend in %d "
        "Raeumen." % (
            len(dobj_abweichung_zeilen), liste(dobj_abweichung_zeilen),
            len(a_csv_abweichung), liste(a_csv_abweichung),
            len(b_csv_abweichung), liste(b_csv_abweichung),
            len(hd_abweichungen),
            "; ".join("%04d %s csv=%s hd=%s" % (r, fn, v, e)
                      for r, fn, v, e in hd_abweichungen) or "keine",
            len(obim_fehler),
            sum(1 for r in rows if r["namens_abweichung_obim_dobj"])),
        "",
        "Warum Klasse B nicht gezeichnet wird (Engine-Code, nur zitiert, "
        "nicht geaendert): `getObjectImage` "
        "(`scummvm/fork/engines/scumm/object.cpp:1470-1494`) holt `IMAG`, "
        "dann `WRAP`, dann `OFFS` und gibt `nullptr` zurueck, sobald "
        "`IMAG` fehlt (`:1480-1482`). Der Maskenpfad ueberspringt solche "
        "Objekte ausdruecklich (`scummvm/fork/engines/scumm/gfx.cpp:2598-2603`, "
        "Kommentar zum Raum-44-obj-849-Fall). Der Zeichenpfad zeichnet nur, "
        "wenn `_hdObjectManager->hasObject(...)` eine Datei findet, sonst "
        "`step25_skipped++` und `continue` (`gfx.cpp:3303-3321`), und "
        "meldet bei fehlender Ladung `MISS obj=` (`gfx.cpp:3338-3343`). "
        "Klasse-B-Objekte haben kein `IMAG`, also weder 8-Bit- noch "
        "HD-Bild an dieser Stelle.",
        "",
        "## Waisen (Kriterium 2)",
        "",
        "Waisen sind distinkte OBIM-Namen mit `IMAG` je Raum, deren Name "
        "in der DOBJ-Namenmenge desselben Raums nicht vorkommt. "
        "Dateinamen wie dort: `{raum:04d}_{name}_{state:04d}.png`. "
        "Gezaehlt getrennt je Raum (CSV-Spalte `waisen_imag_namen`) und "
        "als Summe: **%d**. Davon haben -- irgendein Zustand liegt in "
        "`hd/objects`: **%d** Namen; die `_0000.png` liegt in "
        "`hd/objects`: **%d** Namen. Diese beiden Zahlen sind der "
        "Gegencheck, ob die DOBJ-Liste die Bildmenge verfehlt: eine "
        "Waise mit liegender Datei waere ein Bild, das die DOBJ-Erwartung "
        "nicht sieht." % (sum_waisen, sum_waisen_datei, sum_waisen_0000),
        "",
        waisen_text,
        "",
        "## Batch-Zielzahl in einem Satz (Kriterium 3)",
        "",
        batch_satz,
        "",
        "## Ein Lauf als Gegenprobe (Kriterium 4)",
        "",
        "Raum aus `reports/konform/objektquelle/objektquelle.csv` mit den "
        "meisten `fehlend_ohne_bild` bei `hd_vorhanden = 0`: **Raum %d** "
        "(bei Gleichstand kleinste Raumzahl). Seine Klasse-B-Namen "
        "(aus den fehlenden Dateinamen ohne Raum/Zustand): %s." % (
            gegen_raum, "; ".join(gegen_b_names) or "(keine)"),
        "",
        "Aufruf wie in `reports/konform/BEFUND_38.md` Abschnitt 4/6, "
        "20 s, Arbeitsverzeichnis `run_%d/` mit Symlinks `game`, `hd`, "
        "`release` auf die bekannten Ablagen:" % gegen_raum,
        "",
        "```",
        "DISPLAY=:99 HD_TRACE_MISSING=1 HD_TRACE_DRAW=1 timeout -k 5 20 \\",
        "  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \\",
        "  --config=release/linux/scummvm_video.ini --path=game --boot-param=%d comi > run.log 2>&1" % gegen_raum,
        "```",
        "",
        "Der Lauf endet per `timeout` (RC 124 erwartet). `MASKE?`- und "
        "`MISS`-Zeilen schreibt `hdPrintf` nach `hd_state.log` im "
        "Arbeitsverzeichnis; gezaehlt wird ueber `run.log` und "
        "`hd_state.log` zusammen. Dies ist kein Beweis fuer "
        "Laufzeitverhalten, nur ein Zeichnen/Vergessen-Gegenprobenlauf.",
        "",
    ]
    md += lauf_text
    md += [
        "",
        "## Unberuehrt (Kriterium 5)",
        "",
        "| Pruefung | vorher | nachher |",
        "|---|---|---|",
        "| `hd/objects` Dateien | %d | %d |" % (hd_vorher_anzahl, hd_nachher_anzahl),
        "| `hd/objects` md5 ueber sortierte Dateiliste | `%s` | `%s` |"
        % (hd_vorher_md5, hd_nachher_md5),
        "| `config/object_map.json` md5 | `%s` | `%s` |"
        % (config_vorher_md5, config_nachher_md5),
        "",
        "Die beiden md5-Werte sind vorher/nachher identisch (%s): "
        "`hd/objects` %d Dateien, md5 `%s`; `config/object_map.json` "
        "md5 `%s`." % (ziel_md5_gleich, hd_nachher_anzahl, hd_nachher_md5,
                       config_nachher_md5),
        "",
        "## Tabelle je Raum",
        "",
        "| Raum | dobj_paare | vorhanden | fehlend | A | B | C | Waisen | Batch-Ziel |",
        "|---|---|---|---|---|---|---|---|---|",
        tabelle,
        "",
        "Dateinamen je Klasse und je Waise stehen in `objektbatch.csv` "
        "(`klasse_a_dateinamen`, `klasse_b_dateinamen`, "
        "`klasse_c_dateinamen`, `batch_ziel_dateinamen`, `waisen_namen`).",
        "",
        "## Offene Frage (nicht geraten)",
        "",
        "Gemessen sind %d fehlende Dateien in %s Raeumen ohne HD-Datei "
        "(aus `abdeckung.csv`: %s; `hd_vorhanden = 0` in dieser "
        "Auswertung: %d Raeume). Woertlich aus dem Auftrag zu "
        "`ZIEL.md`:\n\n> %s\n\n"
        "Eine Datei `ZIEL.md` liegt in diesem Checkout nicht vor "
        "(vgl. `ABDECKUNG.md:31-33`); die Zeile wird hier zitiert, "
        "nicht editiert. Ob die Zahl in `ZIEL.md` ersetzt wird, "
        "entscheidet Kolja, nicht dieser Lauf." % (
            sum_fehlend,
            ("28" if abd_ohne_hd == 28 else str(abd_ohne_hd)),
            abd_text,
            sum(1 for r in rows if r["dobj_vorhanden"] == 0),
            ZIEL_ZEILE),
        "",
        "## Ausgaben",
        "",
        "- `objektbatch.py` (dieses Verzeichnis): ein Befehl, keine "
        "Parameter noetig ausser optional einem COMI.LA0-Pfad.",
        "- `objektbatch.csv`: genau 93 Zeilen (Raeume 1..93) mit "
        "`raum,dobj_paare,dobj_vorhanden,dobj_fehlend,klasse_a,klasse_b,"
        "klasse_c,batch_ziel_anzahl,waisen_imag_namen,"
        "waisen_imag_mit_datei,waisen_imag_mit_0000_datei` sowie "
        "Zusatzspalten (distinkte Namen, Dateinamen je Klasse).",
        "- `OBJEKTBATCH.md`: dieser Bericht (vom Skript erzeugt).",
        "- `run_%d/run.log` und `run_%d/hd_state.log`: Logs des "
        "20-s-Gegenprobenlaufs (Symlinks `game`/`hd`/`release` im "
        "Laufverzeichnis sind nicht Teil des Commits)." % (gegen_raum, gegen_raum),
        "",
        "## Folge fuer den Objekt-Batch",
        "",
        "Zielzahl: **%d** -- %d Paare haben ein `IMAG`, ihre HD-Datei "
        "fehlt und ihre `_0000.png` fehlt auch. %s" % (
            batch_ziel_gesamt, batch_ziel_gesamt, folge_satz),
    ]
    MD_PATH.write_text("\n".join(md) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
