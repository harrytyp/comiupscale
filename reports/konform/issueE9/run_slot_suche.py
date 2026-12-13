#!/usr/bin/env python3
"""E9 Slot-Suche: Slots 0..19 mit HD_LOAD_SLOT=n anfahren.

Je Lauf HD_DUMP_SEQ=1 HD_CAPTURE_ROOM=25 HD_TRACE_ARM=1 (ohne HD_CAPTURE_INV),
Dumps nur wenn room=25 und inv=0. Ausgelesen wird die letzte
'capture room=.. inv=..'-Zeile (gfx.cpp hd_trace-arm) aus dem Log.
Aufruf: python3 run_slot_suche.py [slot ...]   (Default 0..19)
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

LANE = Path("/opt/data/worktrees/comi-b")
BIN = LANE / "scummvm/fork/build-x11/scummvm"
INI = Path("/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini")
BASE = LANE / "reports/konform/issueE9/slots"
DUMPBASE = Path("/opt/data/projects/comi-hd/work/dumps/e9")
EXIT_AFTER = os.environ.get("E9_EXIT_AFTER", "160")
TIMEOUT = int(os.environ.get("E9_TIMEOUT", "70"))

cap_re = re.compile(r"capture room=(-?\d+) armed=(\d+) inv=(\d+) capInv=(\d+) hdCur=(-?\d+) comp=(\d+)x(\d+) shots=(\d+)")


def run_slot(slot: int):
    run = BASE / f"slot{slot:02d}"
    dumps = DUMPBASE / f"slot{slot:02d}"
    run.mkdir(parents=True, exist_ok=True)
    dumps.mkdir(parents=True, exist_ok=True)
    # Frische Dumps je Slot (Ordner ist neu/eindeutig je Slot; nichts hiervon ist ein Beleg-Archiv)
    for p in dumps.iterdir():
        if p.is_file():
            p.unlink()
    for name in ("game", "hd"):
        link = run / name
        target = Path("/opt/data/local/comi-hd-repo") / name
        if link.is_symlink():
            link.unlink()
        if not link.exists():
            link.symlink_to(target, target_is_directory=True)
    logpath = run / "run.log"
    env = dict(os.environ)
    env.update({
        "DISPLAY": ":99",
        "SDL_AUDIODRIVER": "dummy",
        "HD_LOAD_SLOT": str(slot),
        "HD_DUMP_SEQ": "1",
        "HD_DUMP_DIR": str(dumps),
        "HD_CAPTURE_ROOM": "25",
        "HD_TRACE_ARM": "1",
        "HD_EXIT_AFTER": EXIT_AFTER,
    })
    for k in ("HD_CAPTURE_INV", "HD_JUMP_ROOM", "HD_HIDE_UI", "HD_CAPTURE_TIME",
              "HD_CAPTURE_FRAME", "HD_FIXED_DELTA", "HD_EXIT_AFTER_SHOTS"):
        env.pop(k, None)
    cmd = [str(BIN), f"--config={INI}", "--path=game", "comi"]
    t0 = time.time()
    rc = None
    with open(logpath, "w") as log:
        try:
            rc = subprocess.run(cmd, cwd=run, env=env, stdout=log,
                                stderr=subprocess.STDOUT, timeout=TIMEOUT).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
    dauer = time.time() - t0
    text = logpath.read_text(errors="replace")
    caps = cap_re.findall(text)
    last = caps[-1] if caps else None
    any25inv0 = any(c[0] == "25" and c[2] == "0" for c in caps)
    loads = re.findall(r"HD_LOAD_SLOT=(\d+) -> (\d+) \(room (-?\d+)\)", text)
    h = len(list(dumps.glob("h*.ppm")))
    r = len(list(dumps.glob("r*.ppm")))
    if last:
        room, armed, inv, capinv, hdcur, cw, ch, shots = last
    else:
        room = armed = inv = capinv = hdcur = cw = ch = shots = "?"
    print(f"slot={slot:02d} rc={rc} dauer={dauer:.1f}s load={loads} "
          f"last_capture room={room} armed={armed} inv={inv} capInv={capinv} hdCur={hdcur} comp={cw}x{ch} shots={shots} "
          f"any25inv0={any25inv0} h={h} r={r} log={logpath}", flush=True)
    return {
        "slot": slot, "rc": rc, "dauer_s": round(dauer, 1), "load": loads,
        "room": room, "inv": inv, "armed": armed, "hdCur": hdcur, "shots_log": shots,
        "any_room25_inv0": any25inv0, "h": h, "r": r,
        "capture_lines": len(caps),
    }


def main():
    slots = [int(x) for x in sys.argv[1:]] or list(range(20))
    BASE.mkdir(parents=True, exist_ok=True)
    rows = [run_slot(s) for s in slots]
    out = BASE / ("slot_tabelle_%s.txt" % ("_".join(f"{s:02d}" for s in slots)))
    lines = ["Slot | room | inv | Dumps (h/r) | rc | any room25+inv0 | load(room)"]
    for row in rows:
        loadroom = row["load"][-1][2] if row["load"] else "?"
        lines.append(f"{row['slot']} | {row['room']} | {row['inv']} | {row['h']}/{row['r']} | {row['rc']} | {row['any_room25_inv0']} | {loadroom}")
    out.write_text("\n".join(lines) + "\n")
    print(out.read_text())
    print(f"Tabelle: {out}")


if __name__ == "__main__":
    main()
