#!/usr/bin/env python3
"""Issue #65d Weg 1: Quit-Prompt per WM_DELETE_WINDOW (statt Menue-Klicks).
Startet Spiel (Menue zu, Raum 9 Save 3), holt Fenster-ID, schickt
WM_PROTOCOLS/WM_DELETE_WINDOW ClientMessage via XSendEvent (ctypes, kein xdotool).
SDL -> SDL_QUIT -> EVENT_QUIT -> queryQuit() -> Ja/Nein-Prompt (confirm_exit=true).
Screenshot danach; Erfolg = Promptfarbe (255,210,82) > 15000 px.
Aufruf: python3 run_wmclose65.py hd|8bit
"""
import ctypes, ctypes.util, os, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path("/opt/data/worktrees/comi-c")
MODE = sys.argv[1]
assert MODE in ("hd", "8bit")
RUN = ROOT / f"reports/sicht/65/run_wm_{MODE}"
BIN = ROOT / "scummvm/fork/build-x11/scummvm"
INI = ROOT / "reports/konform/issue65b/scummvm_issue65.ini"
X = ROOT / "reports/konform/issue65b/xtest.py"
DISP = ":99"
DEST = ROOT / "reports/sicht/65" / ("hd.png" if MODE == "hd" else "8bit.png")

r = subprocess.run(["pgrep", "-a", "scummvm"], capture_output=True, text=True)
if r.stdout.strip():
    print("ABBRUCH: scummvm laeuft schon:\n" + r.stdout); sys.exit(2)
r = subprocess.run(["xdpyinfo"], env={**os.environ, "DISPLAY": DISP}, capture_output=True, text=True)
if r.returncode != 0:
    print("ABBRUCH: DISPLAY :99 nicht erreichbar"); sys.exit(2)

(RUN / "saves").mkdir(parents=True, exist_ok=True)
src = ROOT / "release/linux/saves/comi.s03"
if not src.exists():
    src = Path("/opt/data/local/comi-hd-repo/release/linux/saves/comi.s03")
if src.exists() and not (RUN / "saves/comi.s03").exists():
    shutil.copy(src, RUN / "saves/comi.s03")
for link, target in [("game", ROOT / "game"), ("hd", ROOT / "hd")]:
    p = RUN / link
    if p.is_symlink():
        p.unlink()
    if not p.exists():
        p.symlink_to(target)
fifo = RUN / "jev_cmd.fifo"
if fifo.exists():
    fifo.unlink()
os.mkfifo(fifo)
for f in ["hd_state.log", "run.log", "markers.txt"]:
    (RUN / f).unlink(missing_ok=True)
markers = []
def mark(s):
    line = f"{time.time():.3f} {s}"
    markers.append(line); print(line, flush=True)

def send_wm_delete(wid):
    X11 = ctypes.CDLL(ctypes.util.find_library("X11"))
    X11.XOpenDisplay.restype = ctypes.c_void_p
    X11.XInternAtom.restype = ctypes.c_ulong
    X11.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
    X11.XSendEvent.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_long, ctypes.c_void_p]
    X11.XFlush.argtypes = [ctypes.c_void_p]
    d = X11.XOpenDisplay(DISP.encode())
    assert d, "XOpenDisplay failed"
    dpy = ctypes.c_void_p(d)
    proto = X11.XInternAtom(dpy, b"WM_PROTOCOLS", 0)
    delete = X11.XInternAtom(dpy, b"WM_DELETE_WINDOW", 0)
    buf = ctypes.create_string_buffer(192)
    def put32(off, v): ctypes.cast(ctypes.addressof(buf) + off, ctypes.POINTER(ctypes.c_int))[0] = v
    def put64(off, v): ctypes.cast(ctypes.addressof(buf) + off, ctypes.POINTER(ctypes.c_ulong))[0] = v
    put32(0, 33)            # ClientMessage
    put32(16, 1)            # send_event = True
    put64(24, d)            # display
    put64(32, int(wid, 0))  # window
    put64(40, proto)        # message_type = WM_PROTOCOLS
    put32(48, 32)           # format
    put64(56, delete)       # data.l[0] = WM_DELETE_WINDOW
    put64(64, 0)            # data.l[1] = timestamp 0
    res = X11.XSendEvent(dpy, int(wid, 0), 0, 0, ctypes.byref(buf))
    X11.XFlush(dpy)
    X11.XCloseDisplay(ctypes.c_void_p(d))
    return res, proto, delete

env = {**os.environ, "DISPLAY": DISP, "JEV_CMD_FIFO": str(fifo),
       "HD_LOAD_SLOT": "3", "HD_EXIT_AFTER": "1000000", "HD_CAPTURE_ROOM": "9"}
env.pop("HD_OFF_UNTIL", None); env.pop("RT_GUIHIT", None)
if MODE == "8bit":
    env["HD_OFF_UNTIL"] = "999999"
logf = open(RUN / "run.log", "wb")
proc = subprocess.Popen([str(BIN), f"--config={INI}", f"--savepath={RUN}/saves", "--path=game", "comi"],
                        cwd=RUN, env=env, stdout=logf, stderr=subprocess.STDOUT)
mark(f"START mode={MODE} pid={proc.pid} HD_OFF_UNTIL={env.get('HD_OFF_UNTIL','-')}")
fifo_fd = None
ok = False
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
    def x(*a):
        subprocess.run(["python3", str(X), *a], env={**os.environ, "DISPLAY": DISP}, check=False)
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
    t, pan = counts(shot("before_wm.png")); mark(f"BEFORE_WM prompttext={t} panel={pan}")
    res, proto, delete = send_wm_delete(wid)
    mark(f"WM_DELETE sent res={res} proto={proto} delete={delete} wid={wid}")
    for wait in (1.5, 2.5, 4.0):
        time.sleep(wait if wait == 1.5 else wait - 1.5)
        p = shot("probe_wm.png"); t, pan = counts(p)
        alive = proc.poll() is None
        mark(f"AFTER_WM wait~{wait} alive={alive} prompttext={t} panel={pan}")
        if t > 15000:
            ok = True
            shutil.copy(p, RUN / "quit_prompt.png")
            shutil.copy(p, DEST)
            mark(f"PROMPT_FOUND -> {DEST}")
            break
        if not alive:
            mark("PROC_EXITED ohne Prompt"); break
    if not ok:
        # Weg-1-Fallback in derselben EVENT_QUIT-Familie: WM_DELETE wird von
        # SDL2/ScummVM verworfen (sdl2-events.cpp:773ff kennt kein WINDOWEVENT_CLOSE).
        # Ctrl+Q = Keymapper-QUIT (default-events.cpp:366, POSIX), Ctrl+C = Engine-Pfad
        # input.cpp:1333 (pusht EVENT_QUIT), Alt+X dto. Alle in EINER X-Verbindung
        # (Modifier gehalten waehrend der Buchstabe faellt).
        def combo(mod, ch, tag):
            code = ("import ctypes,ctypes.util,time\n"
                    "X=ctypes.CDLL(ctypes.util.find_library('X11'));T=ctypes.CDLL(ctypes.util.find_library('Xtst'))\n"
                    "X.XOpenDisplay.restype=ctypes.c_void_p;X.XStringToKeysym.restype=ctypes.c_ulong;X.XStringToKeysym.argtypes=[ctypes.c_char_p];X.XKeysymToKeycode.restype=ctypes.c_ubyte;X.XKeysymToKeycode.argtypes=[ctypes.c_void_p,ctypes.c_ulong]\n"
                    "d=ctypes.c_void_p(X.XOpenDisplay(b':99'))\n"
                    "def kc(n):\n return X.XKeysymToKeycode(d,X.XStringToKeysym(n.encode()))\n"
                    "T.XTestFakeKeyEvent(d,kc('%s'),1,0);X.XFlush(d);time.sleep(0.35)\n"
                    "T.XTestFakeKeyEvent(d,kc('%s'),1,0);X.XFlush(d);time.sleep(0.25)\n"
                    "T.XTestFakeKeyEvent(d,kc('%s'),0,0);X.XFlush(d);time.sleep(0.1)\n"
                    "T.XTestFakeKeyEvent(d,kc('%s'),0,0);X.XFlush(d)\n"
                    "X.XCloseDisplay(d)\n") % (mod, ch, ch, mod)
            subprocess.run(["python3", "-c", code], env={**os.environ, "DISPLAY": DISP}, check=False)
            time.sleep(2.5)
            p = shot(f"probe_{tag}.png"); t, pan = counts(p)
            mark(f"COMBO {tag} alive={proc.poll() is None} prompttext={t} panel={pan}")
            return p, t
        for mod, ch, tag in [("Control_L", "q", "ctrlq"), ("Control_L", "c", "ctrlc"), ("Alt_L", "x", "altx")]:
            if proc.poll() is not None:
                mark(f"COMBO skipped {tag}: proc exited"); break
            p, t = combo(mod, ch, tag)
            if t > 15000:
                ok = True
                shutil.copy(p, RUN / "quit_prompt.png"); shutil.copy(p, DEST)
                mark(f"PROMPT_FOUND via {tag} -> {DEST}")
                break
    (RUN / "markers.txt").write_text("\n".join(markers) + "\n")
finally:
    if fifo_fd is not None: os.close(fifo_fd)
    (RUN / "markers.txt").write_text("\n".join(markers) + "\n")
    try: proc.kill()
    except Exception: pass
    try: proc.wait(timeout=10)
    except Exception: pass
    logf.close()
    print("\n".join(markers))
sys.exit(0 if ok else 1)
