#!/usr/bin/env python3
"""Vision-Abnehmer fuer Sichtpruefungen (COMI HD).

Ein Aufruf, drei Stufen, kein Agent:
  1. Deterministische Vorpruefung ohne Modell: Sichtordner, meta.json (Issue/Raum,
     Ersatzpaar), ausrichtung.txt, Bildgroesse, Fenster im Bild, Frage ist eine
     Sichtfrage, kein Schwarz-/Magenta-Bild, Alpha-Regel.
  2. ROI-Crop aus 8bit.png und hd.png, Side-by-Side-Montage (links 8-Bit, rechts HD).
  3. Zwei Vision-Modelle (deepseek-v4.1-flash primaer, NVIDIA nemotron Gegenprobe)
     beantworten die Frage; Abweichung oder erfundene Region -> unklar.

Ausgabe: JSON auf stdout und reports/vision_gate/<issue>-<ts>.json.
Exitcodes: 0 bestanden, 2 unklar, 3 abgelehnt, 4 Fehler.

Aufruf:
  harness/vision_gate.py gate anfrage.json
  harness/vision_gate.py gate --issue 15 --raum 19 --fenster 100,100,400,300 \
      --frage "Wie viele ...?" [--erwartung ja|nein] [--ohne-gegenprobe]
  harness/vision_gate.py kalibrieren
  harness/vision_gate.py katalog <ordner-mit-raum_*.png> <raumliste.csv>
  harness/vision_gate.py beschreiben <bild> "<frage>"
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parent.parent
ENV_DATEI = Path("/opt/data/.env")
PROJEKT = Path("/opt/data/projects/comi-hd")
SICHT = REPO / "reports" / "sicht"
OUT = REPO / "reports" / "vision_gate"
ROOMLIST = PROJEKT / "reports" / "rooms" / "raumliste.csv"

CC_URL = "https://api.commandcode.ai/provider/v1/chat/completions"
NV_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
# Gemessen an den echten 63er Kontrollen (weisser Block in hd.png, repariert in
# hd_kandidat.png): xiaomi/mimo-v2.6-flash traf beide, deepseek-v4.1-flash,
# Qwen3.8-Omni-Flash und nemotron-3-nano-omni fielen je einmal durch.
# Ueberschreibbar per Umgebung, damit ein Modellwechsel kein Code-Commit ist.
PRIMARY = os.environ.get("VISION_GATE_PRIMARY", "xiaomi/mimo-v2.6-flash")
# Gegenprobe ueber CommandCode statt NVIDIA: NVIDIA lieferte 18.12. wiederholt
# "content safety screening is temporarily unavailable" und brauchte 20-155 s.
# deepseek-v4-flash-vision-exp ist schnell, beantwortet aber die 63-Kontrolle
# logisch falsch ("NEIN, die reinweisse Flaeche entspricht der grauen Hose").
# xiaomi/mimo-v2.6-pro traf beide 63er Kontrollen (ja/nein) in 4 s.
CROSS = os.environ.get("VISION_GATE_CROSS", "xiaomi/mimo-v2.6-pro")
CROSS_ERSATZ = "xiaomi/mimo-v2.6-flash"

TEXTE_FRAGE_VERBOTEN = (
    "quelltext", "commit", "zeile", "funktion", "datei", "build", "log", "code",
    "warum", "wieso", "weshalb", "beheben", "implementier", "refactor", "welche datei",
)
TEXTE_FRAGE_ERLAUBT = (
    "wie viele", "zaehl", "zahl", "anzahl", "sichtbar", "siehst", "sieht", "erkenn",
    "doppelt", "verdoppelt", "versetzt", "geisterbild", "verdeckt", "hinter", "ueber",
    "über", "farbe", "farbig", "saum", "kontur", "rand", "position", "links", "rechts",
    "vergleich", "vergleiche", "zeigt", "groesse", "größe", "transparent", "deckend",
    "pixel", "bereich", "auffaellig", "auffällig", "fehlt", "fehlen",
)


def env_wert(name: str) -> str:
    for zeile in ENV_DATEI.read_text(errors="replace").splitlines() if ENV_DATEI.exists() else []:
        if zeile.startswith(name + "="):
            return zeile.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get(name, "")


def http_json(url: str, key: str, body: dict, timeout: int = 180) -> tuple[dict | None, str]:
    """curl statt urllib: CommandCode (Cloudflare) beantwortet urllib mit 403/1010."""
    with tempfile.NamedTemporaryFile("w", suffix=".json", dir="/opt/data/cache/scratch",
                                     delete=False, encoding="utf-8") as f:
        json.dump(body, f, ensure_ascii=False)
        pfad = f.name
    try:
        p = subprocess.run(
            ["curl", "-s", "--max-time", str(timeout), "-H", f"Authorization: Bearer {key}",
             "-H", "Content-Type: application/json", "--data", "@" + pfad, url],
            capture_output=True, text=True)
    finally:
        try:
            os.unlink(pfad)
        except OSError:
            pass
    if p.returncode != 0:
        return None, "curl rc=%s %s" % (p.returncode, (p.stderr or "")[:200])
    try:
        return json.loads(p.stdout), ""
    except json.JSONDecodeError:
        return None, "keine JSON-Antwort: " + p.stdout[:300]


def daten_url(pfad: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(pfad.read_bytes()).decode()


def frage_cc(modell: str, bild: Path, prompt: str, max_tokens: int = 700,
             reasoning_effort: str | None = None) -> tuple[str, int]:
    key = env_wert("COMMANDCODE_API_KEY")
    if not key:
        raise RuntimeError("COMMANDCODE_API_KEY fehlt")
    body = {
        "model": modell,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": daten_url(bild)}},
        ]}],
        "max_tokens": max_tokens,
        "temperature": 0.1,
        "reasoning_effort": reasoning_effort or "off",
    }
    daten, fehler = http_json(CC_URL, key, body)
    if daten is None:
        return "[FEHLER] " + fehler, 0
    try:
        m = daten["choices"][0]["message"]
        return (m.get("content") or ""), int((daten.get("usage") or {}).get("total_tokens") or 0)
    except (KeyError, IndexError, TypeError):
        return "[FEHLER] " + json.dumps(daten)[:300], 0


def frage_nv(modell: str, bild: Path, prompt: str, max_tokens: int = 700) -> tuple[str, int]:
    key = env_wert("NVIDIA_API_KEY")
    if not key:
        raise RuntimeError("NVIDIA_API_KEY fehlt")
    body = {
        "model": modell,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": daten_url(bild)}},
        ]}],
        "max_tokens": max_tokens,
        "temperature": 0.1,
        "chat_template_kwargs": {"thinking": False},
    }
    daten, fehler = http_json(NV_URL, key, body)
    if daten is None:
        return "[FEHLER] " + fehler, 0
    try:
        m = daten["choices"][0]["message"]
        return (m.get("content") or ""), int((daten.get("usage") or {}).get("total_tokens") or 0)
    except (KeyError, IndexError, TypeError):
        return "[FEHLER] " + json.dumps(daten)[:300], 0


def frage_gegenprobe(bild: Path, prompt: str, max_tokens: int = 500) -> tuple[str, int]:
    """Zweites Modell ueber CommandCode, mit einem Ersatzmodell falls der Aufruf scheitert."""
    ant, tok = "[FEHLER] kein Versuch", 0
    for modell in (CROSS, CROSS_ERSATZ):
        for _ in (1, 2):
            ant, tok = frage_cc(modell, bild, prompt, max_tokens=max_tokens)
            if not (ant or "").startswith("[FEHLER]"):
                return ant, tok
            time.sleep(2)
    return ant, tok


def json_aus(text: str) -> dict | None:
    text = re.sub(r"```(?:json)?", "", text).strip()
    start = text.find("{")
    if start < 0:
        return None
    tiefe = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            tiefe += 1
        elif text[i] == "}":
            tiefe -= 1
            if tiefe == 0:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    return None
    return None


ZAHLWOERTER = {"null": 0, "kein": 0, "keine": 0, "eins": 1, "eine": 1, "einer": 1, "ein": 1,
               "zwei": 2, "zwei": 2, "drei": 3, "vier": 4, "fuenf": 5, "fünf": 5, "sechs": 6,
               "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "elf": 11, "zwoelf": 12,
               "zwölf": 12, "dreizehn": 13, "vierzehn": 14, "fuenfzehn": 15, "fünfzehn": 15,
               "sechzehn": 16, "siebzehn": 17, "achtzehn": 18, "neunzehn": 19, "zwanzig": 20}


def ist_zaehlfrage(frage: str) -> bool:
    return bool(re.search(r"wie viele|zaehl|zähl|anzahl", frage.lower()))


def zahl_aus(text: str):
    """Erste Zahl im Text (Ziffern oder deutsches Zahlwort), Positionsvergleich."""
    text = (text or "").lower()
    treffer = []
    for m in re.finditer(r"\b(\d{1,3})\b", text):
        treffer.append((m.start(), int(m.group(1))))
    for wort, wert in ZAHLWOERTER.items():
        m = re.search(r"\b" + wort + r"\b", text)
        if m:
            treffer.append((m.start(), wert))
    return min(treffer)[1] if treffer else None


def ja_nein(text: str) -> str | None:
    t = re.sub(r"[\s*`_]+", " ", (text or "").upper())
    m = re.match(r"^\s*(JA|NEIN|UNKLAR)\b", t)
    if m:
        return {"JA": "ja", "NEIN": "nein", "UNKLAR": "unklar"}[m.group(1)]
    for wort, wert in (("NEIN", "nein"), ("JA", "ja")):
        if re.search(r"\b" + wort + r"\b", t[:80]):
            return wert
    return None


def raumbeschreibung(raum: str) -> str | None:
    if not ROOMLIST.exists():
        return None
    ziel = "raum_%03d" % int(raum) if str(raum).isdigit() else str(raum)
    try:
        for zeile in ROOMLIST.read_text(encoding="utf-8", errors="replace").splitlines():
            teile = zeile.split(";")
            if len(teile) >= 2 and teile[0].strip() == ziel:
                return teile[1].strip()
    except OSError:
        return None
    return None


def sicht_pruefen(req: dict) -> tuple[dict | None, str | None]:
    """Stufe 1 deterministisch. Gibt (daten, ablehnungsgrund) zurueck."""
    issue = str(req.get("issue", "")).strip()
    raum = str(req.get("raum", "")).strip()
    sicht = Path(req.get("sicht") or (SICHT / issue))
    fenster = req.get("fenster")
    frage = (req.get("frage") or "").strip()

    if not sicht.is_dir():
        return None, "sicht_fehlt: %s" % sicht
    hd_p, sd_p = sicht / "hd.png", sicht / "8bit.png"
    if not hd_p.exists() or not sd_p.exists():
        return None, "bilder_fehlen: hd.png/8bit.png in %s" % sicht
    meta = {}
    if (sicht / "meta.json").exists():
        try:
            meta = json.loads((sicht / "meta.json").read_text())
        except json.JSONDecodeError:
            return None, "meta_ungueltig"
    else:
        return None, "meta_fehlt: %s/meta.json" % sicht
    if meta.get("issue") is not None and str(meta.get("issue")) != issue:
        return None, "issue_falsch: meta.json nennt Issue %s, angefragt %s" % (meta.get("issue"), issue)
    if meta.get("room") is not None and str(meta.get("room")) != raum:
        return None, "raum_falsch: meta.json nennt Raum %s, angefragt %s" % (meta.get("room"), raum)
    if meta.get("ersatzpaar") and not req.get("ersatzpaar_ok"):
        return None, ("ersatzpaar: das Paar stammt nicht aus dem frischen Lauf (%s). "
                      "Neue Aufnahme mit sicht.sh %s %s in dem Zustand, in dem das Objekt "
                      "sichtbar ist (SICHT_CMD/SICHT_CMD_FILE), oder ersatzpaar_ok setzen."
                      % (str(meta.get("ersatzpaar", {}).get("grund", ""))[:140], issue, raum))
    aus = ""
    if (sicht / "ausrichtung.txt").exists():
        aus = (sicht / "ausrichtung.txt").read_text(errors="replace").strip()
    if not aus.startswith("sicher"):
        return None, "ausrichtung_unsicher: %s" % (aus.splitlines()[0] if aus else "ausrichtung.txt fehlt")
    # Ein Sichtpaar muss aus einem frischen Lauf stammen (heute), nicht aus einem
    # alten Ordner: sonst belegt es einen Zustand von vor dem Fix.
    from datetime import date, datetime
    stand = str(meta.get("stand", ""))[:10]
    try:
        tag = datetime.strptime(stand, "%Y-%m-%d").date()
    except ValueError:
        return None, ("nicht_frisch: meta.json nennt kein Aufnahmedatum (stand: YYYY-MM-DD). "
                      "Frischen Lauf mit sicht.sh erfassen.")
    if (date.today() - tag).days > 2:
        return None, ("nicht_frisch: meta.json datiert das Paar auf %s; fuer einen aktuellen "
                      "Befund frisch mit sicht.sh aufnehmen (hd.png/8bit.png neu erzeugen)." % stand)
    if (time.time() - hd_p.stat().st_mtime) > 12 * 3600:
        return None, ("nicht_frisch: hd.png ist aelter als 12 Stunden. Frischen Lauf mit sicht.sh "
                      "erfassen.")
    if not (isinstance(fenster, (list, tuple)) and len(fenster) == 4):
        return None, "fenster_fehlt: [x,y,w,h] in Bildkoordinaten ist Pflicht"
    try:
        x, y, w, h = [int(v) for v in fenster]
    except (TypeError, ValueError):
        return None, "fenster_ungueltig: %r" % (fenster,)
    hd = Image.open(hd_p).convert("RGB")
    sd = Image.open(sd_p).convert("RGB")
    if hd.size != sd.size:
        return None, "bildgroesse: hd %s != 8bit %s" % (hd.size, sd.size)
    W, H = hd.size
    if w < 48 or h < 48:
        return None, "fenster_zu_klein: %dx%d" % (w, h)
    if x < 0 or y < 0 or x + w > W or y + h > H:
        return None, "fenster_ausserhalb: [%d,%d,%d,%d] in %dx%d" % (x, y, w, h, W, H)

    if len(frage) < 8 or len(frage) > 600:
        return None, "frage: Laenge %d unzulaessig" % len(frage)
    if not (re.search(r"\?$", frage) or re.search(r"\?", frage) or
            re.match(r"^(wie viele|zaehl|zaehl|nenn|beschreib|vergleich)", frage, re.I)):
        return None, "frage: keine Frage (Fragezeichen oder Zaehl-/Vergleichsauftrag fehlt)"
    klein = frage.lower()
    verboten = [t for t in TEXTE_FRAGE_VERBOTEN if re.search(r"\b" + t, klein)]
    erlaubt = [t for t in TEXTE_FRAGE_ERLAUBT if t in klein]
    if verboten or not erlaubt:
        return None, ("frage: keine Sichtfrage (verboten=%s, sichtbares Merkmal fehlt=%s)"
                      % (",".join(verboten) or "-", erlaubt or "-"))
    if ist_zaehlfrage(frage) and " links" in klein and "rechts" in klein:
        return None, ("frage: Zaehlfrage ueber beide Bildhaelfteen (links und rechts); "
                      "bitte eine Zahl je Frage (nur eine Haelfte) oder eine ja/nein-Frage. "
                      "Zwei Zahlen in einer Antwort sind mit der Mehrheitspruefung nicht "
                      "eindeutig vergleichbar.")

    # Bildcrop deterministisch pruefen, bevor ein Modell bezahlt wird.
    a = np.asarray(hd.crop((x, y, x + w, y + h))).astype(int)
    b = np.asarray(sd.crop((x, y, x + w, y + h))).astype(int)
    if a.ndim == 2:
        a = np.stack([a] * 3, 2)
    if b.ndim == 2:
        b = np.stack([b] * 3, 2)
    if (a.max(2) < 12).mean() > 0.95:
        return None, "schwarzbild: HD-Ausschnitt ist zu >95%% schwarz (Aufnahme fehlerhaft)"
    diff = np.abs(a - b).sum(2)
    if diff.mean() < 0.5 and diff.max() < 3:
        return None, "kein_hd_unterschied: Ausschnitt ist in 8bit.png und hd.png identisch (HD inaktiv?)"
    magenta = ((a[:, :, 0] > 180) & (a[:, :, 2] > 180) & (a[:, :, 1] < 90)).mean()
    if magenta > 0.02:
        return None, "magenta_verdacht: %.2f%% Magenta-Pixel im HD-Ausschnitt" % (100 * magenta)
    alpha_hinweis = None
    for name, pfad in (("hd", hd_p), ("8bit", sd_p)):
        with Image.open(pfad) as roh:
            if roh.mode in ("RGBA", "LA"):
                arr = np.asarray(roh.getchannel("A"))
                semi = ((arr > 0) & (arr < 255)).mean()
                if semi > 0.01:
                    alpha_hinweis = "%s.png: %.2f%% halbtransparente Pixel (0<a<255)" % (name, 100 * semi)
    if alpha_hinweis:
        return None, "alpha_werte: " + alpha_hinweis
    abgleich = katalog_abgleich(hd, raum)
    if abgleich and abgleich.get("best_raum") and str(abgleich["best_raum"]) != str(raum) \
            and abgleich["best_abstand"] <= 15 and abgleich["raum_abstand"] > abgleich["best_abstand"] + 12:
        return None, ("raum_bild_passt_nicht: das HD-Bild passt viel besser zu Raum %s "
                      "(Abstand %.1f) als zum angefragten Raum %s (Abstand %.1f); falscher Raum "
                      "oder falsches Bild. Beschreibung Raum %s: %s"
                      % (abgleich["best_raum"], abgleich["best_abstand"], raum,
                         abgleich["raum_abstand"], raum,
                         raumbeschreibung(raum) or "unbekannt"))
    return {
        "sicht": str(sicht), "meta": meta, "hd_pfad": str(hd_p), "sd_pfad": str(sd_p),
        "hd": hd, "sd": sd, "x": x, "y": y, "w": w, "h": h,
        "magenta_anteil": round(float(magenta), 5), "katalog_abgleich": abgleich,
    }, None


def katalog_abgleich(hd: Image.Image, raum: str) -> dict | None:
    """Grober Abgleich des HD-Bildes gegen die Raumkatalog-Miniaturen. Erkennt
    den falschen Raum (z.B. Ersatzpaar aus Raum 9 unter Issue 47, Raum 14)."""
    ordner = PROJEKT / "reports" / "rooms"
    if not ordner.is_dir():
        return None
    try:
        a = np.asarray(hd.resize((64, 48))).astype(int)
    except Exception:  # noqa: BLE001
        return None
    treffer = []
    for p in sorted(ordner.glob("raum_*.png")):
        try:
            b = np.asarray(Image.open(p).convert("RGB").resize((64, 48))).astype(int)
            treffer.append((float(np.abs(a - b).mean()), p.stem.replace("raum_", "").lstrip("0") or "0"))
        except OSError:
            continue
    if not treffer:
        return None
    treffer.sort()
    eigener = next((d for d, r in treffer if r == str(raum)), None)
    if eigener is None:
        return None
    return {"best_raum": treffer[0][1], "best_abstand": round(treffer[0][0], 1),
            "raum_abstand": round(eigener, 1),
            "zweiter": {"raum": treffer[1][1], "abstand": round(treffer[1][0], 1)}}


def montage_bauen(daten: dict, ziel: Path) -> tuple[int, int]:
    x, y, w, h = daten["x"], daten["y"], daten["w"], daten["h"]
    a = daten["sd"].crop((x, y, x + w, y + h))
    b = daten["hd"].crop((x, y, x + w, y + h))
    if w < 400:
        a = a.resize((w * 2, h * 2), Image.Resampling.NEAREST)
        b = b.resize((w * 2, h * 2), Image.Resampling.NEAREST)
    return montage_aus_bildern(a, b, ziel, a.size[0], a.size[1])


def montage_aus_bildern(a_img: Image.Image, b_img: Image.Image, ziel: Path,
                        breite: int, hoehe: int) -> tuple[int, int]:
    W, H = a_img.size
    trenn = 8
    m = Image.new("RGB", (W * 2 + trenn, H), (20, 20, 20))
    m.paste(a_img, (0, 0))
    m.paste(b_img, (W + trenn, 0))
    d = ImageDraw.Draw(m)
    for text, x0 in (("8-BIT", 6), ("HD", W + trenn + 6)):
        d.rectangle([x0 - 2, 4, x0 + 6 * len(text) + 4, 16], fill=(0, 0, 0))
        d.text((x0, 5), text, fill=(255, 255, 255))
    m.save(ziel)
    return breite, hoehe


def gate(req: dict, out_dir: Path | None = None) -> tuple[int, dict]:
    issue = str(req.get("issue", "unbekannt"))
    stamp = time.strftime("%Y%m%d-%H%M%S")
    ordner = out_dir or (OUT / ("%s-%s" % (issue, stamp)))
    ordner.mkdir(parents=True, exist_ok=True)

    def ergebnis(status: str, grund: str | None = None, extra: dict | None = None) -> tuple[int, dict]:
        d = {"status": status, "issue": req.get("issue"), "raum": req.get("raum"),
             "frage": req.get("frage"), "fenster": req.get("fenster"),
             "zeit": stamp, "ordner": str(ordner)}
        if grund:
            d["grund"] = grund
            d["hinweis"] = grund.split(":", 1)[-1].strip() if ":" in grund else grund
        if extra:
            d.update(extra)
        try:
            (ordner / "ergebnis.json").write_text(json.dumps(d, ensure_ascii=False, indent=1))
            (ordner / "anfrage.json").write_text(json.dumps(req, ensure_ascii=False, indent=1))
        except OSError:
            pass
        return (0 if status == "bestanden" else 2 if status == "unklar" else
                3 if status == "abgelehnt" else 4), d

    daten, grund = sicht_pruefen(req)
    if grund:
        return ergebnis("abgelehnt", grund)

    montage = ordner / "montage.png"
    try:
        bW, bH = montage_bauen(daten, montage)
    except Exception as e:  # noqa: BLE001
        return ergebnis("abgelehnt", "montage_fehler: %s" % e)

    raum = str(req.get("raum", ""))
    beschr = raumbeschreibung(raum) if raum.isdigit() else None
    raum_satz = ("Raum %s laut Raumkatalog: %s" % (raum, beschr)) if beschr else ("Raum %s" % raum)
    intro = ("Das Bild zeigt links das 8-Bit-Original (beschriftet 8-BIT) und rechts die "
             "HD-Fassung desselben Ausschnitts (beschriftet HD), 8 Pixel Trennstreifen. "
             + raum_satz + ".\nFrage: " + req["frage"].strip())
    p1 = intro + (
        "\nAntworte NUR mit einem JSON-Objekt, genau diese Felder:\n"
        '{"antwort":"kurze Antwort in 1-2 Saetzen","ja_nein":"ja|nein|unklar",'
        '"regionen":[[x,y,w,h]],"konfidenz":0.0}\n'
        "Regeln: ja_nein nur ja, nein oder unklar. regionen sind Pixelkoordinaten im "
        "rechten HD-Bildteil dieses Bildes (0..%d, 0..%d), je eine Bounding-Box um eine "
        "auffaellige Stelle; leer lassen, wenn nichts Auffaelliges zu sehen ist. "
        "konfidenz ist eine Zahl 0 bis 1. Erfinde keine Details, die du nicht siehst." % (bW, bH))
    p2 = intro + ("\nAntworte in genau einer Zeile: die Zahl zuerst, danach hoechstens ein "
                  "Satz Begruendung mit Bildbereich." if ist_zaehlfrage(req["frage"]) else
                  "\nAntworte in genau einer Zeile: JA oder NEIN, danach hoechstens ein "
                  "Satz Begruendung mit Bildbereich. Wenn nicht entscheidbar: UNKLAR.")

    verwende_gegenprobe = not req.get("ohne_gegenprobe", False)
    zaehlfrage = ist_zaehlfrage(req["frage"])
    stichproben = max(1, int(req.get("stichproben", 3)))

    def rufe_prim():
        probe = []
        for _ in range(stichproben):
            ant, tok = frage_cc(PRIMARY, montage, p1, max_tokens=600)
            if (ant or "").startswith("[FEHLER]"):
                time.sleep(3)
                ant, tok = frage_cc(PRIMARY, montage, p1, max_tokens=600)
            probe.append((ant, tok))
        return probe

    def rufe_cross():
        return [frage_gegenprobe(montage, p2, max_tokens=500) for _ in range(stichproben)]

    with ThreadPoolExecutor(max_workers=2) as pool:
        if verwende_gegenprobe:
            f1 = pool.submit(rufe_prim)
            f2 = pool.submit(rufe_cross)
            prim_probe = f1.result()
            cross_probe = f2.result()
        else:
            prim_probe = rufe_prim()
            cross_probe = []

    def prim_deuten(text: str) -> tuple[dict | None, str, str | None, int | None]:
        if text.startswith("[FEHLER]"):
            return None, text, ja_nein(text), None
        obj = json_aus(text)
        ant = str((obj or {}).get("antwort") or text)
        jn = (obj or {}).get("ja_nein")
        if jn not in ("ja", "nein", "unklar"):
            jn = ja_nein(ant)
        return obj, ant, jn, (zahl_aus(ant) if zaehlfrage else None)

    prim_aus = []
    for ant, tok in prim_probe:
        obj, clean, jn, zahl = prim_deuten(ant)
        prim_aus.append({"roh": ant, "obj": obj, "text": clean, "ja_nein": jn, "zahl": zahl, "tokens": tok})
    cross_aus = []
    for ant, tok in cross_probe:
        fehler = ant.startswith("[FEHLER]")
        cross_aus.append({"roh": ant, "ja_nein": None if fehler else ja_nein(ant),
                          "zahl": None if fehler else (zahl_aus(ant) if zaehlfrage else None),
                          "tokens": tok})

    def mehrheit(werte: list, erlaubt=None):
        from collections import Counter
        werte = [w for w in werte if w is not None and (erlaubt is None or w in erlaubt)]
        if not werte:
            return None
        gezaehlt = Counter(werte).most_common()
        if len(gezaehlt) > 1 and gezaehlt[0][1] == gezaehlt[1][1]:
            return None
        return gezaehlt[0][0]

    if zaehlfrage:
        pm = mehrheit([a["zahl"] for a in prim_aus])
        cm = mehrheit([a["zahl"] for a in cross_aus]) if verwende_gegenprobe else None
    else:
        pm = mehrheit([a["ja_nein"] for a in prim_aus], ("ja", "nein", "unklar"))
        if pm == "unklar":
            pm = None
        cm = (mehrheit([a["ja_nein"] for a in cross_aus], ("ja", "nein", "unklar"))
              if verwende_gegenprobe else None)
        if cm == "unklar":
            cm = None

    regionen_ok = True
    regionen = []
    for a in prim_aus:
        for box in ((a["obj"] or {}).get("regionen") or []):
            try:
                rx, ry, rw, rh = [float(v) for v in box]
                if rw <= 0 or rh <= 0 or ry < -2 or ry + rh > bH + 2:
                    regionen_ok = False
                    continue
                if rx >= bW - 8:  # Modell rechnet im ganzen Montagebild statt im HD-Teil
                    rx -= (bW + 8)
                if -16 <= rx < 0:  # Box beginnt im Trennstreifen: auf 0 schieben
                    rw += rx
                    rx = 0
                if rx < -2 or rx + rw > bW + 2 or rw <= 0:
                    regionen_ok = False
                    continue
                regionen.append([int(rx), int(ry), int(rw), int(rh)])
            except (TypeError, ValueError):
                regionen_ok = False

    tokens = sum(a["tokens"] for a in prim_aus) + sum(a["tokens"] for a in cross_aus)
    antwort1 = prim_aus[0]["roh"] if prim_aus else ""
    belege = {"montage": str(montage), "primary": PRIMARY, "primary_antwort": antwort1,
              "primary_stichproben": [a["roh"][:600] for a in prim_aus],
              "cross": CROSS if verwende_gegenprobe else None,
              "cross_antwort": cross_aus[0]["roh"] if cross_aus else "",
              "cross_stichproben": [a["roh"][:400] for a in cross_aus],
              "stichproben": stichproben, "tokens": tokens, "raumkatalog": beschr,
              "katalog_abgleich": (daten or {}).get("katalog_abgleich"),
              "magenta_anteil": (daten or {}).get("magenta_anteil")}
    if all((a["roh"] or "").startswith("[FEHLER]") for a in prim_aus):
        return ergebnis("unklar", None, dict(belege, status_text="primaeres Modell nicht erreichbar"))
    if not regionen_ok:
        return ergebnis("unklar", None, dict(
            belege, antwort=prim_aus[0]["text"], ja_nein=pm or "unklar",
            status_text="primaeres Modell nannte eine Region ausserhalb des Bildes (Halluzinationssignal)"))

    anzahl = None
    if pm is None:
        status, text = "unklar", "primaeres Modell ohne klare Mehrheit (%d Stichproben)" % stichproben
    elif zaehlfrage:
        anzahl = pm
        if verwende_gegenprobe:
            if cm == pm:
                status, text = "bestanden", "Zaehlung einig: %d" % pm
            else:
                status, text = "unklar", "Zaehlung uneinig: primaer=%s, gegenprobe=%s" % (pm, cm)
        else:
            status, text = "bestanden", "nur primaer: Zahl %s" % pm
    elif verwende_gegenprobe:
        if cm == pm:
            status, text = "bestanden", "beide Modelle einig: " + pm
        else:
            status, text = "unklar", "keine Einigkeit: primaer=%s, gegenprobe=%s" % (pm, cm)
    else:
        status, text = "bestanden", "nur primaer: " + pm

    haupt_text = next((a["text"] for a in prim_aus if (a["zahl"] if zaehlfrage else a["ja_nein"]) == pm),
                      prim_aus[0]["text"] if prim_aus else "")
    extra = dict(belege, antwort=haupt_text, ja_nein=None if zaehlfrage else pm,
                 ja_nein_gegenprobe=cm if not zaehlfrage else None, regionen=regionen,
                 status_text=text, anzahl=anzahl)
    if req.get("erwartung") and status == "bestanden" and not zaehlfrage and pm != req["erwartung"]:
        extra["erwartung_widerspruch"] = True
    return ergebnis(status, None, extra)


def cmd_gate(args) -> int:
    if args.anfrage:
        req = json.loads(Path(args.anfrage).read_text())
    else:
        if not args.issue or not args.raum or not args.fenster or not args.frage:
            print("gate braucht --issue --raum --fenster x,y,w,h --frage (oder anfrage.json)", file=sys.stderr)
            return 4
        req = {"issue": args.issue, "raum": args.raum,
               "fenster": [int(v) for v in args.fenster.split(",")],
               "frage": args.frage}
        if getattr(args, "sicht", None):
            req["sicht"] = args.sicht
        if getattr(args, "erwartung", None):
            req["erwartung"] = args.erwartung
        if getattr(args, "ersatzpaar_ok", False):
            req["ersatzpaar_ok"] = True
        if getattr(args, "ohne_gegenprobe", False):
            req["ohne_gegenprobe"] = True
    code, ergebnis = gate(req)
    print(json.dumps(ergebnis, ensure_ascii=False, indent=1))
    return code


KALIBRIER = (
    # (Name, Sichtordner, (a_name, b_name), Fenster, Soll)
    ("63_positiv", "63", ("8bit.png", "hd.png"), (500, 560, 300, 220), "ja"),
    ("24_negativ", "24", ("8bit.png", "hd.png"), (500, 560, 300, 220), "nein"),
    ("15_negativ", "15", ("8bit.png", "hd.png"), (500, 560, 300, 220), "nein"),
)


def cmd_kalibrieren(args) -> int:
    """Echte Kontrollen: 63 traegt den gemessenen weissen Block (11,7 % weisse
    Pixel im HD-Ausschnitt, 0 % im 8-Bit), 24 und 15 sind unauffaellige Paare.
    Beide Modelle muessen das auseinanderhalten."""
    ordner = OUT / "kalibrierung"
    ordner.mkdir(parents=True, exist_ok=True)
    frage = ("Links ist das 8-Bit-Original (8-BIT), rechts die HD-Fassung (HD), gleicher "
             "Ausschnitt. Frage: Ist im HD-Bild rechts eine Flaeche reinweiss, die im linken "
             "8-Bit-Bild an derselben Stelle nicht weiss ist (z.B. grau oder dunkel)?")
    ergebnisse, ok = [], True
    for name, ordner_name, (a_name, b_name), fenster, soll in KALIBRIER:
        basis = SICHT / ordner_name
        if not (basis / b_name).exists():
            print("Kalibrierbasis fehlt: %s/%s" % (basis, b_name))
            return 4
        bild = ordner / ("%s.png" % name)
        x, y, w, h = fenster
        a = Image.open(basis / a_name).convert("RGB").crop((x, y, x + w, y + h))
        b = Image.open(basis / b_name).convert("RGB").crop((x, y, x + w, y + h))
        if w < 400:
            a = a.resize((w * 2, h * 2), Image.Resampling.NEAREST)
            b = b.resize((w * 2, h * 2), Image.Resampling.NEAREST)
        W, H = montage_aus_bildern(a, b, bild, a.size[0], a.size[1])
        p1 = ("Das Bild zeigt links das 8-Bit-Original (8-BIT) und rechts die HD-Fassung (HD) "
              "desselben Ausschnitts.\n" + frage +
              "\nAntworte NUR mit JSON: "
              '{"antwort":"...","ja_nein":"ja|nein|unklar","regionen":[[x,y,w,h]],"konfidenz":0.0}'
              " (regionen im rechten HD-Bildteil, 0..%d, 0..%d)" % (W, H))
        def mehrheit_ja(werte):
            from collections import Counter
            werte = [w for w in werte if w in ("ja", "nein")]
            if not werte:
                return None
            c = Counter(werte).most_common()
            return None if (len(c) > 1 and c[0][1] == c[1][1]) else c[0][0]

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(lambda: [frage_cc(PRIMARY, bild, p1, 600) for _ in range(3)])
            f2 = pool.submit(lambda: [frage_gegenprobe(bild, frage + " Antworte in genau einer "
                               "Zeile: JA oder NEIN, danach hoechstens ein Satz.", 500)
                                      for _ in range(3)])
            prim_res = f1.result()
            cross_res = f2.result()
        j1 = mehrheit_ja([
            ((json_aus(a) or {}).get("ja_nein")
             or ja_nein((json_aus(a) or {}).get("antwort") or a)) for a, _ in prim_res])
        j2 = mehrheit_ja([ja_nein(a) for a, _ in cross_res])
        t1 = sum(t for _, t in prim_res)
        t2 = sum(t for _, t in cross_res)
        a1 = prim_res[0][0]
        a2 = cross_res[0][0]
        gut = (j1 == soll and j2 == soll)
        ok = ok and gut
        ergebnisse.append({"kontrolle": name, "soll": soll, "primary": j1, "cross": j2,
                           "ok": gut, "primary_antwort": a1[:300], "cross_antwort": a2[:300],
                           "tokens": t1 + t2, "bild": str(bild)})
        print("%-10s soll=%-4s primary=%-4s cross=%-4s %s" % (
            name, soll, j1, j2, "OK" if gut else "FAIL"))
    (ordner / "ergebnis.json").write_text(json.dumps(ergebnisse, ensure_ascii=False, indent=1))
    print("Kalibrierung:", "BESTANDEN" if ok else "DURCHGEFALLEN", "->", ordner / "ergebnis.json")
    return 0 if ok else 1


def beschreibe_bild(modell: str, bild: Path, frage: str, max_tokens: int = 300) -> str:
    return frage_cc(modell, bild, frage, max_tokens=max_tokens)[0]


def cmd_beschreiben(args) -> int:
    text = beschreibe_bild(args.modell, Path(args.bild), args.frage)
    print(text)
    return 0 if text and not text.startswith("[FEHLER]") else 4


KATALOG_FRAGE = (
    "Beschreibe diesen Spielhintergrund in einem Satz (max 20 Woerter). Nenne: Innenraum oder "
    "Aussen, ob Wasser/Meer zu sehen ist, ob Figuren im Bild stehen, ob es ein Menue oder Logo "
    "ist. Antworte NUR mit JSON: "
    '{"beschreibung":"...","wasser":"ja|nein","figuren":"ja|nein",'
    '"kategorie":"innen|aussen|menue|panorama"}'
)


def cmd_katalog(args) -> int:
    ordner = Path(args.ordner)
    ziel = Path(args.ziel)
    fertig = {}
    if ziel.exists():
        for zeile in ziel.read_text(encoding="utf-8", errors="replace").splitlines():
            teile = zeile.split(";")
            if teile and teile[0].startswith("raum_"):
                fertig[teile[0]] = zeile
    bilder = sorted(ordner.glob("raum_*.png"))
    offen = [b for b in bilder if b.stem not in fertig]
    print("Katalog: %d Bilder, %d fertig, %d offen" % (len(bilder), len(fertig), len(offen)))

    def eine(bild: Path) -> str:
        text = beschreibe_bild(PRIMARY, bild, KATALOG_FRAGE, max_tokens=300)
        obj = json_aus(text) or {}
        beschreibung = (obj.get("beschreibung") or "").replace("\n", " ").replace(";", ",").strip()
        if not beschreibung:
            return bild.stem + ";" + text.replace("\n", " ").replace(";", ",")[:120] + ";wasser=nein;figuren=nein;kategorie=innen"
        return "%s;%s;wasser=%s;figuren=%s;kategorie=%s" % (
            bild.stem, beschreibung, obj.get("wasser") or "nein", obj.get("figuren") or "nein",
            obj.get("kategorie") or "innen")

    with ThreadPoolExecutor(max_workers=4) as pool, open(ziel, "a", encoding="utf-8") as f:
        for zeile in pool.map(eine, offen):
            f.write(zeile + "\n")
            f.flush()
    print("geschrieben:", ziel)
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Vision-Abnehmer COMI HD")
    sub = p.add_subparsers(dest="modus", required=True)
    g = sub.add_parser("gate", help="Sichtfrage pruefen und beantworten")
    g.add_argument("anfrage", nargs="?")
    g.add_argument("--issue")
    g.add_argument("--raum")
    g.add_argument("--fenster")
    g.add_argument("--frage")
    g.add_argument("--sicht")
    g.add_argument("--erwartung", choices=("ja", "nein"))
    g.add_argument("--ersatzpaar-ok", action="store_true", dest="ersatzpaar_ok")
    g.add_argument("--ohne-gegenprobe", action="store_true")
    g.set_defaults(fn=cmd_gate)
    k = sub.add_parser("kalibrieren", help="Positiv-/Negativkontrolle der Modelle")
    k.set_defaults(fn=cmd_kalibrieren)
    b = sub.add_parser("beschreiben", help="ein Bild beschreiben")
    b.add_argument("bild")
    b.add_argument("frage")
    b.add_argument("--modell", default=PRIMARY)
    b.set_defaults(fn=cmd_beschreiben)
    ka = sub.add_parser("katalog", help="Raumbilder beschreiben -> raumliste.csv")
    ka.add_argument("ordner")
    ka.add_argument("ziel")
    ka.set_defaults(fn=cmd_katalog)
    args = p.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
