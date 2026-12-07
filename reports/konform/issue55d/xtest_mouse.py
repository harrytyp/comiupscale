#!/usr/bin/env python3
"""Echte X11/XTest-Maus- und Tastaturereignisse fuer den Issue-55d-Harness.

Die FIFO-Injektion (`press`/`hold`/`rhold`) hat den Verb-Coin in 55a/55b nicht
geoeffnet. Dieses Werkzeug schickt echte Ereignisse ueber libXtst, wie
hd_sendkeys.py im Repo-Root.

Aufruf (Befehle werden der Reihe nach ausgefuehrt):
  xtest_mouse.py move 560 832
  xtest_mouse.py click 1 560 832
  xtest_mouse.py down 1
  xtest_mouse.py up 1
  xtest_mouse.py key Escape
  xtest_mouse.py sleep 1.5
  xtest_mouse.py win          # Fenstergeometrien und Zeigerposition
  xtest_mouse.py pos          # aktuelle Zeigerposition

DISPLAY wird aus der Umgebung gelesen (Default :99).
"""
import ctypes
import ctypes.util
import os
import sys
import time

Display = ctypes.c_void_p
Window = ctypes.c_ulong
Bool = ctypes.c_int
Status = ctypes.c_int


def _load():
    x11 = ctypes.util.find_library("X11")
    xtst = ctypes.util.find_library("Xtst")
    if not x11 or not xtst:
        print("ERROR: libX11/libXtst nicht gefunden", file=sys.stderr)
        sys.exit(1)
    libX11 = ctypes.CDLL(x11, use_errno=True)
    libXtst = ctypes.CDLL(xtst, use_errno=True)
    libX11.XOpenDisplay.restype = Display
    libX11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    libX11.XCloseDisplay.restype = ctypes.c_int
    libX11.XCloseDisplay.argtypes = [Display]
    libX11.XFlush.restype = ctypes.c_int
    libX11.XFlush.argtypes = [Display]
    libX11.XDefaultRootWindow.restype = Window
    libX11.XDefaultRootWindow.argtypes = [Display]
    libX11.XKeysymToKeycode.restype = ctypes.c_ubyte
    libX11.XKeysymToKeycode.argtypes = [Display, ctypes.c_ulong]
    libX11.XQueryPointer.restype = Bool
    libX11.XQueryPointer.argtypes = [
        Display, Window, ctypes.POINTER(Window), ctypes.POINTER(Window),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint),
    ]
    libX11.XQueryTree.restype = Status
    libX11.XQueryTree.argtypes = [
        Display, Window, ctypes.POINTER(Window), ctypes.POINTER(Window),
        ctypes.POINTER(ctypes.POINTER(Window)), ctypes.POINTER(ctypes.c_uint),
    ]
    libX11.XFetchName.restype = Status
    libX11.XFetchName.argtypes = [Display, Window, ctypes.POINTER(ctypes.c_char_p)]
    libX11.XGetGeometry.restype = Status
    libX11.XGetGeometry.argtypes = [
        Display, Window, ctypes.POINTER(Window), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint),
        ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint),
        ctypes.POINTER(ctypes.c_uint),
    ]
    libX11.XMoveWindow.restype = Status
    libX11.XMoveWindow.argtypes = [Display, Window, ctypes.c_int, ctypes.c_int]
    libX11.XRaiseWindow.restype = Status
    libX11.XRaiseWindow.argtypes = [Display, Window]
    libX11.XSetInputFocus.restype = Status
    libX11.XSetInputFocus.argtypes = [Display, Window, ctypes.c_int, ctypes.c_ulong]
    libXtst.XTestFakeMotionEvent.restype = Status
    libXtst.XTestFakeMotionEvent.argtypes = [
        Display, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_ulong,
    ]
    libXtst.XTestFakeButtonEvent.restype = Status
    libXtst.XTestFakeButtonEvent.argtypes = [
        Display, ctypes.c_uint, Bool, ctypes.c_ulong,
    ]
    libXtst.XTestFakeKeyEvent.restype = Status
    libXtst.XTestFakeKeyEvent.argtypes = [
        Display, ctypes.c_uint, Bool, ctypes.c_ulong,
    ]
    return libX11, libXtst


LIB_X11, LIB_XTST = _load()
KEYSYMS = {
    "Escape": 0xff1b,
    "F10": 0xffc7,
    "F12": 0xffc9,
}


def open_display():
    name = os.environ.get("DISPLAY", ":99")
    dpy = LIB_X11.XOpenDisplay(name.encode())
    if not dpy:
        print(f"ERROR: Display {name} nicht erreichbar", file=sys.stderr)
        sys.exit(1)
    return dpy


def move(dpy, x, y):
    LIB_XTST.XTestFakeMotionEvent(dpy, -1, int(x), int(y), 0)
    LIB_X11.XFlush(dpy)


def button(dpy, btn, down):
    LIB_XTST.XTestFakeButtonEvent(dpy, int(btn), Bool(1 if down else 0), 0)
    LIB_X11.XFlush(dpy)


def key(dpy, name):
    ks = KEYSYMS.get(name)
    if ks is None:
        print(f"ERROR: unbekanntes Keysym {name}", file=sys.stderr)
        sys.exit(1)
    kc = LIB_X11.XKeysymToKeycode(dpy, ctypes.c_ulong(ks))
    if not kc:
        print(f"ERROR: kein Keycode fuer {name}", file=sys.stderr)
        sys.exit(1)
    LIB_XTST.XTestFakeKeyEvent(dpy, kc, Bool(1), 0)
    LIB_X11.XFlush(dpy)
    time.sleep(0.03)
    LIB_XTST.XTestFakeKeyEvent(dpy, kc, Bool(0), 0)
    LIB_X11.XFlush(dpy)


def query_pointer(dpy):
    root = LIB_X11.XDefaultRootWindow(dpy)
    rr, cr = Window(), Window()
    rx, ry = ctypes.c_int(), ctypes.c_int()
    wx, wy = ctypes.c_int(), ctypes.c_int()
    mask = ctypes.c_uint()
    LIB_X11.XQueryPointer(dpy, root, ctypes.byref(rr), ctypes.byref(cr),
                          ctypes.byref(rx), ctypes.byref(ry),
                          ctypes.byref(wx), ctypes.byref(wy), ctypes.byref(mask))
    return rx.value, ry.value


def _children(dpy, root):
    rr, pr = Window(), Window()
    cp = ctypes.POINTER(Window)()
    nc = ctypes.c_uint()
    if not LIB_X11.XQueryTree(dpy, root, ctypes.byref(rr), ctypes.byref(pr),
                              ctypes.byref(cp), ctypes.byref(nc)):
        return []
    if not nc.value:
        return []
    return list(ctypes.cast(cp, ctypes.POINTER(Window * nc.value))[0])


def _geometry(dpy, w):
    r = Window()
    x, y = ctypes.c_int(), ctypes.c_int()
    ww, hh = ctypes.c_uint(), ctypes.c_uint()
    bw, depth = ctypes.c_uint(), ctypes.c_uint()
    if not LIB_X11.XGetGeometry(dpy, w, ctypes.byref(r), ctypes.byref(x),
                                ctypes.byref(y), ctypes.byref(ww), ctypes.byref(hh),
                                ctypes.byref(bw), ctypes.byref(depth)):
        return None
    return ww.value, hh.value, x.value, y.value, depth.value


def find_game_window(dpy):
    """Groesstes Fenster unter dem Root (das ScummVM-Hauptfenster)."""
    root = LIB_X11.XDefaultRootWindow(dpy)
    best = None
    best_area = 0
    for w in _children(dpy, root):
        geo = _geometry(dpy, w)
        if not geo:
            continue
        ww, hh, x, y, depth = geo
        area = ww * hh
        if area > best_area and ww > 100 and hh > 100:
            best, best_area = w, area
    return best


def reset_window(dpy):
    """Spiel fenster nach (0,0) legen, damit XTest-Koordinaten = Spielpixel*Scale."""
    w = find_game_window(dpy)
    if not w:
        print("ERROR: kein Spiel fenster gefunden", file=sys.stderr)
        return False
    LIB_X11.XMoveWindow(dpy, w, 0, 0)
    LIB_X11.XRaiseWindow(dpy, w)
    LIB_X11.XSetInputFocus(dpy, w, 1, 0)
    LIB_X11.XFlush(dpy)
    time.sleep(0.2)
    print(f"game_window={w} geometry={_geometry(dpy, w)}")
    return True


def list_windows(dpy):
    root = LIB_X11.XDefaultRootWindow(dpy)
    print(f"root={root} pointer={query_pointer(dpy)}")
    for w in _children(dpy, root):
        name_p = ctypes.c_char_p()
        has_name = LIB_X11.XFetchName(dpy, w, ctypes.byref(name_p))
        name = name_p.value.decode("utf-8", "replace") if has_name and name_p.value else ""
        geo = _geometry(dpy, w)
        if geo:
            ww, hh, x, y, depth = geo
            print(f"win={w} name={name!r} {ww}x{hh}+{x}+{y} depth={depth}")


def main():
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    dpy = open_display()
    args = sys.argv[1:]
    i = 0
    try:
        while i < len(args):
            cmd = args[i]
            if cmd == "move":
                move(dpy, args[i + 1], args[i + 2]); i += 3
            elif cmd in ("down", "up"):
                button(dpy, args[i + 1], cmd == "down"); i += 2
            elif cmd == "click":
                btn = args[i + 1]
                if i + 3 < len(args) and args[i + 2] not in ("sleep", "move", "click", "down", "up", "key", "win", "pos"):
                    move(dpy, args[i + 2], args[i + 3])
                    i += 2
                button(dpy, btn, True)
                time.sleep(0.05)
                button(dpy, btn, False)
                i += 2
            elif cmd == "key":
                key(dpy, args[i + 1]); i += 2
            elif cmd == "sleep":
                time.sleep(float(args[i + 1])); i += 2
            elif cmd == "win":
                list_windows(dpy); i += 1
            elif cmd == "resetwin":
                reset_window(dpy); i += 1
            elif cmd == "pos":
                print(query_pointer(dpy)); i += 1
            else:
                print(f"ERROR: unbekannter Befehl {cmd}", file=sys.stderr)
                sys.exit(2)
    finally:
        LIB_X11.XCloseDisplay(dpy)


if __name__ == "__main__":
    main()
