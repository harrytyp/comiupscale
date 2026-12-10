#!/usr/bin/env python3
"""Issue #65 Prompt-Sichtpaar: ein Lauf (hd|8bit), Quit-Prompt per FIFO-Klicks proben.

Vorlage: reports/konform/issue65b/measure65.sh (Save 3, setvar 65 109, key m).
Klicks hier ueber die JEV-FIFO (`click x y`, Spielkoordinaten 640x480) statt XTest,
weil COMI-Menue-Klicks per XTest laut input.cpp:534 manchmal nicht registriert werden
und die FIFO-Klicks im Engine-Code (_mouse + _jevPendingClick) gesetzt werden.
Nach jedem Klick Screenshot + Prompt-Zaehlung (255,210,82); Erfolg >1000 px.
Geometrie (gfx_gui.cpp v6-Setup, v8 erbt v7->v6): Play x232-292 y[yC+7, yC+11+lh],
Quit x232-292 y[yC+22, yC+26+lh], yC=240 (Slider-Baender y203/217/231 im Menuebild),
lh~28-30 (Text-Speed-Slider-Fuellung y273-304). Quit-Alleinzone = oberhalb Play-Unterkante
bis Quit-Unterkante, Mitte ~287-289 bei x=262 (Buttonmitte). Kandidaten daher absteigend
um 288; Play-Treffer schliesst Menue -> key m oeffnet erneut.
"""
import os, subprocess, sys, time, shutil
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path("/opt/data/local/comi-hd-repo")
MODE = sys.argv[1]  # hd | 8bit
CLICKS = [int(v) for v in sys.argv[2].split(",")] if len(sys.argv) > 2 else [284, 284, 284, 284, 284, 288, 288, 286, 286]
RUN = ROOT / f"reports/sicht/65/run_{MODE}"
BIN = ROOT / "scummvm/fork/build-x11/scummvm"
INI = ROOT / "reports/konform/issue65b/scummvm_issue65.ini"
X = ROOT / "reports/konform/issue65b/xtest.py"
DISP = ":99"
assert MODE in ("hd", "8bit")

r = subprocess.run(["pgrep", "-a", "scummvm"], capture_output=True, text=True)
if r.stdout.strip():
    print("ABBRUCH: scummvm laeuft schon:\n", r.stdout); sys.exit(2)
r = subprocess.run(["xdpyinfo"], env={**os.environ, "DISPLAY": DISP}, capture_output=True, text=True)
if r.returncode != 0:
    print("ABBRUCH: DISPLAY :99 nicht erreichbar"); sys.exit(2)

for sub in ["saves"]:
    (RUN / sub).mkdir(parents=True, exist_ok=True)
src = ROOT / "release/linux/saves/comi.s03"
if src.exists() and not (RUN / "saves/comi.s03").exists():
    shutil.copy(src, RUN / "saves/comi.s03")
for link, target in [("game", ROOT / "game"), ("hd", ROOT / "hd")]:
    p = RUN / link
    if p.is_symlink() or p.exists():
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

env = {**os.environ, "DISPLAY": DISP, "JEV_CMD_FIFO": str(fifo),
       "HD_LOAD_SLOT": "3", "HD_EXIT_AFTER": "1000000", "HD_CAPTURE_ROOM": "9"}
env.pop("HD_OFF_UNTIL", None)
if MODE == "8bit":
    env["HD_OFF_UNTIL"] = "999999"
logf = open(RUN / "run.log", "wb")
proc = subprocess.Popen([str(BIN), f"--config={INI}", f"--savepath={RUN}/saves", "--path=game", "comi"],
                        cwd=RUN, env=env, stdout=logf, stderr=subprocess.STDOUT)
mark(f"START mode={MODE} pid={proc.pid} clicks={CLICKS} HD_OFF_UNTIL={env.get('HD_OFF_UNTIL','-')}")
fifo_fd = None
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
    def send(cmd):
        os.write(fifo_fd, (cmd + "\n\n").encode())
    def x(cmd, *a):
        subprocess.run(["python3", str(X), cmd, *a], env={**os.environ, "DISPLAY": DISP}, check=False)
    def hold_click(gx, gy):
        # Einzelner langer Klick (0.9 s down): Menu-Polling registriert msDown sicher.
        # KEIN Doppelklick: im Quit-Prompt schliesst jeder weitere Klick den Prompt wieder.
        code = ("import ctypes,ctypes.util,time,os\n"
                "X=ctypes.CDLL(ctypes.util.find_library('X11'));T=ctypes.CDLL(ctypes.util.find_library('Xtst'))\n"
                "X.XOpenDisplay.restype=ctypes.c_void_p\n"
                "d=ctypes.c_void_p(X.XOpenDisplay(b':99'))\n"
                "T.XTestFakeMotionEvent(d,-1,%d,%d,0);X.XFlush(d);time.sleep(0.15)\n"
                "T.XTestFakeButtonEvent(d,1,1,0);X.XFlush(d);time.sleep(0.9)\n"
                "T.XTestFakeButtonEvent(d,1,0,0);X.XFlush(d);time.sleep(0.05)\n"
                "X.XCloseDisplay(d)\n") % (gx, gy)
        subprocess.run(["python3", "-c", code], env={**os.environ, "DISPLAY": DISP}, check=False)
    x("movewin", wid, "0", "0"); x("raise", wid); x("focus", wid); time.sleep(1)
    def shot(name):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "x11grab", "-video_size", "2560x1920",
                        "-i", DISP, "-frames:v", "1", "-y", str(RUN / name)], check=False)
        return RUN / name
    def counts(p):
        try:
            a = np.asarray(Image.open(p).convert("RGB"))
            return int(np.all(a == [255, 210, 82], axis=2).sum()), int(np.all(a == [255, 238, 123], axis=2).sum())
        except Exception as e:
            return -1, -1
    TRIGGER = sys.argv[3] if len(sys.argv) > 3 else "click"
    if TRIGGER == "ctrlq":
        # EVENT_QUIT-Pfad (input.cpp:320ff): nur im Spiel (Menue zu) -> queryQuit-Prompt.
        # hd3-Versuch scheiterte, weil dort Ctrl+Q bei offenem Menue kam (_mainMenuIsActive).
        time.sleep(2)
        t, pan = counts(shot("menu.png")); mark(f"GAME prompttext={t} panel={pan}")
        x("keydown", "Control_L"); x("key", "q"); x("keyup", "Control_L"); time.sleep(2.5)
        p = shot("quit_prompt.png"); t, pan = counts(p)
        mark(f"CTRLQ prompttext={t} panel={pan}")
        (RUN / "markers.txt").write_text("\n".join(markers) + "\n")
        ok_y = 0 if (t > 15000) else None
        mark(f"RESULT ok_y={ok_y}")
        raise SystemExit(0 if ok_y is not None else 1)
    send("setvar 65 109"); time.sleep(1); send("key m"); time.sleep(3)
    t, pan = counts(shot("menu.png")); mark(f"MENU prompttext={t} panel={pan}")
    ok_y = None
    for ci, cy in enumerate(CLICKS):
        # XTest-Klick (Spielekoord *4): FIFO-Klicks werden im modalen Menue-Loop
        # von jevPollFifoVideo nur gepuffert (key-only), nie im Menue verarbeitet.
        x("click", str(262 * 4), str(cy * 4)); time.sleep(2.5)
        p = shot(f"probe_{cy}.png"); t, pan = counts(p)
        mark(f"CLICK#{ci} click 262 {cy} (X {262*4} {cy*4}) prompttext={t} panel={pan} shot={p.name}")
        (RUN / "markers.txt").write_text("\n".join(markers) + "\n")
        if t > 15000 and pan > 50000:
            ok_y = cy
            shutil.copy(p, RUN / "quit_prompt.png")
            mark(f"PROMPT_FOUND click_y={cy} prompttext={t}")
            break
        if pan < 50000:  # Menue zu (Play getroffen): erneut oeffnen
            mark("MENU_CLOSED -> key m erneut")
            send("key m"); time.sleep(3)
            t2, pan2 = counts(shot(f"menu_reopen_{cy}.png")); mark(f"REOPEN prompttext={t2} panel={pan2}")
    mark(f"RESULT ok_y={ok_y}")
finally:
    if fifo_fd is not None: os.close(fifo_fd)
    (RUN / "markers.txt").write_text("\n".join(markers) + "\n")
    try: proc.kill()
    except Exception: pass
    try: proc.wait(timeout=10)
    except Exception: pass
    logf.close()
    print("\n".join(markers))
sys.exit(0 if ok_y else 1)
