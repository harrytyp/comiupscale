#!/usr/bin/env python3
"""XTest helper for display :99. Maus/Keyboard wie ein echter Benutzer.

Aufrufe:
  xtest.py move X Y
  xtest.py click X Y [button]        (button 1=links)
  xtest.py key KEYSYM                (z.B. F5, y, n, Escape)
  xtest.py keydown KEYSYM | keyup KEYSYM
"""
import ctypes, ctypes.util, sys, time, os

X = ctypes.CDLL(ctypes.util.find_library("X11"))
T = ctypes.CDLL(ctypes.util.find_library("Xtst"))
X.XOpenDisplay.restype = ctypes.c_void_p
X.XStringToKeysym.restype = ctypes.c_ulong
X.XStringToKeysym.argtypes = [ctypes.c_char_p]
X.XKeysymToKeycode.restype = ctypes.c_ubyte
X.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
T.XTestFakeMotionEvent.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_ulong]
T.XTestFakeButtonEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
T.XTestFakeKeyEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
X.XMoveWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int]
X.XSetInputFocus.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
X.XRaiseWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
X.XFlush.argtypes = [ctypes.c_void_p]

d = X.XOpenDisplay((os.environ.get("DISPLAY") or ":99").encode())
if not d:
    sys.exit("kein Display %s" % (os.environ.get("DISPLAY") or ":99"))
dpy = ctypes.c_void_p(d)

def move(x, y):
    T.XTestFakeMotionEvent(dpy, -1, int(x), int(y), 0)
    X.XFlush(dpy)

def button(b, down):
    T.XTestFakeButtonEvent(dpy, int(b), 1 if down else 0, 0)
    X.XFlush(dpy)

def keycode(name):
    ks = X.XStringToKeysym(name.encode())
    if ks == 0:
        sys.exit("unbekanntes Keysym: %s" % name)
    return X.XKeysymToKeycode(dpy, ks)

def key(name, down):
    T.XTestFakeKeyEvent(dpy, keycode(name), 1 if down else 0, 0)
    X.XFlush(dpy)

cmd = sys.argv[1]
if cmd == "move":
    move(sys.argv[2], sys.argv[3])
elif cmd == "click":
    x, y = int(sys.argv[2]), int(sys.argv[3])
    b = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    move(x, y)
    time.sleep(0.05)
    button(b, True)
    time.sleep(0.08)
    button(b, False)
elif cmd == "key":
    key(sys.argv[2], True)
    time.sleep(0.05)
    key(sys.argv[2], False)
elif cmd == "keydown":
    key(sys.argv[2], True)
elif cmd == "keyup":
    key(sys.argv[2], False)
elif cmd == "movewin":
    wid = int(sys.argv[2], 0)
    X.XMoveWindow(dpy, wid, int(sys.argv[3]), int(sys.argv[4]))
    X.XFlush(dpy)
elif cmd == "focus":
    wid = int(sys.argv[2], 0)
    X.XSetInputFocus(dpy, wid, 2, 0)
    X.XFlush(dpy)
elif cmd == "raise":
    wid = int(sys.argv[2], 0)
    X.XRaiseWindow(dpy, wid)
    X.XFlush(dpy)
else:
    sys.exit("unbekannt: %s" % cmd)
time.sleep(0.05)
X.XCloseDisplay(dpy)
print("%s ok" % cmd)
