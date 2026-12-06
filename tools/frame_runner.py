#!/usr/bin/env python3
"""Ein-Bild-Laufbahn: Spiel bis zu einem Zustand, genau ein HD- und ein 8-Bit-Bild.

Aufruf ueber tools/frame_runner.sh <raum> <slot> <frame> <ausgabe>.

Der Lauf laedt den Spielstand <slot>, wartet auf den HD-Hintergrund von <raum> und
schreibt beim ersten Bild nach <frame> Spielbildern ab Raumeintritt genau ein Paar
(h00000.ppm = HD-Komposit, r00000.ppm = 8-Bit-Vorlage). Danach beendet sich das Spiel
ueber HD_EXIT_AFTER_SHOTS=1. Fester Zeitschritt (HD_FIXED_DELTA=20) macht den
Aufnahmezeitpunkt reproduzierbar. Kein Cursor, kein Ton (SDL_AUDIODRIVER=dummy).

Alle vier Zeitabschnitte stehen mit Zeitstempel im Log <ausgabe>.log:
Start, Fenster offen, erstes HD-Bild, erster Dump, Prozessende.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT_BIN = REPO / "scummvm/fork/build-x11/scummvm"
FALLBACK_BIN = Path("/opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm")
DEFAULT_INI = Path("/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini")
DEFAULT_GAME = Path("/opt/data/local/comi-hd-repo/game")
DEFAULT_SAVES = Path("/opt/data/local/comi-hd-repo/release/linux/saves")

WIN_RE = re.compile(r"^\s*(0x[0-9a-fA-F]+)")


def list_windows(display):
    env = dict(os.environ, DISPLAY=display)
    try:
        out = subprocess.run(["xwininfo", "-root", "-tree"], env=env,
                             capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return set()
    return {m.group(1).lower() for line in out.splitlines()
            if (m := WIN_RE.match(line))}


class Log:
    def __init__(self, path):
        self._f = open(path, "w", encoding="utf-8", errors="replace")
        self._lock = threading.Lock()
        self.t0 = time.monotonic()
        self.marks = {}

    def elapsed(self):
        return time.monotonic() - self.t0

    def write(self, text, stamp=True):
        with self._lock:
            if stamp:
                self._f.write("+%8.3fs %s\n" % (self.elapsed(), text.rstrip("\n")))
            else:
                self._f.write(text.rstrip("\n") + "\n")
            self._f.flush()

    def mark(self, name, detail=""):
        t = self.elapsed()
        if name not in self.marks:
            self.marks[name] = t
        self.write("FRAME_RUNNER %-10s t=%.3f %s" % (name, t, detail))

    def close(self):
        self._f.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raum", type=int)
    ap.add_argument("slot", type=int)
    ap.add_argument("frame", type=int, help="Spielbilder ab Raumeintritt")
    ap.add_argument("ausgabe", help="Zielpfad des HD-Bildes (.ppm)")
    args = ap.parse_args()

    if args.frame < 1:
        ap.error("frame muss mindestens 1 sein")

    binary = Path(os.environ.get("SCUMMVM_BIN", DEFAULT_BIN))
    if not binary.exists() and FALLBACK_BIN.exists():
        binary = FALLBACK_BIN
    if not binary.exists():
        ap.error("ScummVM-Binary fehlt: %s (SCUMMVM_BIN setzen)" % binary)
    ini = Path(os.environ.get("SCUMMVM_INI", DEFAULT_INI))
    game = Path(os.environ.get("SCUMMVM_GAME", DEFAULT_GAME))
    saves = Path(os.environ.get("FRAME_RUNNER_SAVES", DEFAULT_SAVES))
    display = os.environ.get("DISPLAY", ":97")
    delta = int(os.environ.get("HD_FIXED_DELTA", "20"))
    timeout = int(os.environ.get("FRAME_RUNNER_TIMEOUT", "90"))

    hd_path = Path(args.ausgabe)
    if hd_path.suffix.lower() != ".ppm":
        hd_path = hd_path.with_name(hd_path.name + ".ppm")
    ref_path = hd_path.with_name(hd_path.stem + "_8bit.ppm")
    log_path = hd_path.with_name(hd_path.name + ".log")
    hd_path.parent.mkdir(parents=True, exist_ok=True)

    tmp = Path(tempfile.mkdtemp(prefix="framerunner."))
    dumps = tmp / "dumps"
    dumps.mkdir()

    ms = args.frame * delta
    env = dict(os.environ)
    env.update({
        "DISPLAY": display,
        "SDL_AUDIODRIVER": "dummy",
        "HD_FIXED_DELTA": str(delta),
        "HD_LOAD_SLOT": str(args.slot),
        "HD_CAPTURE_ROOM": str(args.raum),
        "HD_DUMP_SEQ": "1",
        "HD_CAPTURE_TIME": "1",
        "HD_CAPTURE_MS": str(ms),
        "HD_CAPTURE_SKIP_MS": str(max(1, ms - 1)),
        "HD_EXIT_AFTER_SHOTS": "1",
        "HD_EXIT_AFTER": "1000000",
        "HD_DUMP_DIR": str(dumps),
    })
    for k in ("HD_DUMP_CURSOR", "HD_DUMP_AT", "HD_STATE_LOG"):
        env.pop(k, None)

    cmd = [str(binary), "--config=" + str(ini), "--savepath=" + str(saves),
           "--path=" + str(game), "comi"]

    log = Log(log_path)
    log.mark("START", "raum=%d slot=%d frame=%d delta=%dms ms=%d" %
             (args.raum, args.slot, args.frame, delta, ms))
    log.write("FRAME_RUNNER CMD " + " ".join(cmd), stamp=False)

    known = list_windows(display)
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT)
    hd_re = re.compile(r"HD: loaded bg for room (\d+)")
    any_hd_re = re.compile(r"HD: (?:preloaded bg|loaded bg for room)")
    state = {"any_hd": False, "target_hd": False}

    def reader():
        for raw in proc.stdout:
            line = raw.decode("utf-8", "replace").rstrip("\n")
            log.write(line)
            m = hd_re.search(line)
            if m and int(m.group(1)) == args.raum and not state["target_hd"]:
                state["target_hd"] = True
                log.mark("HD_BILD", "room=%d" % args.raum)
            if any_hd_re.search(line) and not state["any_hd"]:
                state["any_hd"] = True
                log.mark("HD_GLOBAL", line.strip())

    th = threading.Thread(target=reader, daemon=True)
    th.start()

    win_seen = False
    dump_seen = False
    dump_files = None
    next_window = 0.0
    deadline = time.monotonic() + timeout
    while proc.poll() is None and time.monotonic() < deadline:
        t = time.monotonic()
        if not win_seen and t >= next_window:
            now = list_windows(display)
            if now - known:
                win_seen = True
                log.mark("WINDOW", "neu=%s" % ",".join(sorted(now - known)))
            next_window = t + 0.05
        if not dump_seen:
            hs = sorted(dumps.glob("h*.ppm"))
            rs = sorted(dumps.glob("r*.ppm"))
            frames = dumps / "frames.txt"
            if hs and rs and frames.exists() and frames.stat().st_size > 0:
                dump_seen = True
                dump_files = (hs[0], rs[0])
                log.mark("DUMP", "h=%s r=%s" % (hs[0].name, rs[0].name))
        time.sleep(0.02)

    timed_out = False
    if proc.poll() is None:
        timed_out = True
        proc.kill()
    rc = proc.wait()
    th.join(timeout=2)
    log.mark("END", "rc=%d%s" % (rc, " timeout" if timed_out else ""))

    if not dump_seen:
        # Nach dem Prozessende kann der Dump gerade fertig geworden sein.
        hs = sorted(dumps.glob("h*.ppm"))
        rs = sorted(dumps.glob("r*.ppm"))
        if hs and rs:
            dump_seen = True
            dump_files = (hs[0], rs[0])
            log.mark("DUMP", "h=%s r=%s" % (hs[0].name, rs[0].name))

    m = log.marks
    start = m.get("START", 0.0)
    win = m.get("WINDOW")
    hd = m.get("HD_BILD", m.get("HD_GLOBAL"))
    dump = m.get("DUMP")
    end = m.get("END", log.elapsed())
    sections = [
        ("start_fenster", start, win),
        ("fenster_hd_bild", win, hd),
        ("hd_bild_dump", hd, dump),
        ("dump_ende", dump, end),
    ]
    log.write("FRAME_RUNNER ABSCHNITTE", stamp=False)
    for name, a, b in sections:
        if a is None or b is None:
            log.write("FRAME_RUNNER   %-18s n/a" % name, stamp=False)
        else:
            log.write("FRAME_RUNNER   %-18s %.3fs" % (name, b - a), stamp=False)
    log.write("FRAME_RUNNER GESAMT %.3fs" % (end - start), stamp=False)

    ok = bool(dump_seen) and not timed_out and rc == 0
    if ok:
        shutil.copy2(dump_files[0], hd_path)
        shutil.copy2(dump_files[1], ref_path)
        for aux in ("frames.txt", "cam.txt"):
            src = dumps / aux
            if src.exists():
                shutil.copy2(src, hd_path.with_name(hd_path.name + "." + aux))
        log.write("FRAME_RUNNER AUSGABE hd=%s ref=%s" % (hd_path, ref_path), stamp=False)
    else:
        log.write("FRAME_RUNNER FEHLER kein vollstaendiger Dump (rc=%d timeout=%d)"
                  % (rc, int(timed_out)), stamp=False)
    log.close()
    shutil.rmtree(tmp, ignore_errors=True)

    print("log=%s" % log_path)
    if ok:
        print("hd=%s" % hd_path)
        print("ref=%s" % ref_path)
        for name, a, b in sections:
            if a is not None and b is not None:
                print("%s=%.3fs" % (name, b - a))
        print("gesamt=%.3fs" % (end - start))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
