#!/usr/bin/env python3
import ctypes, ctypes.util, sys, time
X11=ctypes.util.find_library("X11"); Xtst=ctypes.util.find_library("Xtst")
x=ctypes.CDLL(X11); t=ctypes.CDLL(Xtst)
Window=ctypes.c_ulong; Atom=ctypes.c_ulong; Bool=ctypes.c_int; Status=ctypes.c_int
x.XOpenDisplay.restype=ctypes.c_void_p; x.XOpenDisplay.argtypes=[ctypes.c_char_p]
x.XDefaultRootWindow.restype=Window; x.XDefaultRootWindow.argtypes=[ctypes.c_void_p]
x.XQueryTree.restype=Status; x.XQueryTree.argtypes=[ctypes.c_void_p,Window,ctypes.POINTER(Window),ctypes.POINTER(Window),ctypes.POINTER(ctypes.POINTER(Window)),ctypes.POINTER(ctypes.c_uint)]
x.XFetchName.restype=Status; x.XFetchName.argtypes=[ctypes.c_void_p,Window,ctypes.POINTER(ctypes.c_char_p)]
x.XSetInputFocus.restype=Status; x.XSetInputFocus.argtypes=[ctypes.c_void_p,Window,ctypes.c_int,ctypes.c_ulong]
x.XFlush.argtypes=[ctypes.c_void_p]
x.XMoveWindow.restype=Status; x.XMoveWindow.argtypes=[ctypes.c_void_p,Window,ctypes.c_int,ctypes.c_int]
x.XKeysymToKeycode.restype=ctypes.c_ubyte; x.XKeysymToKeycode.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
t.XTestFakeKeyEvent.restype=Bool; t.XTestFakeKeyEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,Bool,ctypes.c_ulong]
t.XTestFakeButtonEvent.restype=Bool; t.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,Bool,ctypes.c_ulong]
t.XTestFakeMotionEvent.restype=Bool; t.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
def find(dpy,w,name,out):
    r=Window(); p=Window(); cp=ctypes.POINTER(Window)(); n=ctypes.c_uint()
    if not x.XQueryTree(dpy,w,ctypes.byref(r),ctypes.byref(p),ctypes.byref(cp),ctypes.byref(n)): return
    if n.value:
        ch=ctypes.cast(cp,ctypes.POINTER(Window*n.value))[0]
        for i in range(n.value):
            ww=ch[i]; nm=ctypes.c_char_p()
            if x.XFetchName(dpy,ww,ctypes.byref(nm)) and nm.value:
                s=nm.value.decode(errors='replace')
                if (name in s) or (name == "*"): out.append((ww,s))
                x.XFree(nm)
            find(dpy,ww,name,out)
        x.XFree(cp)
def main():
    dpy=x.XOpenDisplay(b":99")
    if not dpy: sys.exit("no display")
    root=x.XDefaultRootWindow(dpy); out=[]; find(dpy,root,sys.argv[2] if len(sys.argv)>2 else "Monkey",out)
    print("windows:",[(w,s) for w,s in out])
    if not out: sys.exit("no ScummVM window")
    wid=out[0][0]
    x.XMoveWindow(dpy,wid,0,0); x.XFlush(dpy)
    x.XSetInputFocus(dpy,wid,2,0); x.XFlush(dpy); time.sleep(0.3)
    cmd=sys.argv[1] if len(sys.argv)>1 else "i"
    if cmd.startswith("click"):
        _,cx,cy=cmd.split(); cx=int(cx); cy=int(cy)
        t.XTestFakeMotionEvent(dpy,-1,cx,cy,0); x.XFlush(dpy); time.sleep(0.15)
        t.XTestFakeButtonEvent(dpy,1,1,0); x.XFlush(dpy); time.sleep(0.12)
        t.XTestFakeButtonEvent(dpy,1,0,0); x.XFlush(dpy)
        print("click",cx,cy,"wid",wid)
    else:
        ks=ord(cmd[0]) if len(cmd)==1 else int(cmd,0)
        kc=x.XKeysymToKeycode(dpy,ks)
        t.XTestFakeKeyEvent(dpy,kc,1,0); x.XFlush(dpy); time.sleep(0.08)
        t.XTestFakeKeyEvent(dpy,kc,0,0); x.XFlush(dpy)
        print("key",cmd,"keysym",ks,"keycode",kc,"wid",wid)
    x.XCloseDisplay(dpy)
main()
