#!/usr/bin/env python3
"""Issue 51j: Testpack .variants/hd51jtest aus dem Produktionspack hd/.

Jeder Eintrag von hd/ wird als Symlink uebernommen (Verzeichnisse als echtes
Verzeichnis mit einem Symlink je Datei). Nur die beiden Kandidaten-Cels
LFLF_0013_AKOS_0063_aframe_67.png und _57.png zeigen auf
reports/konform/issue51i/kandidat/. Das Produktionspack hd/ wird nicht
beschrieben. rm gibt es hier nur fuer vorhandene Symlinks im Zielpack.

Aufruf:
  python3 reports/konform/issue51j/build_testpack.py
"""
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
SRC = os.path.realpath(os.path.join(LANE, "hd"))
DST = os.path.join(LANE, ".variants", "hd51jtest")
KAND = os.path.join(LANE, "reports", "konform", "issue51i", "kandidat")
OVERRIDES = {
    "costumes/LFLF_0013_AKOS_0063_aframe_67.png":
        os.path.join(KAND, "LFLF_0013_AKOS_0063_aframe_67.png"),
    "costumes/LFLF_0013_AKOS_0063_aframe_57.png":
        os.path.join(KAND, "LFLF_0013_AKOS_0063_aframe_57.png"),
}


def symlink(target, path):
    if os.path.lexists(path):
        if not os.path.islink(path):
            sys.exit("Ziel existiert und ist kein Symlink: " + path)
        os.unlink(path)
    os.symlink(target, path)


def main():
    if not os.path.isdir(SRC):
        sys.exit("Quelle fehlt: " + SRC)
    for rel, target in OVERRIDES.items():
        if not os.path.isfile(target):
            sys.exit("Kandidat fehlt: " + target)
    os.makedirs(DST, exist_ok=True)
    counts = {}
    for name in sorted(os.listdir(SRC)):
        sp = os.path.join(SRC, name)
        dp = os.path.join(DST, name)
        if os.path.islink(sp):
            symlink(os.path.realpath(sp), dp)
            counts[name] = 1
        elif os.path.isdir(sp):
            os.makedirs(dp, exist_ok=True)
            n = 0
            for fn in sorted(os.listdir(sp)):
                fp = os.path.join(sp, fn)
                rel = name + "/" + fn
                target = OVERRIDES.get(rel, os.path.realpath(fp))
                symlink(target, os.path.join(dp, fn))
                n += 1
            counts[name] = n
        else:
            symlink(os.path.realpath(sp), dp)
            counts[name] = 1

    # Kontrolle: genau zwei Kostuem-Symlinks zeigen auf Kandidaten, und zwar die
    # erwarteten; kein Link auf den alten Kandidaten B.
    cand_links = []
    for fn in sorted(os.listdir(os.path.join(DST, "costumes"))):
        p = os.path.join(DST, "costumes", fn)
        t = os.readlink(p)
        if "issue51i/kandidat" in t:
            cand_links.append((fn, t))
        if "issue51test" in t or "kandidat_b" in t:
            sys.exit("Alter Kandidat im neuen Pack: " + p + " -> " + t)
    if sorted(fn for fn, _ in cand_links) != [
            "LFLF_0013_AKOS_0063_aframe_57.png",
            "LFLF_0013_AKOS_0063_aframe_67.png"]:
        sys.exit("Kandidatenlinks falsch: %r" % (cand_links,))

    print("Quelle:", SRC)
    print("Ziel:  ", DST)
    for name in sorted(counts):
        print("  %-28s %d Symlinks" % (name, counts[name]))
    print("Kandidatenlinks:")
    for fn, t in cand_links:
        print("  %s -> %s" % (fn, t))


if __name__ == "__main__":
    main()
