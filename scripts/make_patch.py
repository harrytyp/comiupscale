"""Aenderungspaket bauen: nur Dateien, die sich gegenueber einer Referenzliste geaendert haben."""
import hashlib
import os
import sys
import zipfile

ROOT = "/opt/data/local/comi-hd-repo"
HD = os.path.join(ROOT, "release", "linux", "hd")
LISTE = os.path.join(ROOT, "docs/asset-manifest.txt")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    ziel = sys.argv[1]
    dateien = sys.argv[2:]
    if not dateien:
        print("Aufruf: make_patch.py <ausgabe.zip> <pfad/relativ/zum/hd> ...")
        return 2
    sums = []
    with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for rel in dateien:
            voll = os.path.join(HD, rel)
            if not os.path.exists(voll):
                print("fehlt:", rel)
                return 1
            arc = "hd/" + rel
            z.write(voll, arc)
            sums.append("%s  %s" % (sha256(voll), arc))
        z.writestr("SHA256SUMS", "\n".join(sums) + "\n")
    print("%s | %.1f KB | %d Dateien" % (ziel, os.path.getsize(ziel) / 1024.0, len(dateien)))
    print("sha256:", sha256(ziel))
    return 0


if __name__ == "__main__":
    sys.exit(main())
