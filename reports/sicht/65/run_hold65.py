#!/usr/bin/env python3
"""Issue #65d Weg 2: RT_GUIHIT-Log + Klickraster x=262, y=240..320 (4er).
Menue per FIFO (setvar 65 109, key m). XTest-Klicks screen=spiel*4 nach jedem
Screenshot geprueft; bei Prompt (>15000 px (255,210,82)) sofort Stopp.
Aufruf: python3 run_grid65.py hd|8bit [ystart,ystop,ystep]
"""
import os, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path("/opt/data/worktrees/comi-c")
MODE = sys.argv[1]
assert MODE in ("hd", "8bit")
Y0, Y1, YS = (240, 320, 4)
RUN = ROOT / f"reports/sicht/65/run_hold_{MODE}"
BIN = ROOT / "scummvm/fork/build-x11/scummvm"
INI = ROOT / "reports/konform/issue65b/scummvm_issue65.ini"
X = ROOT / "reports/konform/issue65b/xtest.py"
DISP = ":99"
DEST = ROOT / "reports/sicht/65" / ("hd.png" if MODE == "hd" else "8bit.png")

r = subprocess.run(["pgrep", "-a", "scummvm"], capture_output=True, text=True)
if r.stdout.strip():
    print("ABBRUCH: scummvm laeuft schon:\n" + r.stdout); sys.exit(2)
(RUN / "saves").mkdir(parents=True, exist_ok=True)
src = ROOT / "release/linux/saves/comi.s03"
if not src.exists():
    src = Path("/opt/data/local/comi-hd-repo/release/linux/saves/comi.s03")
if src.exists() and not (RUN / "saves/comi.s03").exists():
    shutil.copy(src, RUN / "saves/comi.s03")
for link, target in [("game", ROOT / "game"), ("hd", ROOT / "hd")]:
    p = RUN / link
    if p.is_symlink(): p.unlink()
    if not p.exists(): p.symlink_to(target)
fifo = RUN / "jev_cmd.fifo"
if fifo.exists(): fifo.unlink()
os.mkfifo(fifo)
for f in ["hd_state.log", "run.log", "markers.txt"]:
    (RUN / f).unlink(missing_ok=True)
markers = []
def mark(s):
    line = f"{time.time():.3f} {s}"
    markers.append(line); print(line, flush=True)

env = {**os.environ, "DISPLAY": DISP, "JEV_CMD_FIFO": str(fifo), "RT_GUIHIT": "1",
       "HD_LOAD_SLOT": "3", "HD_EXIT_AFTER": "1000000", "HD_CAPTURE_ROOM": "9"}
env.pop("HD_OFF_UNTIL", None)
if MODE == "8bit":
    env["HD_OFF_UNTIL"] = "999999"
logf = open(RUN / "run.log", "wb")
proc = subprocess.Popen([str(BIN), f"--config={INI}", f"--savepath={RUN}/saves", "--path=game", "comi"],
                        cwd=RUN, env=env, stdout=logf, stderr=subprocess.STDOUT)
mark(f"START mode={MODE} pid={proc.pid} grid y{Y0}..{Y1} step{YS} x=262 HD_OFF_UNTIL={env.get('HD_OFF_UNTIL','-')}")
fifo_fd = None
ok_y = None
try:
    t0 = time.time()
    while time.time() - t0 < 40:
        if (RUN / "hd_state.log").exists() and "ROOM CHANGE: entering room 9" in (RUN / "hd_state.log").read_bytes().decode("utf-8", "ignore"):
            break
        time.sleep(1)
    time.sleep(3)
    out = subprocess.run(["xwininfo", "-root", "-tree"], env={**os.environ, "DISPLAY": DISP}, capture_output=True, text=True).stdout
    wid = None
    for line in out.splitlines():
        if '"The Curse of Monkey Island"' in line:
            wid = line.strip().split()[0]; break
    mark(f"WID={wid}")
    if not wid: raise RuntimeError("kein Fenster")
    fifo_fd = os.open(fifo, os.O_RDWR)
    def send(cmd): os.write(fifo_fd, (cmd + "\n\n").encode())
    def x(*a): subprocess.run(["python3", str(X), *a], env={**os.environ, "DISPLAY": DISP}, check=False)
    x("movewin", wid, "0", "0"); x("raise", wid); x("focus", wid); time.sleep(1)
    def shot(name):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "x11grab", "-video_size", "2560x1920",
                        "-i", DISP, "-frames:v", "1", "-y", str(RUN / name)], check=False)
        return RUN / name
    def counts(p):
        try:
            a = np.asarray(Image.open(p).convert("RGB"))
            return int(np.all(a == [255, 210, 82], axis=2).sum()), int(np.all(a == [255, 238, 123], axis=2).sum())
        except Exception:
            return -1, -1
    send("setvar 65 109"); time.sleep(1); send("key m"); time.sleep(3)
    t, pan = counts(shot("menu.png")); mark(f"MENU prompttext={t} panel={pan}")
    CY = int(sys.argv[2]) if len(sys.argv) > 2 else 276
    AWAY = len(sys.argv) > 3 and sys.argv[3] == "away"
    def btn(down):
        code = ("import ctypes,ctypes.util,time\n"
                "X=ctypes.CDLL(ctypes.util.find_library('X11'));T=ctypes.CDLL(ctypes.util.find_library('Xtst'))\n"
                "X.XOpenDisplay.restype=ctypes.c_void_p\n"
                "d=ctypes.c_void_p(X.XOpenDisplay(b':99'))\n"
                "T.XTestFakeButtonEvent(d,1,%d,0);X.XFlush(d)\n"
                "X.XCloseDisplay(d)\n") % (1 if down else 0)
        subprocess.run(["python3", "-c", code], env={**os.environ, "DISPLAY": DISP}, check=False)
    def probe(tag, wait):
        time.sleep(wait)
        p = shot(tag + ".png"); t, pan = counts(p)
        mark(f"PROBE {tag} alive={proc.poll() is None} prompttext={t} panel={pan}")
        return p, t
    x("move", str(262*4), str(CY*4)); time.sleep(1.0)
    p, t = probe("hover", 0.5)
    btn(True); mark(f"DOWN y={CY} held (away={AWAY})")
    p, t = probe("hold_a", 0.8)
    if t > 15000:
        ok_y = CY; shutil.copy(p, RUN / "quit_prompt.png"); shutil.copy(p, DEST); mark("PROMPT_WHILE_HELD")
    else:
        p, t = probe("hold_b", 1.5)
        if t > 15000:
            ok_y = CY; shutil.copy(p, RUN / "quit_prompt.png"); shutil.copy(p, DEST); mark("PROMPT_WHILE_HELD_B")
        else:
            if AWAY:
                x("move", str(100*4), str(100*4)); time.sleep(0.4); mark("MOVED_AWAY_HELD")
            btn(False); mark("UP released")
            for tag, w in [("rel_a", 0.3), ("rel_b", 0.7), ("rel_c", 1.5)]:
                if proc.poll() is not None:
                    mark(f"DEAD before {tag} rc={proc.poll()}"); break
                p, t = probe(tag, w)
                if t > 15000:
                    ok_y = CY; shutil.copy(p, RUN / "quit_prompt.png"); shutil.copy(p, DEST); mark(f"PROMPT_AT {tag}"); break
    mark(f"RESULT ok_y={ok_y} rc_before_kill={proc.poll()}")
finally:
    if fifo_fd is not None: os.close(fifo_fd)
    (RUN / "markers.txt").write_text("\n".join(markers) + "\n")
    try: proc.kill()
    except Exception: pass
    try: print('PROC_RC', proc.wait(timeout=10))
    except Exception: pass
    logf.close()
    print("\n".join(markers))
sys.exit(0 if ok_y else 1)
