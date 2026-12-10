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

ROOT = Path("/opt/data/worktrees/comi-b")
MODE = sys.argv[1]
assert MODE in ("hd", "8bit")
Y0, Y1, YS = (240, 320, 4)
RUN = ROOT / f"reports/konform/issue65f/run_rapid_{MODE}"
BIN = ROOT / "scummvm/fork/build-x11/scummvm"
INI = ROOT / "reports/konform/issue65b/scummvm_issue65.ini"
X = ROOT / "reports/konform/issue65b/xtest.py"
DISP = ":99"
DEST = ROOT / "reports/konform/issue65f" / ("hd.png" if MODE == "hd" else "8bit.png")

r = subprocess.run(["pgrep", "-a", "scummvm"], capture_output=True, text=True)
if r.stdout.strip():
    print("ABBRUCH: scummvm laeuft schon:\n" + r.stdout); sys.exit(2)
(RUN / "saves").mkdir(parents=True, exist_ok=True)
src = ROOT / "release/linux/saves/comi.s03"
if not src.exists():
    src = Path("/opt/data/local/comi-hd-repo/release/linux/saves/comi.s03")
if src.exists() and not (RUN / "saves/comi.s03").exists():
    shutil.copy(src, RUN / "saves/comi.s03")
hd_target = (RUN / "empty_hd").resolve() if MODE == "8bit" else ROOT / "hd"
(RUN / "empty_hd").mkdir(exist_ok=True)
game_target = ROOT / "game"
if not game_target.exists():
    game_target = Path("/opt/data/local/comi-hd-repo/game")
for link, target in [("game", game_target), ("hd", hd_target)]:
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
    env["HD_OFF_UNTIL"] = "2000000000"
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
    def btn(down):
        code = ("import ctypes,ctypes.util,time\n"
                "X=ctypes.CDLL(ctypes.util.find_library('X11'));T=ctypes.CDLL(ctypes.util.find_library('Xtst'))\n"
                "X.XOpenDisplay.restype=ctypes.c_void_p\n"
                "d=ctypes.c_void_p(X.XOpenDisplay(b':99'))\n"
                "T.XTestFakeButtonEvent(d,1,%d,0);X.XFlush(d)\n"
                "X.XCloseDisplay(d)\n") % (1 if down else 0)
        subprocess.run(["python3", "-c", code], env={**os.environ, "DISPLAY": DISP}, check=False)
    CY = int(sys.argv[2]) if len(sys.argv) > 2 else 288
    x("move", str(262*4), str(CY*4)); time.sleep(0.8)
    btn(True); mark(f"DOWN y={CY}"); time.sleep(1.0)
    p = shot("held.png"); t, pan = counts(p); mark(f"HELD prompttext={t} panel={pan} alive={proc.poll() is None}")
    btn(False); mark("UP released -> move-only prompt presentation test")
    for i, (mx, my) in enumerate([(262,288),(200,255),(300,255),(262,288),(150,200),(350,200),(262,255),(262,288)]):
        x("move", str(mx*4), str(my*4)); time.sleep(0.8)
        p = shot(f"rapid_{i:02d}.png"); t, pan = counts(p)
        mark(f"MOVE{i} to=({mx},{my}) alive={proc.poll() is None} prompttext={t} panel={pan}")
        if t > 15000:
            ok_y = CY; shutil.copy(p, RUN / "quit_prompt.png"); shutil.copy(p, DEST); mark(f"PROMPT_FOUND move{i} y={CY}"); break
        if proc.poll() is not None:
            mark(f"DEAD move{i} rc={proc.poll()}"); break
    mark(f"RESULT ok_y={ok_y}")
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
