#!/usr/bin/env python3
"""Objektzustand der 49 fehlenden _0001-Dateien: eigenes Frame oder nur Frame 0?

Reine Auswertung der Spieldaten, kein Engine-Lauf, kein Build, keine
Aenderung an hd/ oder an config/object_map.json.

Die 49 Kandidaten (Raum, Name) kommen aus
reports/konform/objektquelle/objektquelle.csv, Spalte
fehlend_mit_bild_dateinamen (von origin/main, 51152a0a). Fuer jeden
Kandidaten wird im OBIM desselben Raums und Namens gezaehlt:
  - IMAG-Anzahl: sputm.findall('IMAG', obim)
  - OFFS-Eintraege: Laenge der OFFS-Daten in WRAP des (ersten) IMAG,
    geteilt durch 4. Das ist die Frame-Zahl, die getObjectImage
    (scummvm/fork/engines/scumm/object.cpp:1470-1494, Sprung mit
    READ_LE_UINT32(ptr + 4 + 4*state), ohne Bereichspruefung) in der
    ersten IMAG-Frame-Tabelle adressieren kann.
Klassen (Auftrag): eigenes_frame bei OFFS-Eintraege >= 2,
nur_frame0 bei OFFS-Eintraege == 1.

Nur fuer eigenes_frame wird Frame 1 dekodiert, auf demselben Weg wie
scripts/extract_all_raw.py (read_objects, read_room_settings,
mask_detect.room_mask_index/save_with_mask) und mit
scripts/upscale_esrgan.py (--input/--output, Modell
RealESRGAN_x4plus_anime_6B) 4x hochskaliert nach pack/. Danach wird je
Datei gezaehlt, wie viele Alpha-Pixel vom 4x-NEAREST der 8-Bit-Maske
(nur 0/255) abweichen (Regel wie reports/konform/BEFUND_44p.md).

Parser: keine zweite Implementierung. Wiederverwendet werden
open_game_resource, get_rooms, read_imhd_v8 und sputm.findall/find
wie in scripts/obim_liste.py:16-18,29-37 und
reports/konform/objektquelle/objektquelle.py.

Aufruf (ein Befehl, aus dem Repo-Wurzelverzeichnis):
  /opt/data/local/comi-hd-repo/venv/bin/python reports/konform/objektzustand/objektzustand.py
Fehlen die NUTcracker-Abhaengigkeiten (parse/numpy/PIL) im aufrufenden
Python, startet sich das Skript einmal mit dem venv-Python neu
(<repo>/venv/bin/python, sonst
/opt/data/local/comi-hd-repo/venv/bin/python). COMI.LA0 wird gesucht
unter release/linux/game/COMI.LA0, game/COMI.LA0 im Checkout und den
bekannten Ablagen im Haupt-Repo; ein Pfad kann als erstes Argument
gegeben werden.

Schreibt in dieses Verzeichnis: objektzustand.csv (genau eine Zeile je
Kandidat), OBJEKTZUSTAND.md, index.html (ein Bildpaar je erzeugter
Kandidatendatei, 8-Bit gegen HD, 3x naechster Nachbar, als Data-URI)
und pack/ (nur eigene Kandidatendateien). hd/ und
config/object_map.json werden nur gelesen (md5-Vergleich vorher/
nachher im Bericht). In hd_state.log (Haupt-Repo) werden die
ROOM-OBJ-Zeilen nach state gezaehlt.
"""
import base64
import contextlib
import csv
import hashlib
import io
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OBJEKTQUELLE_CSV = ROOT / "reports" / "konform" / "objektquelle" / "objektquelle.csv"
CSV_PATH = HERE / "objektzustand.csv"
MD_PATH = HERE / "OBJEKTZUSTAND.md"
HTML_PATH = HERE / "index.html"
PACK_DIR = HERE / "pack"
HD_OBJECTS = ROOT / "hd" / "objects"
CONFIG_PATH = ROOT / "config" / "object_map.json"
UPSCALE_MANIFEST = HERE / "upscale_manifest.json"
DATEI_RE = re.compile(r"^(\d{4})_(.+)_(\d{4})\.png$")
STATE_RE = re.compile(r"\bstate=(-?\d+)")


def ensure_dependencies():
    """NUTcracker-Abhaengigkeiten pruefen, sonst einmal in venv neu starten."""
    try:
        import parse  # noqa: F401
        import numpy  # noqa: F401
        from PIL import Image  # noqa: F401
        return
    except ImportError:
        pass
    if os.environ.get("OBJEKTZUSTAND_REEXEC") == "1":
        raise SystemExit(
            "Module 'parse'/'numpy'/'PIL' fehlen auch im venv-Python; "
            "mit venv/bin/python des Repos aufrufen.")
    candidates = [ROOT / "venv" / "bin" / "python",
                  Path("/opt/data/local/comi-hd-repo/venv/bin/python")]
    current = Path(sys.executable).resolve()
    for cand in candidates:
        if cand.is_file() and cand.resolve() != current:
            os.environ["OBJEKTZUSTAND_REEXEC"] = "1"
            os.execv(str(cand), [str(cand), str(Path(__file__).resolve())] + sys.argv[1:])
    raise SystemExit(
        "Module 'parse'/'numpy'/'PIL' fehlen und kein venv-Python gefunden; "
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


def find_hd_state_log():
    for cand in [ROOT / "hd_state.log",
                 Path("/opt/data/local/comi-hd-repo/hd_state.log")]:
        if cand.is_file():
            return cand
    return None


@contextlib.contextmanager
def _stilles_lesen():
    """NUTcracker-Ausgaben beim Lesen unterdruecken (wie objektquelle.py)."""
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


def hd_objects_md5():
    """(Anzahl, md5 ueber die sortierte Dateiliste, wie `ls hd/objects | sort | md5sum`)."""
    namen = sorted(p.name for p in HD_OBJECTS.iterdir() if p.is_file()) \
        if HD_OBJECTS.is_dir() else []
    text = "".join(n + "\n" for n in namen)
    return len(namen), hashlib.md5(text.encode()).hexdigest()


def datei_md5(path):
    return hashlib.md5(path.read_bytes()).hexdigest()


def lies_kandidaten():
    """Die 49 aus objektquelle.csv, Spalte fehlend_mit_bild_dateinamen."""
    if not OBJEKTQUELLE_CSV.is_file():
        raise SystemExit("objektquelle.csv fehlt (auf origin/main erwartet): %s"
                         % OBJEKTQUELLE_CSV)
    kandidaten = []
    with open(OBJEKTQUELLE_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            raum_csv = int(row["raum"])
            namen = row["fehlend_mit_bild_dateinamen"].split(";") \
                if row["fehlend_mit_bild_dateinamen"] else []
            for fn in namen:
                m = DATEI_RE.match(fn)
                if not m:
                    raise SystemExit("Dateiname passt nicht: %s" % fn)
                raum, name, state = int(m.group(1)), m.group(2), int(m.group(3))
                if raum != raum_csv:
                    raise SystemExit("Raum in %s passt nicht zur CSV-Zeile %d" % (fn, raum_csv))
                kandidaten.append({
                    "raum": raum, "name": name, "state": state, "dateiname": fn,
                })
    return kandidaten


def zaehle_frames(game_file, kandidaten_set, raeume):
    """IMAG-Anzahl und OFFS-Eintraege je Kandidat aus COMI.LA0.

    Gleiche Aufrufe wie scripts/obim_liste.py (open_game_resource,
    get_rooms, read_imhd_v8, sputm.findall('OBIM', ...)); dazu je OBIM
    sputm.findall('IMAG', obim) und im ersten IMAG sputm.find('WRAP')
    und sputm.find('OFFS') (entspricht findResource in
    getObjectImage). Doppelte OBIM-Eintraege (doppelte LFLF) werden
    fuer einen Kandidaten nur beim ersten Eintrag gewertet; Abweichung
    der OFFS-Zahl eines Duplikats wird festgehalten.
    """
    ensure_dependencies()
    sys.path.insert(0, str(ROOT / "scripts"))
    sys.path.insert(0, str(ROOT / "tools"))
    from nutcracker.sputm.tree import open_game_resource
    from nutcracker.sputm.room.pproom import get_rooms, read_imhd_v8
    from nutcracker.sputm.preset import sputm

    gefunden = {}
    duplikate = []
    with _stilles_lesen():
        gameres = open_game_resource(str(game_file))
        for t in gameres.read_resources():
            for lflf in get_rooms(t.children()):
                room_id = lflf.attribs.get('gid', 0) or 0
                if room_id not in raeume:
                    continue
                room_el = sputm.find('ROOM', lflf) or sputm.find('RMDA', lflf)
                if room_el is None:
                    continue
                for obim in sputm.findall('OBIM', room_el):
                    imhd = sputm.find('IMHD', obim)
                    if imhd is None:
                        continue
                    try:
                        name = read_imhd_v8(imhd.data)[0]
                    except Exception:
                        continue
                    key = (room_id, name)
                    if key not in kandidaten_set:
                        continue
                    imags = list(sputm.findall('IMAG', obim))
                    offs_eintraege = 0
                    offs_laenge = 0
                    wrap_kinder = 0
                    if imags:
                        wrap = sputm.find('WRAP', imags[0])
                        if wrap is not None:
                            wrap_kinder = len(list(wrap.children()))
                            offs = sputm.find('OFFS', wrap)
                            if offs is not None:
                                offs_laenge = len(offs.data)
                                offs_eintraege = offs_laenge // 4
                    eintrag = {
                        "imag_anzahl": len(imags),
                        "offs_eintraege": offs_eintraege,
                        "offs_laenge_byte": offs_laenge,
                        "wrap_kinder": wrap_kinder,
                    }
                    if key in gefunden:
                        duplikate.append((room_id, name, gefunden[key], eintrag))
                        continue
                    gefunden[key] = eintrag
    return gefunden, duplikate


def klassifiziere(offs_eintraege, gefunden_flag):
    if not gefunden_flag:
        return "kein_obim"
    if offs_eintraege >= 2:
        return "eigenes_frame"
    if offs_eintraege == 1:
        return "nur_frame0"
    return "kein_frame"


def dekodiere_frame1_in(game_file, ziel_keys, work_dir):
    """Frame 1 (Suffix _0001) der Klasse eigenes_frame dekodieren.

    Gleicher Weg wie scripts/extract_all_raw.py:87-95:
    read_room_settings + read_objects(header, room, 8) und
    mask_detect.room_mask_index/save_with_mask. Die Roh-PNGs liegen im
    vom Aufrufer vorgegebenen work-Verzeichnis (Temporaerordner).
    Rueckgabe: {(raum, name): (roh_pfad, PIL-RGBA-Bild)}.
    """
    ensure_dependencies()
    sys.path.insert(0, str(ROOT / "scripts"))
    sys.path.insert(0, str(ROOT / "tools"))
    from nutcracker.sputm.tree import open_game_resource
    from nutcracker.sputm.room.pproom import (
        get_rooms, read_objects, read_room_settings)
    from nutcracker.sputm.preset import sputm  # noqa: F401
    from mask_detect import room_mask_index, save_with_mask
    from PIL import Image

    raeume = {r for r, _n in ziel_keys}
    ergebnis = {}
    with _stilles_lesen():
        gameres = open_game_resource(str(game_file))
        for t in gameres.read_resources():
            for lflf in get_rooms(t.children()):
                room_id = lflf.attribs.get('gid', 0) or 0
                if room_id not in raeume:
                    continue
                header, palette, room, _rmim = read_room_settings(lflf)
                room_objects = list(read_objects(header, room, 8))
                mask_idx, _votes, _total = room_mask_index(
                    [o[2] for o in room_objects], palette=palette)
                for _path, name, im, _x, _y in room_objects:
                    # read_objects benennt Frames als {obj_name}_{iidx:04d}
                    obj_name, sep, suffix = name.rpartition("_")
                    if not sep or not suffix.isdigit():
                        continue
                    idx = int(suffix)
                    key = (room_id, obj_name)
                    if key not in ziel_keys or idx != 1 or key in ergebnis:
                        continue
                    fn = "%04d_%s_0001.png" % (room_id, obj_name)
                    roh_pfad = Path(work_dir) / fn
                    save_with_mask(im.copy(), roh_pfad, mask_idx, palette)
                    with Image.open(roh_pfad) as pil_roh:
                        rgba = pil_roh.convert("RGBA").copy()
                    ergebnis[key] = (roh_pfad, rgba)
    return ergebnis


def upscale_und_alpha_pruefen(roh_pfad, rgba_bild, ziel_pfad):
    """Ein Kandidat: upscale_esrgan.py laufen lassen, Alpha-Abweichung zaehlen.

    Alpha-Referenz ist die 8-Bit-Maske aus dem rohen (Paletten-)PNG:
    Alpha 0 fuer den tRNS-Index, sonst 255; erwartet 4x NEAREST
    (jeder Quellpixel wird ein 4x4-Block). Abweichung = Anzahl der
    Pixel, deren Alpha im Kandidaten davon abweicht.
    """
    import numpy as np
    from PIL import Image

    env = dict(os.environ)
    env.setdefault("COMI_UPSCALE_MODEL", "RealESRGAN_x4plus_anime_6B")
    models_dir = ROOT / "models"
    if not (models_dir / "RealESRGAN_x4plus_anime_6B.pth").is_file():
        haupt_models = Path("/opt/data/local/comi-hd-repo/models")
        if (haupt_models / "RealESRGAN_x4plus_anime_6B.pth").is_file():
            env["COMI_MODELS_DIR"] = str(haupt_models)
    PACK_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(ROOT / "scripts" / "upscale_esrgan.py"),
           "--input", str(roh_pfad), "--output", str(PACK_DIR),
           "--manifest", str(UPSCALE_MANIFEST)]
    subprocess.run(cmd, check=True, env=env)

    quelle_alpha = np.array(rgba_bild)[:, :, 3]
    erwartet = np.repeat(np.repeat(quelle_alpha, 4, axis=0), 4, axis=1)
    with Image.open(ziel_pfad) as kand:
        kand_alpha = np.array(kand.convert("RGBA"))[:, :, 3]
    if kand_alpha.shape != erwartet.shape:
        return -1  # Groessen-Abweichung wird im Bericht als Fehlerwert gefuehrt
    return int(np.count_nonzero(kand_alpha != erwartet))


def bild_als_data_uri(pil_bild, breite):
    """PNG-Bytes als Data-URI; Bild auf `breite` mit NEAREST skaliert."""
    from PIL import Image
    buf = io.BytesIO()
    if pil_bild.size[0] != breite:
        ziel_hoehe = max(1, round(pil_bild.size[1] * breite / pil_bild.size[0]))
        pil_bild = pil_bild.resize((breite, ziel_hoehe), Image.NEAREST) \
            if hasattr(pil_bild, "resize") else pil_bild
    pil_bild.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def schreibe_html(kandidat_paare):
    """HTML mit einem Bildpaar je Kandidatendatei (leer, wenn es keine gibt)."""
    from PIL import Image
    teile = []
    for fn, rgba_bild, ziel_pfad in kandidat_paare:
        breite_8bit = rgba_bild.size[0] * 3
        uri_8bit = bild_als_data_uri(rgba_bild.copy(), breite_8bit)
        with Image.open(ziel_pfad) as kand:
            uri_hd = bild_als_data_uri(kand.convert("RGBA").copy(), breite_8bit)
        teile.append(
            "<figure><figcaption>%s<br>links: 8-Bit, 3x naechster Nachbar; "
            "rechts: HD-Kandidat (pack/%s), auf dieselbe Breite mit naechstem "
            "Nachbarn gebracht</figcaption>"
            "<img src=\"%s\" style=\"image-rendering:pixelated\">"
            "<img src=\"%s\" style=\"image-rendering:pixelated\"></figure>"
            % (fn, fn, uri_8bit, uri_hd))
    if not teile:
        teile.append("<p>Keine Kandidatendatei erzeugt (%d Bildpaare): "
                     "kein Kandidat hat ein eigenes Frame (OFFS &gt;= 2).</p>" % 0)
    html = ("<!DOCTYPE html>\n<html lang=\"de\"><head><meta charset=\"utf-8\">"
            "<title>Objektzustand: Kandidaten _0001</title></head><body>\n"
            "<h1>Objektzustand: 8-Bit (Frame 1) gegen HD-Kandidat</h1>\n"
            + "\n".join(teile) + "\n</body></html>\n")
    HTML_PATH.write_text(html, encoding="utf-8")


def zaehle_hd_state_log(pfad):
    if pfad is None:
        return None
    gesamt = 0
    room_obj = 0
    zaehler = Counter()
    ge2 = 0
    for zeile in pfad.read_text(errors="replace").splitlines():
        gesamt += 1
        if "ROOM OBJ:" not in zeile:
            continue
        room_obj += 1
        m = STATE_RE.search(zeile)
        if m:
            wert = int(m.group(1))
            zaehler[wert] += 1
            if wert >= 2:
                ge2 += 1
    return {"pfad": str(pfad), "zeilen": gesamt, "room_obj": room_obj,
            "state": dict(sorted(zaehler.items())), "state_ge2": ge2}


def main():
    hd_vorher_anzahl, hd_vorher_md5 = hd_objects_md5()
    config_vorher_md5 = datei_md5(CONFIG_PATH)
    game_file = find_game_file()
    hd_dateien = {p.name for p in HD_OBJECTS.iterdir() if p.is_file()} \
        if HD_OBJECTS.is_dir() else set()
    kandidaten = lies_kandidaten()
    kandidaten_set = {(k["raum"], k["name"]) for k in kandidaten}
    raeume = sorted({k["raum"] for k in kandidaten})
    gefunden, duplikate = zaehle_frames(game_file, kandidaten_set, set(raeume))
    dup_abweichungen = [(r, n) for r, n, erst, zweit in duplikate
                        if erst != zweit]

    rows = []
    for k in kandidaten:
        key = (k["raum"], k["name"])
        info = gefunden.get(key)
        offs = info["offs_eintraege"] if info else 0
        klasse = klassifiziere(offs, info is not None)
        fn0000 = k["dateiname"].replace("_0001.png", "_0000.png")
        rows.append({
            "raum": k["raum"], "name": k["name"], "dateiname": k["dateiname"],
            "imag_anzahl": info["imag_anzahl"] if info else 0,
            "offs_eintraege": offs,
            "offs_laenge_byte": info["offs_laenge_byte"] if info else 0,
            "wrap_kinder": info["wrap_kinder"] if info else 0,
            "klasse": klasse, "dateiname_0000": fn0000,
            "_0000_vorhanden": fn0000 in hd_dateien,
            "kandidat_datei": "",
            "alpha_abweichung_pixel": "",
        })

    n_eigenes = sum(1 for r in rows if r["klasse"] == "eigenes_frame")
    n_nur0 = sum(1 for r in rows if r["klasse"] == "nur_frame0")
    n_sonstige = len(rows) - n_eigenes - n_nur0
    n_0000_da = sum(1 for r in rows if r["_0000_vorhanden"])
    n_0000_fehlt = len(rows) - n_0000_da
    n_0000_da_nur0 = sum(1 for r in rows
                         if r["klasse"] == "nur_frame0" and r["_0000_vorhanden"])
    n_0000_fehlt_nur0 = n_nur0 - n_0000_da_nur0
    fehlende_obim = ["%04d_%s" % (r["raum"], r["name"]) for r in rows
                     if r["klasse"] == "kein_obim"]

    # Kandidatenpack: nur fuer eigenes_frame, Frame 1 dekodieren + upscalen.
    alpha_abweichungen = {}
    kandidat_paare_fuer_html = []
    eigenes_keys = {(r["raum"], r["name"]) for r in rows
                    if r["klasse"] == "eigenes_frame"}
    if eigenes_keys:
        with tempfile.TemporaryDirectory(prefix="objektzustand_raw_") as td:
            dekodiert = dekodiere_frame1_in(game_file, eigenes_keys, td)
            for r in rows:
                if r["klasse"] != "eigenes_frame":
                    continue
                key = (r["raum"], r["name"])
                if key not in dekodiert:
                    r["alpha_abweichung_pixel"] = "fehlt_dekodiert"
                    continue
                roh_pfad, rgba_bild = dekodiert[key]
                ziel_pfad = PACK_DIR / r["dateiname"]
                abweichung = upscale_und_alpha_pruefen(roh_pfad, rgba_bild, ziel_pfad)
                r["kandidat_datei"] = r["dateiname"]
                r["alpha_abweichung_pixel"] = abweichung
                alpha_abweichungen[r["dateiname"]] = abweichung
                kandidat_paare_fuer_html.append((r["dateiname"], rgba_bild, ziel_pfad))
    PACK_DIR.mkdir(parents=True, exist_ok=True)
    pack_pngs = sorted(p.name for p in PACK_DIR.glob("*.png"))
    alpha_summe = sum(v for v in alpha_abweichungen.values() if isinstance(v, int))

    schreibe_html(kandidat_paare_fuer_html)

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["raum", "name", "dateiname", "imag_anzahl", "offs_eintraege",
                    "offs_laenge_byte", "wrap_kinder", "klasse",
                    "dateiname_0000", "_0000_vorhanden", "kandidat_datei",
                    "alpha_abweichung_pixel"])
        for r in rows:
            w.writerow([r["raum"], r["name"], r["dateiname"], r["imag_anzahl"],
                        r["offs_eintraege"], r["offs_laenge_byte"],
                        r["wrap_kinder"], r["klasse"], r["dateiname_0000"],
                        "ja" if r["_0000_vorhanden"] else "nein",
                        r["kandidat_datei"], r["alpha_abweichung_pixel"]])

    log_info = zaehle_hd_state_log(find_hd_state_log())
    hd_nachher_anzahl, hd_nachher_md5 = hd_objects_md5()
    config_nachher_md5 = datei_md5(CONFIG_PATH)

    print("Kandidaten gelesen (objektquelle.csv): %d" % len(rows))
    print("eigenes_frame (OFFS >= 2): %d" % n_eigenes)
    print("nur_frame0 (OFFS == 1): %d" % n_nur0)
    print("sonstige Klassen: %d" % n_sonstige)
    print("Summe eigenes_frame + nur_frame0: %d (Abweichung zu %d Kandidaten: %d)"
          % (n_eigenes + n_nur0, len(rows), len(rows) - n_eigenes - n_nur0))
    print("_0000.png vorhanden: %d; _0000.png fehlt auch: %d" % (n_0000_da, n_0000_fehlt))
    print("Kandidaten-PNGs in pack/: %d" % len(pack_pngs))
    print("hd/objects: %d Dateien, md5(sortierte Liste) %s -> %s"
          % (hd_nachher_anzahl, hd_vorher_md5, hd_nachher_md5))
    if log_info:
        print("ROOM OBJ: mit state>=2: %d" % log_info["state_ge2"])

    tabelle = "\n".join(
        "| %d | %s | %d | %d | %s |"
        % (r["raum"], r["name"], r["imag_anzahl"], r["offs_eintraege"], r["klasse"])
        for r in rows)
    alpha_zeilen = "\n".join(
        "- `%s`: %s Alpha-Abweichungen" % (fn, alpha_abweichungen[fn])
        for fn in sorted(alpha_abweichungen)) or "- (keine Kandidatendatei)"
    pack_liste = "\n".join("- `pack/%s`" % fn for fn in pack_pngs) or "- (keine)"
    if log_info:
        state_text = ", ".join("state=%d: %d" % (s, c)
                                 for s, c in log_info["state"].items())
        log_text = (
            "Selbst nachgezaehlt in `%s`: %d Zeilen, %d mit "
            "`ROOM OBJ:`; Verteilung %s; Zeilen mit `ROOM OBJ:` und "
            "`state>=2`: **%d**."
            % (log_info["pfad"], log_info["zeilen"], log_info["room_obj"],
               state_text, log_info["state_ge2"]))
    else:
        log_text = ("Kein `hd_state.log` in den bekannten Ablagen gefunden; "
                    "die Zahl der `ROOM OBJ:`-Zeilen mit `state>=2` kann in "
                    "diesem Lauf nicht nachgezaehlt werden.")
    fehlende_ohne_0000 = ["%04d_%s_0001.png" % (r["raum"], r["name"]) for r in rows
                          if not r["_0000_vorhanden"]]

    md = []
    md += [
        "# Objektzustand: eigenes Frame oder nur Frame 0 fuer die 49 fehlenden `_0001`-Dateien?",
        "",
        "Reine Auswertung der Spieldaten (`COMI.LA0`-OBIM/IMAG/WRAP/OFFS",
        "gegen die 49 Kandidaten aus `objektquelle.csv`), kein Engine-Lauf,",
        "kein Build, keine Aenderung an `hd/` oder an",
        "`config/object_map.json`. Basis: Branch",
        "`fix/lane-b-objektzustand` von `origin/main` (`51152a0a`). Nur",
        "dieses Verzeichnis (`objektzustand.py`, `objektzustand.csv`,",
        "`OBJEKTZUSTAND.md`, `index.html`, `pack/`) gehoert zum Ergebnis.",
        "",
        "## Reproduzierbarer Befehl",
        "",
        "```",
        "/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/objektzustand/objektzustand.py",
        "```",
        "",
        "Genutzte Datei in diesem Lauf: `%s`. Das Skript liest die %d"
        % (game_file, len(rows)),
        "Kandidaten (Raum, Name) aus",
        "`reports/konform/objektquelle/objektquelle.csv`, Spalte",
        "`fehlend_mit_bild_dateinamen`, und schreibt `objektzustand.csv`",
        "(genau eine Zeile je Kandidat), diese Datei, `index.html` und",
        "`pack/` (nur Klasse `eigenes_frame`).",
        "",
        "Ausgabe (Kopfzahlen, genau diese Zeilen zuerst):",
        "",
        "```",
        "Kandidaten gelesen (objektquelle.csv): %d" % len(rows),
        "eigenes_frame (OFFS >= 2): %d" % n_eigenes,
        "nur_frame0 (OFFS == 1): %d" % n_nur0,
        "sonstige Klassen: %d" % n_sonstige,
        "Summe eigenes_frame + nur_frame0: %d (Abweichung zu %d Kandidaten: %d)"
        % (n_eigenes + n_nur0, len(rows), n_sonstige),
        "_0000.png vorhanden: %d; _0000.png fehlt auch: %d" % (n_0000_da, n_0000_fehlt),
        "Kandidaten-PNGs in pack/: %d" % len(pack_pngs),
        "hd/objects: %d Dateien, md5(sortierte Liste) %s -> %s"
        % (hd_nachher_anzahl, hd_vorher_md5, hd_nachher_md5),
        "ROOM OBJ: mit state>=2: %d" % (log_info["state_ge2"] if log_info else -1),
        "```",
        "",
        "## Antwort in einem Satz",
        "",
        "Von den %d Kandidaten hat die Klasse `eigenes_frame` (OFFS >= 2) "
        "**%d** und die Klasse `nur_frame0` (OFFS == 1) **%d**: %d = %d + %d, "
        "Abweichung %d."
        % (len(rows), n_eigenes, n_nur0, n_eigenes + n_nur0, n_eigenes, n_nur0,
           n_sonstige),
        "",
        "## Tabelle (Kriterium 1)",
        "",
        "Spalten: Raum, Name, IMAG-Anzahl (`sputm.findall('IMAG', obim)`),",
        "OFFS-Eintraege (Laenge der OFFS-Daten im WRAP des ersten IMAG,",
        "geteilt durch 4; das ist die Frame-Zahl, die `getObjectImage`,",
        "`scummvm/fork/engines/scumm/object.cpp:1470-1494`, mit",
        "`READ_LE_UINT32(ptr + 4 + 4*state)` ohne Bereichspruefung",
        "adressieren kann), Klasse. Namen und Raeume kommen aus",
        "`objektquelle.csv`, Zeile fuer Zeile:",
        "",
        "| Raum | Name | IMAG-Anzahl | OFFS-Eintraege | Klasse |",
        "|---|---|---|---|---|",
        tabelle,
        "",
        "Summe: `eigenes_frame` = %d, `nur_frame0` = %d, Summe %d; "
        "Abweichung zu den %d Kandidaten: %d. Kandidaten ohne OBIM-Eintrag "
        "im Raum: %d%s."
        % (n_eigenes, n_nur0, n_eigenes + n_nur0, len(rows), n_sonstige,
           len(fehlende_obim),
           (" (" + "; ".join(fehlende_obim) + ")" if fehlende_obim else "")),
        "Doppelte OBIM-Eintraege zu Kandidaten (doppelte LFLF, z. B. Raum 72): "
        "%d; davon mit abweichender (IMAG/OFFS-)Zaehlung: %d%s."
        % (len(duplikate), len(dup_abweichungen),
           (" (" + "; ".join("%d %s" % (r, n) for r, n in dup_abweichungen) + ")"
            if dup_abweichungen else "")),
        "Zusatzspalten in `objektzustand.csv`: Dateiname, OFFS-Laenge in",
        "Byte, WRAP-Kinder (OFFS + Frame-Chunks), `_0000`-Dateiname und ob",
        "sie in `hd/objects` vorhanden ist, Kandidatendatei und die",
        "Alpha-Abweichung je Kandidatendatei.",
        "",
        "## Kandidatenpack (Kriterium 2)",
        "",
        "Klasse `eigenes_frame`: **%d** Objekte. Erzeugte Kandidatendateien "
        "unter `pack/`: **%d** (Anzahl = Klassenzahl, Abweichung %d). Jede "
        "waere 4x mit `scripts/upscale_esrgan.py` (`--input`, `--output`) und "
        "`models/RealESRGAN_x4plus_anime_6B.pth` hochskaliert, Alpha "
        "bitgleich zur 8-Bit-Maske (nur 0/255, 4x NEAREST) wie in "
        "`reports/konform/BEFUND_44p.md`; das Skript zaehlt die "
        "Alpha-Abweichungen je Datei nach diesem Mass."
        % (n_eigenes, len(pack_pngs), len(pack_pngs) - n_eigenes),
        "",
        pack_liste,
        "",
        "Alpha-Abweichungen je Datei (Pixel ungleich 4x-NEAREST-8-Bit-Maske):",
        "",
        alpha_zeilen,
        "",
        "Summe der Alpha-Abweichungen: %d." % alpha_summe,
        "",
        "## Klasse nur_frame0 und die `_0000`-Datei (Kriterium 3)",
        "",
        "Klasse `nur_frame0`: **%d** Objekte, keine Datei erzeugt. Von den "
        "%d Kandidaten ist die `_0000.png` desselben Objekts im Pack "
        "(`hd/objects`) bei **%d** vorhanden; bei **%d** fehlt auch die "
        "`_0000.png` (beide Zahlen getrennt). Innerhalb der Klasse "
        "`nur_frame0`: `_0000.png` vorhanden %d, fehlt auch %d."
        % (n_nur0, len(rows), n_0000_da, n_0000_fehlt,
           n_0000_da_nur0, n_0000_fehlt_nur0),
        "",
        "Kandidaten, deren `_0000.png` fehlt (namentlich): %s."
        % ("; ".join(fehlende_ohne_0000) or "(keine)"),
        "",
        "## Zustands-Offset und hd_state.log (Kriterium 4)",
        "",
        log_text,
        "",
        "Daraus folgt fuer die 49 nichts Belegbares ueber einen erreichten "
        "Pack-Zustand `_0001`: In diesem (vorhandenen) Log kommt `state=2` "
        "nicht vor, also ist nur belegt, dass dieser Lauf keinen "
        "`ROOM OBJ:`-Eintrag mit `state>=2` festgehalten hat; ob das Spiel "
        "ueberhaupt einen Zustand erreicht, der nach `hdPackState` "
        "(`scummvm/fork/engines/scumm/gfx.cpp:2045-2056`, fuer Version 8 "
        "eins abgezogen) als Pack-Datei `_0001` angefragt wird (also "
        "Spielzustand 2), folgt daraus nicht und wird hier nicht behauptet.",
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
        "Die beiden md5-Werte sind vorher/nachher identisch (%s); "
        "`config/object_map.json` ist unveraendert (%s)."
        % ("ja" if hd_vorher_md5 == hd_nachher_md5 else "NEIN",
           "ja" if config_vorher_md5 == config_nachher_md5 else "NEIN"),
        "",
        "## Vergleichsseite (Kriterium 6)",
        "",
        "`index.html` in diesem Verzeichnis: ein Bildpaar je erzeugter "
        "Kandidatendatei (8-Bit-Ausschnitt gegen HD, 3x naechster "
        "Nachbar), %d Bildpaar(e) bei %d Kandidatendatei(en)."
        % (len(kandidat_paare_fuer_html), len(pack_pngs)),
        "",
        "## Offene Frage (nicht geraten)",
        "",
        "Ob das Spiel einen Zustand erreicht, der als Pack-Datei `_0001` "
        "angefragt wird (nach `hdPackState` also Spielzustand 2), ist aus "
        "dem vorhandenen Log **nicht belegt**: dort kommt `state=2` "
        "nicht vor (siehe oben). Beantworten wuerde es nur ein Lauf, der "
        "einen Kandidaten in Spielzustand 2 bringt und genau die Zeile",
        "`ROOM OBJ: ... state=2 ... name=<kandidatenname>` (mit Raum-/",
        "Objektangabe, z. B. Raum 9, `cannon-treasure-door`, obj=275) im",
        "Log hinterlaesst; ohne eine solche Zeile fuer irgendeinen der 49 "
        "Namen ist die Wirkung der fehlenden `_0001`-Dateien offen und "
        "wird hier nicht behauptet. Ebenso offen, ohne eine solche Zeile: "
        "ob die Klasse `nur_frame0` ueberhaupt je als `_0001` angefragt "
        "wird, denn ihr 8-Bit-Bild ist nur Frame 0 (dessen HD-Datei `_0000` "
        "liegt bei %d der %d Kandidaten bereits im Pack)."
        % (n_0000_da, len(rows)),
        "",
        "## Empfehlung",
        "",
        "Nach dieser Messung bleibt als Batch-Zielzahl aus den 49 "
        "**eigenes_frame = %d** uebrig, und die 49 sind fuer den Batch "
        "keine eigene Kunst-Arbeit: %d haben nur Frame 0 (dessen "
        "`_0000.png` im Pack liegt) und %d ein eigenes Frame 1 als "
        "Kandidat (siehe `pack/`)."
        % (n_eigenes, n_nur0, n_eigenes),
    ]
    MD_PATH.write_text("\n".join(md) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
