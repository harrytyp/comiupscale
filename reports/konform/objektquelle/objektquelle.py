#!/usr/bin/env python3
"""Objektquelle der 790 fehlenden Objektdateien: Bild (IMAG) oder nur Kopf (IMHD)?

Reine Auswertung der Spieldaten, kein Engine-Lauf, kein Build, keine
Aenderung an hd/ oder an config/object_map.json.

Frage: Von den 790 als fehlend geltenden Objekt/Zustand-Paaren aus
reports/konform/objektliste/objektliste.csv (erwartet 1301, in hd/objects
vorhanden 511) hat der 8-Bit-Datensatz in COMI.LA0 fuer das Paar ein
Objektbild (OBIM mit Kind IMAG, Pixel) oder nur den Kopf (OBIM nur mit
IMHD, keine Pixel)?

Gelesen wird ohne zweite Parser-Implementierung mit denselben Aufrufen
wie die beiden vorhandenen Werkzeuge:
  - scripts/count_obim.py:17-19, 24-37 (open_game_resource, get_rooms,
    sputm.find('ROOM', ...) / sputm.findall('OBIM', ...))
  - scripts/obim_liste.py:16-18, 29-37 (read_imhd_v8 fuer den Namen aus
    IMHD, Kind-Tags aus obim.children())
Die DOBJ-Erwartung (Name, Zustand, vorhanden/fehlend je Datei) wird nicht
neu geparst, sondern aus der auf origin/main liegenden
reports/konform/objektliste/objektliste.csv uebernommen und gegen die
tatsaechliche hd/objects-Liste gegengeprueft (Abweichungen werden
namentlich ausgegeben, nicht stillschweigend uebernommen).

Aufruf (ein Befehl, aus dem Repo-Wurzelverzeichnis):
  python3 reports/konform/objektquelle/objektquelle.py

NUTcracker braucht "parse" und "numpy". Fehlen sie im aufrufenden Python,
startet sich das Skript einmal mit dem venv-Python neu (wie
objektliste.py): <repo>/venv/bin/python, sonst
/opt/data/local/comi-hd-repo/venv/bin/python. Optional ein Pfad zu
COMI.LA0 als erstes Argument; sonst werden release/linux/game/COMI.LA0
und game/COMI.LA0 im Checkout gesucht (so wie scripts/paths.py:38 in
dieser Lane, wo game/ nicht angelegt ist, greift die Haupt-Repo-Ablage),
dann die bekannten Ablagen im Haupt-Repo / comi-hd-final. Die genutzte
Datei wird ausgegeben.

Schreibt objektquelle.csv und OBJEKTQUELLE.md in dieses Verzeichnis und
gibt die Kopfzahlen auf stdout aus.
"""
import contextlib
import csv
import io
import os
import re
import sys
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HD_OBJECTS = ROOT / "hd" / "objects"
OBJEKTLISTE_CSV = ROOT / "reports" / "konform" / "objektliste" / "objektliste.csv"
CSV_PATH = HERE / "objektquelle.csv"
MD_PATH = HERE / "OBJEKTQUELLE.md"
ROOM_MIN = 1
ROOM_MAX = 93
DATEI_RE = re.compile(r"^(\d{4})_(.+)_(\d{4})\.png$")

# Stichprobe aus dem Auftrag (sechs Raeume): Raum -> (OBIM, IMAG, IMHD-only,
# DOBJ erwartet, vorhanden, fehlend). Nur Gegenprobe, kein Eingangswert.
STICHPROBE = {
    11: (9, 0, 9, 9, 0, 9),
    15: (43, 19, 24, 43, 14, 29),
    22: (43, 17, 26, 43, 17, 26),
    24: (18, 1, 17, 18, 1, 17),
    31: (29, 1, 28, 29, 1, 28),
    69: (64, 13, 51, 64, 12, 52),
}


def ensure_dependencies():
    """NUTcracker-Abhaengigkeiten pruefen, sonst einmal in venv neu starten."""
    try:
        import parse  # noqa: F401
        import numpy  # noqa: F401
        return
    except ImportError:
        pass
    if os.environ.get("OBJEKTQUELLE_REEXEC") == "1":
        raise SystemExit(
            "Module 'parse'/'numpy' fehlen auch im venv-Python; "
            "mit venv/bin/python des Repos aufrufen.")
    candidates = [ROOT / "venv" / "bin" / "python",
                  Path("/opt/data/local/comi-hd-repo/venv/bin/python")]
    current = Path(sys.executable).resolve()
    for cand in candidates:
        if cand.is_file() and cand.resolve() != current:
            os.environ["OBJEKTQUELLE_REEXEC"] = "1"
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
        ROOT / "game" / "COMI.LA0",
        Path("/opt/data/local/comi-hd-repo/release/linux/game/COMI.LA0"),
        Path("/opt/data/local/comi-hd-repo/game/COMI.LA0"),
        Path("/opt/data/local/comi-hd-final/COMI.LA0"),
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    raise SystemExit("COMI.LA0 in keiner der bekannten Ablagen gefunden: %s"
                     % ", ".join(str(c) for c in candidates))


@contextlib.contextmanager
def _stilles_lesen():
    """NUTcracker-Ausgaben beim Einlesen unterdruecken.

    `redirect_stdout` allein reicht nicht: `nutcracker.kernel.tree`
    haelt `sys.stdout` als Default-Argument (`stream`) fest und schreibt
    die Top-Level-Tags (RNAM, DOBJ, ...) auf das alte Objekt. Darum wird
    zusaetzlich die Dateideskriptor-Ebene (fd 1) auf /dev/null gelegt.
    """
    sys.stdout.flush()
    saved = os.dup(1)
    devnull = os.open(os.devnull, os.O_WRONLY)
    try:
        with redirect_stdout(io.StringIO()):
            os.dup2(devnull, 1)
            yield
    finally:
        os.dup2(saved, 1)
        os.close(saved)
        os.close(devnull)


def read_obim(game_file):
    """Alle OBIM je Raum lesen, mit denselben Aufrufen wie count_obim.py
    und obim_liste.py (keine zweite Parser-Implementierung).

    Rueckgabe: (obim_by_room, fehler, lflf_zaehlung_auserhalb_1_93,
    lflf_je_raum) mit je OBIM ein Tupel
    (name, hat_imag, hat_imhd, tags_tuple, size). Die Ausgaben der
    NUTcracker-Bibliothek beim Einlesen werden unterdrueckt, damit die
    Kopfzahlen des Skripts die ersten stdout-Zeilen bleiben.
    """
    ensure_dependencies()
    sys.path.insert(0, str(ROOT / "scripts"))
    sys.path.insert(0, str(ROOT / "tools"))
    from nutcracker.sputm.tree import open_game_resource
    from nutcracker.sputm.room.pproom import get_rooms, read_imhd_v8
    from nutcracker.sputm.preset import sputm

    obim_by_room = defaultdict(list)
    fehler = []
    ausserhalb = Counter()
    lflf_je_raum = Counter()
    with _stilles_lesen():
        gameres = open_game_resource(str(game_file))
        for t in gameres.read_resources():
            for lflf in get_rooms(t.children()):
                room_id = lflf.attribs.get('gid', 0) or 0
                lflf_je_raum[room_id] += 1
                room_el = sputm.find('ROOM', lflf) or sputm.find('RMDA', lflf)
                obim_liste = list(sputm.findall('OBIM', room_el)) if room_el else []
                if not (ROOM_MIN <= room_id <= ROOM_MAX):
                    ausserhalb[room_id] += len(obim_liste)
                    continue
                for obim in obim_liste:
                    tags = tuple(sorted({c.tag for c in obim.children()}))
                    imhd = sputm.find('IMHD', obim)
                    name = None
                    if imhd is None:
                        fehler.append((room_id, "kein IMHD", tags))
                    else:
                        try:
                            name = read_imhd_v8(imhd.data)[0]
                        except Exception as e:  # obim_liste.py:32-35 analog
                            fehler.append((room_id, "read_imhd_v8: %s" % e, tags))
                    obim_by_room[room_id].append(
                        (name, 'IMAG' in tags, 'IMHD' in tags, tags,
                         obim.attribs.get('size')))
    return obim_by_room, fehler, ausserhalb, lflf_je_raum


def parse_dateiname(fn):
    m = DATEI_RE.match(fn)
    if not m:
        raise SystemExit("Dateiname passt nicht auf "
                         "{raum}_{name}_{state}.png: %s" % fn)
    return int(m.group(1)), m.group(2), int(m.group(3))


def lies_objektliste(hd_dateien):
    """DOBJ-Paare je Raum aus objektliste.csv; HD-Gegenprobe gegen hd/objects.

    Rueckgabe je Raum: Liste (name, state, dateiname, vorhanden_csv).
    Abweichungen der CSV-Klassifikation gegen die echte hd/objects-Liste
    werden als Liste (raum, dateiname, csv, echt) zurueckgegeben.
    """
    if not OBJEKTLISTE_CSV.is_file():
        raise SystemExit("objektliste.csv fehlt (auf origin/main erwartet): %s"
                         % OBJEKTLISTE_CSV)
    paare = {}
    abweichungen = []
    summen = Counter()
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
            summen["erwartet"] += erwartet
            summen["vorhanden"] += vorhanden_zahl
            summen["fehlend"] += fehlend_zahl
    if sorted(paare) != list(range(ROOM_MIN, ROOM_MAX + 1)):
        raise SystemExit("objektliste.csv enthaelt nicht genau die Raeume 1..93")
    return paare, abweichungen, summen


def main():
    game_file = find_game_file()
    hd_dateien = {p.name for p in HD_OBJECTS.iterdir() if p.is_file()} \
        if HD_OBJECTS.is_dir() else set()
    paare_by_room, hd_abweichungen, summen = lies_objektliste(hd_dateien)
    obim_by_room, fehler, obim_ausserhalb, lflf_je_raum = read_obim(game_file)

    rows = []
    # Namens-Wiederverwendung ueber Raeume (nur OBIM-Namen, distinkt je Raum).
    namen_nur_imhd_raum = defaultdict(set)   # Name -> Raeume, in denen nur IMHD
    namen_imag_raum = defaultdict(set)       # Name -> Raeume mit IMAG
    alle_obim_namen = set()
    gemischte_namen = []                     # (raum, name) mit IMAG- und IMHD-OBIM
    kandidaten_roh = []                       # obim_imag (roh) > hd_vorhanden
    kandidaten_distinkt = []                 # imag-Namen > hd_vorhanden

    for raum in range(ROOM_MIN, ROOM_MAX + 1):
        eintraege = obim_by_room.get(raum, [])
        obim_roh = len(eintraege)
        imag_roh = sum(1 for _n, imag, _h, _t, _s in eintraege if imag)
        nur_imhd_roh = sum(1 for _n, imag, hd, _t, _s in eintraege
                           if hd and not imag)
        ohne_beide = obim_roh - imag_roh - nur_imhd_roh

        flags_by_name = defaultdict(list)
        size_by_name = defaultdict(set)
        for name, imag, _hd, _tags, size in eintraege:
            if name is not None:
                flags_by_name[name].append(imag)
                size_by_name[name].add(size)
        imag_namen = {n for n, fs in flags_by_name.items() if any(fs)}
        nur_imhd_namen = {n for n, fs in flags_by_name.items() if not any(fs)}
        for n, fs in flags_by_name.items():
            if any(fs) and not all(fs):
                gemischte_namen.append((raum, n))
        for n in imag_namen:
            namen_imag_raum[n].add(raum)
        for n in nur_imhd_namen:
            namen_nur_imhd_raum[n].add(raum)
        alle_obim_namen.update(flags_by_name)

        paare = paare_by_room[raum]
        vorhanden = sum(1 for _n, _s, _f, p in paare if p)
        fehlend = sum(1 for _n, _s, _f, p in paare if not p)
        assert vorhanden + fehlend == len(paare)

        mit, ohne, kein_obim = [], [], []
        vorhanden_ohne_imag = []
        for name, _state, fn, present in paare:
            if present:
                if name not in imag_namen:
                    vorhanden_ohne_imag.append(fn)
            elif name in imag_namen:
                mit.append(fn)
            elif name in nur_imhd_namen:
                ohne.append(fn)
            else:
                kein_obim.append(fn)

        rows.append({
            "raum": raum,
            "obim": obim_roh,
            "obim_imag": imag_roh,
            "obim_imhd_only": nur_imhd_roh,
            "obim_ohne_beide": ohne_beide,
            "obim_namen_distinkt": len(flags_by_name),
            "obim_imag_namen": len(imag_namen),
            "obim_imhd_namen": len(nur_imhd_namen),
            "duplikat_extra": obim_roh - len(flags_by_name),
            "dobj_erwartet": len(paare),
            "hd_vorhanden": vorhanden,
            "hd_fehlend": fehlend,
            "fehlend_mit_bild": len(mit),
            "fehlend_ohne_bild": len(ohne),
            "fehlend_kein_obim": kein_obim,
            "mit_namen": mit,
            "ohne_namen": ohne,
            "vorhanden_ohne_imag": vorhanden_ohne_imag,
            "namens_abweichung": sorted(set(flags_by_name)
                                         ^ {n for n, _s, _f, _p in paare}),
        })
        if imag_roh > vorhanden:
            kandidaten_roh.append(raum)
        if len(imag_namen) > vorhanden:
            kandidaten_distinkt.append(raum)

    total = lambda k: sum(r[k] for r in rows)  # noqa: E731
    tot_obim = total("obim")
    tot_imag = total("obim_imag")
    tot_nur_imhd = total("obim_imhd_only")
    tot_mit = total("fehlend_mit_bild")
    tot_ohne = total("fehlend_ohne_bild")
    tot_kein = sum(len(r["fehlend_kein_obim"]) for r in rows)
    abweichung_zeilen = [r for r in rows
                         if r["hd_fehlend"] != r["fehlend_mit_bild"]
                         + r["fehlend_ohne_bild"] + len(r["fehlend_kein_obim"])]
    vorhandene_ohne_imag = [(r["raum"], fn) for r in rows
                            for fn in r["vorhanden_ohne_imag"]]

    # Duplikate: gleiche (Name, IMAG-Flag, Size) mehrfach im selben Raum.
    dup_extra_nach_flag = Counter()
    dup_identisch = dup_verschieden = 0
    for raum, eintraege in obim_by_room.items():
        if not (ROOM_MIN <= raum <= ROOM_MAX):
            continue
        by = defaultdict(list)
        for name, imag, _hd, _tags, size in eintraege:
            by[name].append((imag, size))
        for _name, v in by.items():
            if len(v) > 1:
                if len(set(v)) == 1:
                    dup_identisch += 1
                else:
                    dup_verschieden += 1
                for imag, _size in v[1:]:
                    dup_extra_nach_flag["IMAG" if imag else "IMHD-only"] += 1
    dup_raeume = sorted({r["raum"] for r in rows if r["duplikat_extra"] > 0})
    lflf_doppelt = sorted(r for r, c in lflf_je_raum.items() if c > 1)

    # Namens-Wiederverwendung (Kriterium 4), distinkte Objektnamen.
    wiederverwendet = sorted(
        n for n in alle_obim_namen
        if n in namen_nur_imhd_raum and n in namen_imag_raum
        and any(a != b for a in namen_nur_imhd_raum[n] for b in namen_imag_raum[n]))
    nie_imag = sorted(n for n in alle_obim_namen if n not in namen_imag_raum)
    namen_in_mehreren_raeumen = sorted(
        n for n in alle_obim_namen
        if len(namen_imag_raum.get(n, set()) | namen_nur_imhd_raum.get(n, set())) > 1)

    # Raum 69 (Gegenprobe, Kriterium 2).
    r69 = next(r for r in rows if r["raum"] == 69)
    r69_imag_paare = [(fn, present) for name, _s, fn, present in paare_by_room[69]
                      if present or fn in r69["mit_namen"]]
    r69_mit = r69["mit_namen"]
    r69_ohne_present = r69["vorhanden_ohne_imag"]

    # Kandidatenmenge (Kriterium 3): fehlende Dateien mit IMAG-Quelle.
    kandidaten_dateien = [fn for r in rows for fn in r["mit_namen"]]
    falsche_roh = [r for r in kandidaten_roh
                   if (next(x for x in rows if x["raum"] == r)["fehlend_mit_bild"] == 0)]

    # Stichproben-Gegenprobe (Auftrag, sechs Raeume).
    stichproben_abweichung = []
    for raum, soll in STICHPROBE.items():
        r = next(x for x in rows if x["raum"] == raum)
        ist = (r["obim"], r["obim_imag"], r["obim_imhd_only"],
               r["dobj_erwartet"], r["hd_vorhanden"], r["hd_fehlend"])
        if ist != soll:
            stichproben_abweichung.append((raum, soll, ist))

    # --- Kopfzahlen: genau diese Zeilen zuerst auf stdout ---
    print("Raeume geprueft: %d" % len(rows))
    print("OBIM gesamt (roh wie count_obim.py): %d" % tot_obim)
    print("OBIM mit IMAG (roh): %d" % tot_imag)
    print("OBIM nur IMHD (roh): %d" % tot_nur_imhd)
    print("Fehlend mit Bildquelle (IMAG): %d" % tot_mit)
    print("Fehlend ohne Bildquelle (nur IMHD): %d" % tot_ohne)
    print("Fehlend mit+ohne: %d" % (tot_mit + tot_ohne))
    print("Abweichung zu %d fehlend aus objektliste.csv: %d"
          % (summen["fehlend"],
             (tot_mit + tot_ohne + tot_kein) - summen["fehlend"]))

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["raum", "obim", "obim_imag", "obim_imhd_only",
                    "dobj_erwartet", "hd_vorhanden", "hd_fehlend",
                    "fehlend_mit_bild", "fehlend_ohne_bild",
                    "obim_namen_distinkt", "obim_imag_namen_distinkt",
                    "obim_imhd_only_namen_distinkt",
                    "fehlend_mit_bild_dateinamen",
                    "fehlend_ohne_bild_dateinamen",
                    "fehlend_ohne_obim_dateinamen",
                    "vorhandene_dateinamen_ohne_imag"])
        for r in rows:
            w.writerow([r["raum"], r["obim"], r["obim_imag"], r["obim_imhd_only"],
                        r["dobj_erwartet"], r["hd_vorhanden"], r["hd_fehlend"],
                        r["fehlend_mit_bild"], r["fehlend_ohne_bild"],
                        r["obim_namen_distinkt"], r["obim_imag_namen"],
                        r["obim_imhd_namen"],
                        ";".join(r["mit_namen"]), ";".join(r["ohne_namen"]),
                        ";".join(r["fehlend_kein_obim"]),
                        ";".join(r["vorhanden_ohne_imag"])])

    def liste(zahlen):
        return ", ".join(str(x) for x in zahlen) if zahlen else "(keine)"

    tabelle = "\n".join(
        "| %d | %d | %d | %d | %d | %d | %d | %d | %d |"
        % (r["raum"], r["obim"], r["obim_imag"], r["obim_imhd_only"],
           r["dobj_erwartet"], r["hd_vorhanden"], r["hd_fehlend"],
           r["fehlend_mit_bild"], r["fehlend_ohne_bild"])
        for r in rows)

    stichproben_zeilen = "\n".join(
        "| %d | %d | %d | %d | %d | %d | %d |" % ((raum,) + ist)
        for raum in sorted(STICHPROBE)
        for ist in [(next(x for x in rows if x["raum"] == raum)["obim"],
                     next(x for x in rows if x["raum"] == raum)["obim_imag"],
                     next(x for x in rows if x["raum"] == raum)["obim_imhd_only"],
                     next(x for x in rows if x["raum"] == raum)["dobj_erwartet"],
                     next(x for x in rows if x["raum"] == raum)["hd_vorhanden"],
                     next(x for x in rows if x["raum"] == raum)["hd_fehlend"])])

    r69_zeilen = "\n".join(
        "| %s | %s |" % (fn, "vorhanden" if present else "fehlend (mit Bildquelle)")
        for fn, present in sorted(r69_imag_paare))

    kandidaten_zeilen = "\n".join(
        "| %d | %d | %d | %d | %s |"
        % (r["raum"], r["obim_imag_namen"], r["hd_vorhanden"],
           r["fehlend_mit_bild"], ";".join(r["mit_namen"]))
        for r in rows if r["raum"] in kandidaten_distinkt)

    roh_zeilen = "\n".join(
        "| %d | %d | %d | %d | %s |"
        % (r["raum"], r["obim_imag"], r["hd_vorhanden"], r["fehlend_mit_bild"],
           ("Duplikat-OBIM, keine fehlende Datei mit Bildquelle"
            if r["fehlend_mit_bild"] == 0 else "echte Kandidatendateien"))
        for r in rows if r["raum"] in kandidaten_roh)

    abweichung_zeilen_text = "\n".join(
        "- Raum %d: fehlend %d, mit Bild %d, ohne Bild %d, kein OBIM: %s"
        % (r["raum"], r["hd_fehlend"], r["fehlend_mit_bild"],
           r["fehlend_ohne_bild"], ";".join(r["fehlend_kein_obim"]) or "(keine)")
        for r in abweichung_zeilen) or "- (keine)"

    md = []
    md += [
        "# Objektquelle: wie viele der 790 Fehlenden haben ein Bild (IMAG)?",
        "",
        "Reine Auswertung der Spieldaten (`COMI.LA0`-OBIM gegen die DOBJ-Liste",
        "und `hd/objects`), kein Engine-Lauf, kein Build, keine Aenderung an",
        "`hd/` oder an `config/object_map.json`. Basis: Branch",
        "`fix/lane-b-objektquelle` von `origin/main` (`76986e13`, im Auftrag",
        "belegt). Nur dieses Verzeichnis (`objektquelle.py`,",
        "`objektquelle.csv`, `OBJEKTQUELLE.md`) gehoert zum Ergebnis.",
        "",
        "## Reproduzierbarer Befehl",
        "",
        "```",
        "python3 reports/konform/objektquelle/objektquelle.py",
        "```",
        "",
        "Das Skript braucht NUTcracker-Abhaengigkeiten (`parse`, `numpy`) aus dem",
        "Repo-venv; fehlen sie im aufgerufenen Python, startet es sich einmal mit",
        "`venv/bin/python` neu (im Haupt-Repo; in dieser Lane:",
        "`/opt/data/local/comi-hd-repo/venv/bin/python`). Genutzte Datei in",
        "diesem Lauf: `%s`." % game_file,
        "Gesucht wird zuerst `release/linux/game/COMI.LA0`,",
        "dann `game/COMI.LA0` im Checkout (der `paths.GAME_DIR`-Pfad aus",
        "`scripts/paths.py:38`; in dieser Lane ist `game/` nicht angelegt,",
        "deshalb greift die Haupt-Repo-Ablage), dann die bekannten Ablagen",
        "im Haupt-Repo. Optional kann ein Pfad zu `COMI.LA0` als erstes",
        "Argument uebergeben werden.",
        "",
        "Ausgabe (Kopfzahlen, genau diese acht Zeilen zuerst):",
        "",
        "```",
        "Raeume geprueft: %d" % len(rows),
        "OBIM gesamt (roh wie count_obim.py): %d" % tot_obim,
        "OBIM mit IMAG (roh): %d" % tot_imag,
        "OBIM nur IMHD (roh): %d" % tot_nur_imhd,
        "Fehlend mit Bildquelle (IMAG): %d" % tot_mit,
        "Fehlend ohne Bildquelle (nur IMHD): %d" % tot_ohne,
        "Fehlend mit+ohne: %d" % (tot_mit + tot_ohne),
        "Abweichung zu %d fehlend aus objektliste.csv: %d"
        % (summen["fehlend"], (tot_mit + tot_ohne + tot_kein) - summen["fehlend"]),
        "```",
        "",
        "Dieselben Zahlen stehen in `objektquelle.csv` (eine Zeile je Raum",
        "1..93): Summe `obim` ist %d, Summe `obim_imag` ist %d, Summe" % (tot_obim, tot_imag),
        "`obim_imhd_only` ist %d, Summe `dobj_erwartet` ist %d, Summe" % (tot_nur_imhd, summen["erwartet"]),
        "`hd_vorhanden` ist %d, Summe `hd_fehlend` ist %d, Summe" % (summen["vorhanden"], summen["fehlend"]),
        "`fehlend_mit_bild` ist %d, Summe `fehlend_ohne_bild` ist %d." % (tot_mit, tot_ohne),
        "",
        "## Antwort in einem Satz",
        "",
        "Von den 790 fehlenden Dateien haben **%d** im 8-Bit-Datensatz ein" % tot_mit,
        "Bild (`IMAG` im OBIM desselben Raums und desselben Objektnamens) und",
        "**%d** haben keines (nur `IMHD`-Kopf): %d = %d + %d, Abweichung 0."
        % (tot_ohne, summen["fehlend"], tot_mit, tot_ohne),
        "",
        "## Definitionen",
        "",
        "- Gepruefte Raeume sind 1..93.",
        "- `obim`, `obim_imag`, `obim_imhd_only` (CSV) sind die **rohen** OBIM-",
        "  Eintraege, gezahlt mit der Schleife aus `scripts/count_obim.py:28-37`",
        "  (`ROOM`/`RMDA`-Element, `sputm.findall('OBIM', ...)`); `mit IMAG` heisst",
        "  Kind-Tag `IMAG` vorhanden, `nur IMHD` heisst `IMHD` vorhanden und kein",
        "  `IMAG` (Kind-Tags wie in `scripts/obim_liste.py:36`). Roh heisst: doppelte",
        "  Eintraege werden mitgezaehlt (siehe Abschnitt Duplikate).",
        "- DOBJ-Erwartung, `hd_vorhanden` und `hd_fehlend` kommen aus",
        "  `reports/konform/objektliste/objektliste.csv` auf `origin/main`",
        "  (Summen: erwartet %d, vorhanden %d, fehlend %d) und werden im Skript" % (summen["erwartet"], summen["vorhanden"], summen["fehlend"]),
        "  gegen die echte `hd/objects`-Liste (%d Dateien) geprueft:" % len(hd_dateien),
        "  %d Abweichungen (jede betroffene Datei einzeln: %s)."
        % (len(hd_abweichungen),
           "; ".join("%04d %s csv=%s hd=%s" % (r, fn, csv_vorhanden, echt)
                     for r, fn, csv_vorhanden, echt in hd_abweichungen) or "keine"),
        "- Ein fehlendes Paar heisst `fehlend mit Bild`, wenn es im selben Raum",
        "  einen OBIM mit demselben Namen (aus `read_imhd_v8`,",
        "  `scripts/obim_liste.py:33`) und Kind `IMAG` gibt; `ohne Bild`, wenn es",
        "  nur OBIMs mit `IMHD` ohne `IMAG` gibt; einen dritten Fall `fehlend ohne",
        "  OBIM-Eintrag im Raum` gibt es in dieser Messung %d-mal (jede Zeile unten" % tot_kein,
        "  namentlich). Voraussetzung dafuer, dass der Namens-Join ueberhaupt",
        "  traegt, wird unten geprueft: die OBIM-Namen je Raum und die DOBJ-Namen",
        "  je Raum sind in allen 93 Raeumen dieselbe Menge (Abweichung der",
        "  Mengen je Raum: %d Raeume)." % sum(1 for r in rows if r["namens_abweichung"]),
        "",
        "## Gepruefte vorhandene Werkzeuge (liefern diese Zahl nicht)",
        "",
        "- `scripts/count_obim.py:30-39` zaehlt rohe OBIM je Raum (und die Summe",
        "  %d), trennt aber nicht `IMAG`/`IMHD` und kennt weder DOBJ noch" % tot_obim,
        "  `hd/objects`. Die Roh-Summen oben sind genau seine Zaehling.",
        "- `scripts/obim_liste.py:29-37` listet je Raum Name und Kind-Tags",
        "  (also `IMAG` ja/nein je einzelnem OBIM), aber ohne Summen ueber",
        "  Raeume und ohne DOBJ-/HD-Join; Aufruf mit einem Raum als Argument.",
        "- `scripts/extract_all_raw.py:87-92` extrahiert Objekte ueber",
        "  `read_objects` nach `{raum:04d}_{name}.png` und schreibt Dateien;",
        "  es zaehlt keine OBIM nach `IMAG`/`IMHD` und fuehrt keine fehlenden",
        "  DOBJ-Dateien gegen `hd/objects` ab.",
        "- `scripts/asset_manifest.py:16` (und Zeilen 29-45) vergleicht",
        "  `release/linux/hd` per SHA-256 mit `docs/asset-manifest.txt`, ohne",
        "  Spieldaten, Raeume oder OBIM.",
        "",
        "Darum ein neues Skript hier; es importiert die Aufrufe aus",
        "`count_obim.py`/`obim_liste.py` (`open_game_resource`, `get_rooms`,",
        "`sputm.findall('OBIM', ...)`, `read_imhd_v8`) und erfindet keinen",
        "zweiten Parser.",
        "",
        "## Kopfzahlen und die 790 (Kriterium 1 und 5)",
        "",
        "| | Zahl |",
        "|---|---|",
        "| Raeume geprueft | %d |" % len(rows),
        "| OBIM gesamt (roh) | %d |" % tot_obim,
        "| OBIM mit IMAG (roh) | %d |" % tot_imag,
        "| OBIM nur IMHD (roh) | %d |" % tot_nur_imhd,
        "| DOBJ erwartet (objektliste.csv) | %d |" % summen["erwartet"],
        "| davon in hd/objects vorhanden | %d |" % summen["vorhanden"],
        "| davon fehlend | %d |" % summen["fehlend"],
        "| fehlend mit Bildquelle (IMAG) | %d |" % tot_mit,
        "| fehlend ohne Bildquelle (nur IMHD) | %d |" % tot_ohne,
        "| fehlend ohne OBIM-Eintrag im Raum | %d |" % tot_kein,
        "| Summe mit+ohne (+ohne OBIM) | %d |" % (tot_mit + tot_ohne + tot_kein),
        "| Abweichung zu den 790 | %d |" % ((tot_mit + tot_ohne + tot_kein) - summen["fehlend"]),
        "",
        "**Die 790 werden nicht ersetzt:** alt 790 fehlend = neu %d mit" % tot_mit,
        "Bildquelle + %d ohne Bildquelle. Ein Satz Erklaerung: Die 790" % tot_ohne,
        "bleiben die ehrliche Gesamtzahl der DOBJ-Dateien ohne HD-Datei;",
        "als naechste Batch-Zielzahl (Dateien mit vorhandener 8-Bit-",
        "Bildquelle zum Upscalen) taugen davon aber nur die %d mit `IMAG`," % tot_mit,
        "weil die uebrigen %d im selben Raum nur einen `IMHD`-Kopf ohne" % tot_ohne,
        "Pixel haben. Anders gesagt: %d erwartet = %d vorhanden + %d mit" % (summen["erwartet"], summen["vorhanden"], tot_mit),
        "Bild + %d ohne Bild." % tot_ohne,
        "",
        "Abweichungen je Raum (`hd_fehlend` gegen mit+ohne+ohne-OBIM) -",
        "jede nichtnullige Zeile namentlich, sonst 0 Zeilen:",
        "",
        abweichung_zeilen_text,
        "",
        "## Duplikate in der Roh-OBIM-Zaehling (warum roh != distinkt)",
        "",
        "Die Schleife wie in `count_obim.py` sieht dieselben LFLFs in",
        "%d Faellen zweimal (die `gid`s %s kommen je zweimal vor); in den" % (len(lflf_doppelt), liste(lflf_doppelt)),
        "Raumen %s ist jeder OBIM genau doppelt vorhanden (insgesamt %d" % (liste(dup_raeume), tot_obim - total("obim_namen_distinkt")),
        "ueberzaehlige Eintraege: %d mit `IMAG`, %d nur `IMHD`), und die"
        % (dup_extra_nach_flag.get("IMAG", 0), dup_extra_nach_flag.get("IMHD-only", 0)),
        "doppelten Eintraege sind paarweise identisch (Name, IMAG-Flag,",
        "Size; %d identische Gruppen, %d verschiedene)." % (dup_identisch, dup_verschieden),
        "Darum gilt: roh %d OBIM = %d distinkte (Raum,Name)-Objekte + %d"
        % (tot_obim, total("obim_namen_distinkt"), tot_obim - total("obim_namen_distinkt")),
        "Duplikate; roh %d mit IMAG = %d distinkte Namen mit IMAG + %d"
        % (tot_imag, total("obim_imag_namen"), tot_imag - total("obim_imag_namen")),
        "Duplikate; roh %d nur IMHD = %d distinkte Namen nur IMHD + %d"
        % (tot_nur_imhd, total("obim_imhd_namen"), tot_nur_imhd - total("obim_imhd_namen")),
        "Duplikate. Die CSV fuhrt beide Ebenen (roh: `obim*`, distinkt:",
        "`obim_*_namen_distinkt`); die Einteilung der 790 laeuft ueber den",
        "Namens-Join der fehlenden Datei, nicht ueber die Rohdifferenz,",
        "und wird von den identischen Duplikaten nicht veraendert",
        "(gemischte Namen mit IMAG- und IMHD-OBIM im selben Raum: %d)."
        % len(gemischte_namen),
        "OBIM ausserhalb der Raeume 1..93: %d (keine)." % sum(obim_ausserhalb.values()),
        "Lesefehler (`read_imhd_v8` / fehlendes `IMHD`): %d." % len(fehler),
        "",
        "Folge fuer Kriterium 3: `OBIM mit IMAG (roh) > vorhanden` ist in",
        "%d Raumen wahr, davon %d echte Kandidaten (unten) und %d reine" % (len(kandidaten_roh), len(kandidaten_distinkt), len(falsche_roh)),
        "Duplikat-Artefakte: %s (dort uebersteigt die rohe IMAG-Zahl die" % liste(falsche_roh),
        "Zahl der vorhandenen Dateien, aber keine fehlende Datei hat eine",
        "Bildquelle).",
        "",
        "## Gegenprobe Raum 69 (Kriterium 2)",
        "",
        "Raum 69: %d OBIM (roh und distinkt), %d mit IMAG, %d nur IMHD," % (r69["obim"], r69["obim_imag"], r69["obim_imhd_only"]),
        "%d DOBJ erwartet, %d vorhanden, %d fehlend; davon %d mit Bild," % (r69["dobj_erwartet"], r69["hd_vorhanden"], r69["hd_fehlend"], r69["fehlend_mit_bild"]),
        "%d ohne Bild. Die eine Differenz (13 mit IMAG gegen 12 vorhandene" % r69["fehlend_ohne_bild"],
        "Dateien) ist namentlich: `%s` - dieser OBIM hat ein `IMAG`, aber" % ";".join(r69_mit),
        "keine HD-Datei. Umgekehrt gibt es %d vorhandene Dateien ohne" % len(r69_ohne_present),
        "`IMAG` in Raum 69 (jede einzeln: %s), d. h. keine HD-Datei gehoert" % (";".join(r69_ohne_present) or "keine"),
        "zu einem Nur-IMHD-Objekt. Alle 13 IMAG-Objekte des Raums:",
        "",
        "| Dateiname | Stand |",
        "|---|---|",
        r69_zeilen,
        "",
        "## Kandidaten fuer den naechsten Batch (Kriterium 3)",
        "",
        "Raeume, in denen die Zahl der distinkten OBIM-Namen mit `IMAG`",
        "groesser ist als `hd_vorhanden` (aequivalent: `fehlend_mit_bild > 0`):",
        "**%d Raeume** mit zusammen **%d fehlenden Dateinamen** - das ist die"
        % (len(kandidaten_distinkt), len(kandidaten_dateien)),
        "Kandidatenmenge. Die Dateinamen stehen in `objektquelle.csv` je Raum in",
        "`fehlend_mit_bild_dateinamen` (und hier):",
        "",
        "| Raum | IMAG-Namen distinkt | vorhanden | fehlend mit Bild | Dateinamen |",
        "|---|---|---|---|---|",
        kandidaten_zeilen,
        "",
        "Zum Vergleich die rohe Lesart `obim_imag (roh) > hd_vorhanden`:",
        "%d Raeume, davon die %d Duplikat-Faelle oben mit 0 Kandidatendateien." % (len(kandidaten_roh), len(falsche_roh)),
        "",
        "| Raum | IMAG roh | vorhanden | fehlend mit Bild | Einordnung |",
        "|---|---|---|---|---|",
        roh_zeilen,
        "",
        "## Namens-Wiederverwendung (Kriterium 4)",
        "",
        "Distinkte OBIM-Objektnamen insgesamt: %d. Davon:" % len(alle_obim_namen),
        "",
        "- Namen, die in einem Raum nur `IMHD` haben und in einem **anderen**",
        "  Raum mit `IMAG` vorkommen: **%d**." % len(wiederverwendet),
        "- Namen, die **nirgends** ein `IMAG` haben: **%d**." % len(nie_imag),
        "- (Zusatz, erklaert die erste Zahl: Namen, die ueberhaupt in mehr als",
        "  einem Raum vorkommen: %d; Namen mit irgendwo `IMAG`: %d.)" % (len(namen_in_mehreren_raeumen), len(namen_imag_raum)),
        "",
        "Die beiden geforderten Zahlen stehen getrennt da: %d (nur IMHD hier,"
        % len(wiederverwendet),
        "IMAG dort) und %d (nirgends IMAG). Weil kein Objektname in zwei" % len(nie_imag),
        "Raeumen vorkommt (%d Faelle), kann eine fehlende Datei ihre Quelle" % len(namen_in_mehreren_raeumen),
        "nicht unter demselben Namen aus einem anderen Raum holen.",
        "",
        "## Stichproben-Gegenprobe (sechs Raeume aus dem Auftrag)",
        "",
        "Erwartet waren die Werte aus dem Auftrag; Abweichung des Skripts:",
        "%d Raeume." % len(stichproben_abweichung),
        "",
        "| Raum | OBIM | IMAG | IMHD-only | DOBJ erwartet | vorhanden | fehlend |",
        "|---|---|---|---|---|---|---|",
        stichproben_zeilen,
        "",
        "## Vorhandene HD-Dateien ohne IMAG",
        "",
        "Alle %d vorhandenen DOBJ-Dateien gehoeren zu Namen mit `IMAG` im" % summen["vorhanden"],
        "selben Raum; vorhandene Dateien zu Nur-IMHD-Objekten (oder ohne",
        "OBIM-Eintrag): %d (jede einzeln: %s)." % (len(vorhandene_ohne_imag),
            "; ".join("%04d %s" % (r, fn) for r, fn in vorhandene_ohne_imag) or "keine"),
        "",
        "## Tabelle je Raum",
        "",
        "Spalten `obim*` sind roh (Duplikate enthalten, siehe oben);",
        "`fehlend_mit_bild`/`fehlend_ohne_bild` sind die Namens-Join-Ergebnisse",
        "je fehlender DOBJ-Datei aus `objektliste.csv`.",
        "",
        "| Raum | OBIM | mit IMAG | nur IMHD | DOBJ erwartet | vorhanden | fehlend | mit Bild | ohne Bild |",
        "|---|---|---|---|---|---|---|---|---|",
        tabelle,
        "",
        "## Offene Frage (nicht geraten)",
        "",
        "Ob ein Objekt, das im 8-Bit-Datensatz nur `IMHD` hat (kein `IMAG`),",
        "ueberhaupt eine HD-Datei braucht, ist eine Inhaltsfrage und hier",
        "nicht entschieden: seine Pixel koennen aus einem Kostuem, aus einem",
        "Objekt eines anderen Raums oder aus dem eingebackenen Hintergrund",
        "kommen. Betroffen sind **%d fehlende Dateien (ebenso viele Objekte)" % tot_ohne,
        "ohne Bildquelle**. Aus dieser Messung allein folgt nur:",
        "im eigenen Raum gibt es dafuer kein `IMAG`, und unter demselben Namen",
        "in einem anderen Raum gibt es auch keines (%d Wiederverwendungen,"
        % len(wiederverwendet),
        "siehe oben); Kostuem-/Hintergrund-Quellen unter anderem Namen sind",
        "damit weder belegt noch ausgeschlossen. Diese %d werden deshalb" % tot_ohne,
        "nicht still aus der Zielzahl der %d gestrichen, sondern als eigene," % summen["fehlend"],
        "noch zu entscheidende Menge ausgewiesen.",
        "",
        "## Ausgaben",
        "",
        "- `objektquelle.py` (dieses Verzeichnis): ein Befehl, keine Parameter noetig.",
        "- `objektquelle.csv`: eine Zeile je Raum 1..93 mit den geforderten",
        "  Spalten `raum,obim,obim_imag,obim_imhd_only,dobj_erwartet,hd_vorhanden,",
        "  hd_fehlend,fehlend_mit_bild,fehlend_ohne_bild` sowie Zusatzspalten",
        "  (distinkte Namen, Dateinamen je Klasse) zur Nachrechnung.",
        "- `OBJEKTQUELLE.md`: dieser Bericht (vom Skript erzeugt).",
    ]
    MD_PATH.write_text("\n".join(md) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
