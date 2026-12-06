#!/usr/bin/env python3
"""Issue #58: Fensterinhalt eines Bereichs direkt per XGetImage aufnehmen.
Aufruf: capture_win.py <out.ppm> <x> <y> <w> <h>
Sucht das ScummVM-Fenster (Titel enthaelt 'Monkey') auf DISPLAY :99.
"""
import ctypes, ctypes.util, sys

X = ctypes.CDLL(ctypes.util.find_library('X11'))
X.XOpenDisplay.restype = ctypes.c_void_p
d = X.XOpenDisplay(b':99')
if not d:
    sys.exit('XOpenDisplay failed')
root = X.XDefaultRootWindow(ctypes.c_void_p(d))
Window = ctypes.c_ulong

class XWindowAttributes(ctypes.Structure):
    _fields_ = [('x', ctypes.c_int), ('y', ctypes.c_int),
                ('width', ctypes.c_int), ('height', ctypes.c_int),
                ('border_width', ctypes.c_int), ('depth', ctypes.c_int),
                ('visual', ctypes.c_void_p), ('root', Window),
                ('class_', ctypes.c_int), ('bit_gravity', ctypes.c_int),
                ('win_gravity', ctypes.c_int), ('backing_store', ctypes.c_int),
                ('backing_planes', ctypes.c_ulong), ('backing_pixel', ctypes.c_ulong),
                ('save_under', ctypes.c_int), ('colormap', ctypes.c_ulong),
                ('map_installed', ctypes.c_int), ('map_state', ctypes.c_int),
                ('all_event_masks', ctypes.c_long), ('your_event_mask', ctypes.c_long),
                ('do_not_propagate_mask', ctypes.c_long),
                ('override_redirect', ctypes.c_int), ('screen', ctypes.c_void_p)]

X.XQueryTree.argtypes = [ctypes.c_void_p, Window, ctypes.POINTER(Window),
                         ctypes.POINTER(Window), ctypes.POINTER(ctypes.POINTER(Window)),
                         ctypes.POINTER(ctypes.c_uint)]
X.XFetchName.argtypes = [ctypes.c_void_p, Window, ctypes.POINTER(ctypes.c_char_p)]

def find(win):
    r = Window(); p = Window(); cp = ctypes.POINTER(Window)(); n = ctypes.c_uint()
    if not X.XQueryTree(ctypes.c_void_p(d), win, ctypes.byref(r),
                        ctypes.byref(p), ctypes.byref(cp), ctypes.byref(n)):
        return None
    if n.value:
        ch = ctypes.cast(cp, ctypes.POINTER(Window * n.value))[0]
        for w in ch:
            nm = ctypes.c_char_p()
            if X.XFetchName(ctypes.c_void_p(d), w, ctypes.byref(nm)) and nm.value \
                    and b'Monkey' in nm.value:
                return w
            r2 = find(w)
            if r2:
                return r2
    return None

w = find(root)
if not w:
    sys.exit('window not found')

X.XGetImage.restype = ctypes.c_void_p
X.XGetImage.argtypes = [ctypes.c_void_p, Window, ctypes.c_int, ctypes.c_int,
                        ctypes.c_uint, ctypes.c_uint, ctypes.c_ulong, ctypes.c_int]
X.XGetPixel.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
X.XDestroyImage.argtypes = [ctypes.c_void_p]

out = sys.argv[1]
x, y, W, H = (int(v) for v in sys.argv[2:6])
img = X.XGetImage(ctypes.c_void_p(d), w, x, y, W, H, 0xffffffff, 2)
if not img:
    sys.exit('XGetImage failed')
with open(out, 'wb') as f:
    f.write(b'P6\n%d %d\n255\n' % (W, H))
    buf = bytearray(W * H * 3)
    i = 0
    for yy in range(H):
        for xx in range(W):
            p = X.XGetPixel(img, xx, yy)
            buf[i] = p & 0xff
            buf[i + 1] = (p >> 8) & 0xff
            buf[i + 2] = (p >> 16) & 0xff
            i += 3
    f.write(buf)
X.XDestroyImage(img)
X.XCloseDisplay(ctypes.c_void_p(d))
print('wrote', out)
