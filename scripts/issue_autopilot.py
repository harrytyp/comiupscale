#!/usr/bin/env python3
"""Autopilot: arbeitet die offenen COMI-HD-Issues nacheinander per opencode-Delegation ab.

Pro Issue: Briefing schreiben, warten bis kein anderer opencode-Lauf aktiv ist,
`scripts/delegate.sh` blockierend ausfuehren, Ergebnis-Gate pruefen, weiter.
Jeder Lauf schreibt seine eigene Marke nach /opt/data/data/agent-runs/done/,
die der Cron-Job 'opencode Delegation Report' prueft und meldet.

Stoppen: Datei autopilot/STOP anlegen (der laufende Auftrag endet noch).
Wiederaufnahme: einfach neu starten, erledigte Issues stehen in done.json.
Die Queue wird zur Laufzeit aus den offenen GitHub-Issues gebildet
(`gh issue list --state open`), erledigte Nummern aus done.json abgezogen.
state.json (Orchestrator-Stand in BASE) wird von diesem Skript nur gelesen,
nie geschrieben.

Abfragen (starten keinen Delegaten, schreiben state.json nicht):
  python3 scripts/issue_autopilot.py --queue     offene Queue-Nummern (eine pro Zeile)
  python3 scripts/issue_autopilot.py --dry-run   Queue zaehlen und loggen, nichts starten
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path("/opt/data/local/comi-hd-repo")
BASE = Path("/opt/data/projects/comi-hd/autopilot")
STATE = BASE / "state.json"
DONE = BASE / "done.json"
STOP = BASE / "STOP"
DELEGATE = Path("/opt/data/scripts/delegate.sh")
REPORT = Path("/opt/data/data/agent-runs/done")

# Reihenfolge: Codefehler zuerst, Asset-/Performance-Themen zuletzt.
# PRIORITY ist nur die bisherige Reihenfolge der bekannten Issues, keine Queue:
# Die Queue-Mitgliedschaft kommt ausschliesslich aus `gh issue list --state open`
# minus done.json. Bekannte offene Issues behalten ihre PRIORITY-Reihenfolge,
# neue offene Issues folgen in der gh-Reihenfolge dahinter, PERF immer zuletzt.
# 38: widerlegt, siehe BEFUND_38.md
PRIORITY = [39, 31, 34, 28, 37, 35, 32, 29, 27, 26, 20, 16, 15, 4, 8, 22, 24, 25, 30, 21, 14, 13, 11, 9]
PERF = {9, 11, 13, 14}

COMMON = """
## Werkzeuge (gelten fuer alle Auftraege)

Build mit Fenster (X11 + PNG). Diesen benutzen, nicht neu konfigurieren, kein neues
Build-Verzeichnis, keine zusaetzlichen Flags, `-j1` (der Rechner hat wenig freien Speicher,
ein `-j4` kann den OOM-Killer ausloesen):
```
cd /opt/data/local/comi-hd-repo/scummvm/fork/build-x11 && make -j1
```
Lauf mit Steuerung ueber FIFO (`click x y`, `gclick`, `rclick`, `inv`, `close`, `useobj N`,
`room N`, `dump`):
```
FIFO=/opt/data/tmp/jev_cmd.fifo
rm -f $FIFO && mkfifo $FIFO
cd <arbeitsverzeichnis>
JEV_CMD_FIFO=$FIFO HD_STATE_LOG=1 HD_CAPTURE_ROOM=<raum> \\
  /opt/data/local/comi-hd-repo/scummvm/fork/build-x11/scummvm \\
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game comi
# ein Kommando pro Frame: echo "room 87" > $FIFO
```
Weitere Variablen: `HD_EXIT_AFTER=<n>`, `HD_DUMP_SEQ=1` (Framedumps), `HD_CAPTURE_ROOM`,
`HD_LOAD_SLOW_MS`, `HD_CURSOR_OBJ`, `HD_CURSOR_HOLD`, `HD_STATE_LOG`.
Logs: `hd_state.log` im Arbeitsverzeichnis, stderr fuer `warning()`.

## Randbedingungen

- Nur ein ScummVM-Prozess gleichzeitig; Zeitlimits mit `timeout -k 5`, sonst ueberlebt der Prozess.
- Nichts loeschen. Keine Assets aendern ohne Messbeleg davor und danach. Kein neues
  Build-Verzeichnis, keine Varianten-Flags.
- Logs, Befunde und Bilder nach `reports/konform/issue<N>/`.
- Committen mit `git -c user.name=harrytyp -c user.email=125975248+harrytyp@users.noreply.github.com`,
  nur `main`, **nicht pushen**. Das Issue **nicht schliessen**.
- Ergebnis ist entweder ein committeter Fix mit Zahlen vorher/nachher oder eine Liste der
  geprueften Kandidaten mit Ergebnissen in `reports/konform/BEFUND_<N>.md`. Keine Vermutungen.
- Bei Sichtfehlern zusaetzlich ein beschriftetes Vorher/Nachher-Bild ablegen
  (`reports/konform/issue<N>/vergleich.png`), damit ein Mensch den Fix pruefen kann.
"""

PERF_NOTE = """
## Zusatz bei Performance-Issues

Erst Baseline messen (FRAME-TIMING im Log, 30-Frame-Fenster), dann **eine** Aenderung, dann
erneut messen. Nur behalten, wenn die Zahl besser wird; sonst zuruecknehmen und das im Befund
schreiben. Keine Sammelaenderung, keine neuen Messinstrumente.
"""


def log(msg: str) -> None:
    stamp = time.strftime("%H:%M:%S")
    line = f"[{stamp}] {msg}"
    print(line, flush=True)
    with (BASE / "autopilot.log").open("a") as f:
        f.write(line + "\n")


def load_state() -> dict:
    """Orchestrator-Stand (state.json) nur lesen, nie schreiben.

    `done` wird hier bewusst nicht angelegt oder zurueckgeschrieben: der
    Queue-Fortschritt steht in done.json (siehe load_done/save_done).
    """
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {}


def load_done() -> dict:
    """Erledigte Issues aus done.json laden (getrenntes Register fuer die Queue).

    Kanonisches Format: Objekt ``{"65": {...}, ...}`` wie frueher ``state["done"]``.
    Toleriert werden auch ``{"done": {...}}`` und eine reine Nummernliste
    ``[65, ...]``, damit ein manueller Testeintrag in jeder dieser Formen wirkt.
    Fehlende Datei = noch nichts erledigt.
    """
    if not DONE.exists():
        return {}
    try:
        data = json.loads(DONE.read_text())
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"done.json ({DONE}) kann nicht gelesen werden: {exc}") from exc
    done: dict = {}
    if isinstance(data, dict):
        nested = data.get("done")
        if isinstance(nested, dict):
            done.update(nested)
        elif isinstance(nested, list):
            for n in nested:
                done[str(n)] = {}
        for key, value in data.items():
            if key != "done":
                done[key] = value
        return done
    if isinstance(data, list):
        return {str(n): {} for n in data}
    raise RuntimeError(f"done.json ({DONE}) hat unerwartetes Format (Objekt oder Liste erwartet)")


def save_done(done: dict) -> None:
    """Fortschritt nur in done.json schreiben, nie in state.json."""
    BASE.mkdir(parents=True, exist_ok=True)
    DONE.write_text(json.dumps(done, indent=1, ensure_ascii=False) + "\n")


def gh_bin() -> str:
    """`gh` finden: PATH zuerst, sonst ~/.local/bin (liegt in dieser Umgebung
    ausserhalb des PATH mancher Shells). Ist auch dort nichts, bleibt es bei
    "gh" und der Aufruf scheitert unten mit Klartext statt einer erfundenen Liste."""
    found = shutil.which("gh")
    if found:
        return found
    candidate = Path.home() / ".local" / "bin" / "gh"
    return str(candidate) if candidate.exists() else "gh"


def fetch_open_issues() -> list[tuple[int, str]]:
    """Offene GitHub-Issues zur Laufzeit holen. Scheitert `gh`, klar abbrechen,
    statt eine Liste zu erfinden."""
    cmd = [gh_bin(), "issue", "list", "--repo", "harrytyp/comiupscale",
           "--state", "open", "--limit", "100", "--json", "number,title"]
    try:
        out = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=120)
    except FileNotFoundError as exc:
        raise RuntimeError(
            f"'gh' nicht gefunden ({exc}); Queue kann nicht aus GitHub gebildet werden, "
            "keine Liste erfunden") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"'{' '.join(cmd)}' Zeitueberschreitung; keine Liste erfunden") from exc
    if out.returncode != 0:
        raise RuntimeError(
            f"'{' '.join(cmd)}' fehlgeschlagen (rc={out.returncode}): "
            f"{out.stderr.strip()[:500]}; keine Liste erfunden")
    try:
        data = json.loads(out.stdout)
    except ValueError as exc:
        raise RuntimeError(f"gh-Ausgabe ist kein JSON: {exc}; keine Liste erfunden") from exc
    if not isinstance(data, list):
        raise RuntimeError("gh-Ausgabe ist keine Liste; keine Liste erfunden")
    issues: list[tuple[int, str]] = []
    for item in data:
        if not isinstance(item, dict) or not isinstance(item.get("number"), int):
            raise RuntimeError(f"gh-Ausgabe ohne gueltige Issue-Nummer: {item!r}; keine Liste erfunden")
        issues.append((item["number"], str(item.get("title", ""))))
    return issues


def build_queue(done: dict | None = None) -> list[int]:
    """Queue = offene GitHub-Issues minus done.json, sortiert nach bisheriger Regel:
    bekannte Code-Issues zuerst (PRIORITY), neue offene dahinter, PERF zuletzt."""
    if done is None:
        done = load_done()
    done_nums: set[int] = set()
    for key in done:
        try:
            done_nums.add(int(key))
        except (TypeError, ValueError):
            continue
    open_issues = fetch_open_issues()
    remaining = {n for n, _title in open_issues if n not in done_nums}
    known = [n for n in PRIORITY if n in remaining and n not in PERF]
    unknown = [n for n, _t in open_issues
               if n in remaining and n not in PRIORITY and n not in PERF]
    perf = ([n for n in PRIORITY if n in remaining and n in PERF]
            + [n for n, _t in open_issues if n in remaining and n not in PRIORITY and n in PERF])
    return known + unknown + perf


def issue(n: int) -> tuple[str, str]:
    out = subprocess.run(
        [gh_bin(), "issue", "view", str(n), "--json", "title,body"],
        cwd=REPO, capture_output=True, text=True, timeout=120,
    )
    if out.returncode != 0:
        raise RuntimeError(f"gh issue view {n} failed: {out.stderr[:300]}")
    d = json.loads(out.stdout)
    return d["title"], d["body"]


def gh(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([gh_bin(), *args], cwd=REPO, capture_output=True, text=True, timeout=120)


def other_opencode_active() -> list[str]:
    out = subprocess.run(["pgrep", "-af", "opencode run"], capture_output=True, text=True)
    return [l for l in out.stdout.splitlines() if l.strip()]


def kill_strays() -> None:
    subprocess.run(["pkill", "-9", "-f", "fork/build-x11/scummvm"], check=False)


def head() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()


def write_briefing(n: int, title: str, body: str) -> Path:
    txt = [f"# Auftrag: Issue #{n} - {title}\n",
           f"Repo: `/opt/data/local/comi-hd-repo`, Branch `main`. ScummVM-Fork mit HD-Remake von COMI.",
           "Das Issue ist der Auftrag; der Text unten ist die gemeldete Beobachtung.",
           "\n## Issue-Text (Quelle: GitHub)\n", body.strip(), "\n## Aufgabe\n",
           "1. Ursache im Code belegen, nicht vermuten. Bei unklarer Lage zuerst messen oder Logging",
           "   ergaenzen, dann deuten.",
           "2. Einen Fix bauen, der nur dieses Issue adressiert.",
           "3. Mit Zahlen vorher/nachher belegen (Logzeilen, Pixelvergleich, Frame-Zahlen).",
           "4. Committen (siehe Randbedingungen), Befund nach `reports/konform/BEFUND_%d.md`." % n,
           COMMON]
    if n in PERF:
        txt.append(PERF_NOTE)
    txt += ["\n## Abschlussmeldung\n",
            "Was belegt ist, welche Datei:Zeile geaendert wurde, welche Zahlen vorher/nachher,",
            "und was offen bleibt. Kein Selbstbericht ueber den Arbeitsweg."]
    path = REPO / f"briefing-{n}.md"
    path.write_text("\n".join(txt) + "\n")
    return path


def mem_available_mb() -> int:
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    return 0


def wait_for_free_slot(limit_min: int = 480) -> bool:
    """Wartet nur, wenn der Speicher wirklich knapp ist. Andere opencode-Laeufe in
    fremden Repos sind kein Hindernis: eigener Baum, eigene Objekte, eigene Messung."""
    waited = 0
    while True:
        if STOP.exists():
            return False
        avail = mem_available_mb()
        active = other_opencode_active()
        if avail >= 400:
            if active:
                log(f"starte parallel zu {len(active)} fremden opencode-Lauf(en), {avail} MB frei")
            return True
        if waited % 60 == 0:
            log(f"warte: nur {avail} MB verfuegbar ({len(active)} fremde Laeufe, {waited // 60} min)")
        if waited >= limit_min * 60:
            log("Speicher nicht frei geworden, breche ab")
            return False
        time.sleep(30)
        waited += 30


def run_issue(n: int, done: dict) -> None:
    title, body = issue(n)
    brief = write_briefing(n, title, body)
    log(f"#{n} start: {title}")
    before = head()
    kill_strays()
    t0 = time.time()
    proc = subprocess.run(["bash", str(DELEGATE), str(REPO), str(brief)],
                          capture_output=True, text=True, timeout=5400)
    dur = int(time.time() - t0)
    after = head()
    marker = sorted(REPORT.glob(f"comi-hd-repo_*.done"))
    befund = sorted((REPO / "reports/konform").glob(f"**/BEFUND_{n}*.md"))
    vergleich = list((REPO / "reports/konform").glob(f"**/vergleich*.png"))
    done[str(n)] = {
        "title": title,
        "rc": proc.returncode,
        "seconds": dur,
        "head_before": before,
        "head_after": after,
        "committed": before != after,
        "befund": [str(p.relative_to(REPO)) for p in befund][-2:],
        "vergleich": [str(p.relative_to(REPO)) for p in vergleich][-2:],
        "marker": marker[-1].stem if marker else None,
    }
    save_done(done)
    log(f"#{n} fertig: rc={proc.returncode} {dur//60}min commit={'ja' if before != after else 'nein'}")


def finish_marker(reason: str, done: dict, total: int) -> None:
    """Marke fuer den Report-Job schreiben, damit Ende/Abbruch im Chat ankommt."""
    lines = [f"project=comi-autopilot",
             f"workdir={REPO}",
             f"ts={time.strftime('%Y%m%d-%H%M%S')}",
             f"rc=0" if reason == "Queue leer" else "rc=1",
             f"done={DONE}",
             f"status=---",
             f"Autopilot beendet: {reason}",
             f"Issues erledigt: {len(done)} von {total}"]
    def _num(kv: tuple) -> int:
        try:
            return int(kv[0])
        except (TypeError, ValueError):
            return 0

    for n, d in sorted(done.items(), key=_num):
        if isinstance(d, dict) and "error" in d:
            lines.append(f"#{n} Fehler: {str(d['error'])[:100]}")
        elif isinstance(d, dict):
            lines.append(f"#{n} rc={d.get('rc')} commit={'ja' if d.get('committed') else 'nein'}")
        else:
            lines.append(f"#{n} erledigt (Eintrag aus done.json)")
    (REPORT / f"comi-autopilot_{time.strftime('%Y%m%d-%H%M%S')}.done").write_text("\n".join(lines) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="COMI-Issue-Autopilot (Queue aus offenen GitHub-Issues)")
    parser.add_argument("--queue", action="store_true",
                        help="nur die Queue-Nummern ausgeben (eine pro Zeile), nichts starten")
    parser.add_argument("--dry-run", action="store_true",
                        help="Queue bilden und die gezaehlte Zahl loggen, keinen Delegaten starten")
    args = parser.parse_args(argv)
    BASE.mkdir(parents=True, exist_ok=True)

    if args.queue:
        try:
            queue = build_queue()
        except RuntimeError as exc:
            print(f"FEHLER: {exc}", file=sys.stderr)
            return 1
        for n in queue:
            print(n)
        return 0

    load_state()  # Orchestrator-Stand nur lesen; geschrieben wird nur done.json (save_done)
    try:
        done = load_done()
        queue = build_queue(done)
    except RuntimeError as exc:
        print(f"FEHLER: {exc}", file=sys.stderr)
        log(f"FEHLER: {exc} Abbruch, keine Queue erfunden")
        return 1

    if args.dry_run:
        log(f"dry-run: {len(queue)} offene Issues in Queue (done.json abgezogen), "
            f"kein Delegate gestartet: {queue}")
        return 0

    reason = "Queue leer"
    for n in queue:
        if str(n) in done:
            continue
        if STOP.exists():
            log("STOP-Datei gefunden, ende")
            reason = "STOP"
            finish_marker(reason, done, len(queue))
            return 0
        if not wait_for_free_slot():
            reason = "kein freier Slot"
            finish_marker(reason, done, len(queue))
            return 0
        try:
            run_issue(n, done)
        except Exception as exc:  # ein Issue darf die Kette nicht beenden
            log(f"#{n} Fehler: {exc}")
            done[str(n)] = {"error": str(exc)}
            save_done(done)
    log("Queue leer")
    finish_marker(reason, done, len(queue))
    return 0


if __name__ == "__main__":
    sys.exit(main())
