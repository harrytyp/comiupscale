#!/usr/bin/env python3
"""Issue #63: read-only proof for Mort after the pin pickup in room 30.

Sequence: act 7 707 in room 30 -> room 72, actor i=4 / number=4,
costume 0365 (LFLF_0072_AKOS_0365), 12 cels.  This script compares the
production HD costume frames with the 8-bit AKOS_0365 resource and the
rendered frame pair from run63d.  It changes no files.
"""
import io
import re
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
REPORT_DIR = Path(__file__).resolve().parent
HD_ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/opt/data/local/comi-hd-repo/hd")
AKOS_REL = "dumps/LECF_0002/LFLF_0072/AKOS_0365"
LOG_REL = "reports/konform/issue63/run63d/belege.txt"
H_REL = "reports/konform/issue63/run63d/scene/h_scene_f256.ppm"
R_REL = "reports/konform/issue63/run63d/scene/r_scene_f256.ppm"
PREFIX = "LFLF_0072_AKOS_0365_aframe_"


def read_blob(rel):
    p = ROOT / rel
    if p.is_file():
        return p.read_bytes()
    return subprocess.check_output(["git", "-C", str(ROOT), "show", "HEAD:" + rel])


def load_ppm(data):
    img = Image.open(io.BytesIO(data)).convert("RGB")
    return np.asarray(img)


def parse_akos(data):
    if data[:4] != b"AKOS":
        raise ValueError("not an AKOS chunk")
    chunks = {}
    pos = 8
    while pos + 8 <= len(data):
        tag = data[pos:pos + 4]
        size = struct.unpack(">I", data[pos + 4:pos + 8])[0]
        if size < 8:
            break
        chunks[tag] = data[pos + 8:pos + size]
        pos += size
    return chunks


def decode1(width, height, num_colors, data):
    shift, mask = {16: (4, 0x0F), 32: (3, 0x07), 64: (2, 0x03)}[num_colors]
    out = bytearray()
    pos = 0
    while len(out) < width * height:
        b = data[pos]
        pos += 1
        color = b >> shift
        rep = b & mask
        if rep == 0:
            rep = data[pos]
            pos += 1
        out += bytes([color]) * rep
    return np.frombuffer(out[:width * height], dtype=np.uint8).reshape(
        (height, width), order="F")


def decode_akos_0365():
    chunks = parse_akos(read_blob(AKOS_REL))
    akhd = struct.unpack("<6H", chunks[b"AKHD"][:12])
    version, flags, chore_count, cel_count, codec, layer_count = akhd
    akpl = chunks[b"AKPL"]
    akof = chunks[b"AKOF"]
    akci = chunks[b"AKCI"]
    akcd = chunks[b"AKCD"]
    cels = []
    for i in range(cel_count):
        cd = struct.unpack("<I", akof[i * 6:i * 6 + 4])[0]
        ci = struct.unpack("<H", akof[i * 6 + 4:i * 6 + 6])[0]
        w, h = struct.unpack("<HH", akci[ci:ci + 4])
        end = (struct.unpack("<I", akof[(i + 1) * 6:(i + 1) * 6 + 4])[0]
               if i + 1 < cel_count else len(akcd))
        if codec != 1:
            raise ValueError("unexpected AKOS codec %d" % codec)
        cels.append(decode1(w, h, len(akpl), akcd[cd:end]))
    return akhd, cels


def main():
    failures = []

    def check(cond, msg):
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            failures.append(msg)

    akhd, cels = decode_akos_0365()
    print("AKOS_0365 header: version=%d flags=0x%04x chore=%d cels=%d codec=%d layers=%d"
          % akhd)
    check(len(cels) == 12, "8-bit AKOS_0365 has 12 cels")
    check(all(c.shape == (156, 144) for c in cels), "8-bit cels are 144x156 (mask decode)")

    costume_dir = HD_ROOT / "costumes"
    present = []
    missing = []
    bad_dims = []
    for i in range(12):
        p = costume_dir / ("%s%d.png" % (PREFIX, i))
        if p.is_file():
            im = Image.open(p)
            present.append((i, p, im.size))
            if im.size != (576, 624):
                bad_dims.append((i, im.size))
        else:
            missing.append(str(p))
    print("HD costume files: present=%d/12 missing=%d" % (len(present), len(missing)))
    check(len(present) == 12 and not missing, "all 12 AKOS_0365 HD files exist")
    check(not bad_dims, "all HD frames are 576x624")
    for p in missing:
        print("MISSING", p)

    # Anchor and scale from the 63d trace (same run as the scene pair).
    log = read_blob(LOG_REL).decode("utf-8", "replace")
    m = re.search(r"DRAW kostuem actor=4 costume=0365 cel=0 "
                  r"hd=\((\d+),(\d+)\) 8bit=\((\d+),(\d+)\) blit=(\d+)x(\d+)", log)
    if not m:
        raise SystemExit("no cel=0 DRAW line in " + LOG_REL)
    hx, hy, bx, by, bw, bh = map(int, m.groups())
    print("DRAW cel=0: hd_anchor=(%d,%d) 8bit_anchor=(%d,%d) blit=%dx%d"
          % (hx, hy, bx, by, bw, bh))
    ax = hx / bx if bx else 0
    ay = hy / by if by else 0
    sx = bw / 144.0
    sy = bh / 156.0
    print("factor: anchor=(%.3f,%.3f) size=(%.3f,%.3f)"
          % (ax, ay, sx, sy))
    check(abs(ax - 4) < 1e-9 and abs(ay - 4) < 1e-9,
          "HD anchor is exactly 4x the 8-bit anchor")
    check(abs(sx - 4) < 1e-9 and abs(sy - 4) < 1e-9,
          "HD blit is exactly 4x the 144x156 8-bit cel")

    # Frame 0 mask / channel comparison.
    hd0 = np.asarray(Image.open(costume_dir / (PREFIX + "0.png")).convert("RGBA"))
    al = hd0[:, :, 3]
    rgb = hd0[:, :, :3]
    cel0 = cels[0]
    m8 = cel0 != 0
    m8u = np.repeat(np.repeat(m8, 4, axis=0), 4, axis=1)
    a128 = al >= 128
    inter = int((a128 & m8u).sum())
    union = int((a128 | m8u).sum())
    iou = inter / union if union else 0
    print("mask frame0: 8bit=%d px (x16=%d) alpha>=128=%d IoU=%.4f "
          "hd_only=%d 8bit_only=%d"
          % (int(m8.sum()), int(m8.sum()) * 16, int(a128.sum()), iou,
             int((a128 & ~m8u).sum()), int((~a128 & m8u).sum())))
    check(iou > 0.99, "HD alpha mask matches 8-bit silhouette (>0.99 IoU)")
    white_tex = ((rgb >= 250).all(-1) & (al > 0))
    print("texture frame0: alpha=255 opaque=%d white=%d inside_8bit_mask=%d"
          % (int((al == 255).sum()), int(white_tex.sum()),
             int((white_tex & m8u).sum())))
    check(int(white_tex.sum()) > 20000, "AKOS_0365 HD texture carries a white block")
    check(int((white_tex & ~m8u).sum()) == 0,
          "white block lies fully inside the opaque 8-bit silhouette")
    near = (rgb >= 190).all(-1) & (al > 0)
    low = al < 32
    pad = np.pad(low, 1, constant_values=True)
    neigh = pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    print("removeWhiteFringe check frame0: near-white=%d, near-white with alpha<32 neighbor=%d"
          % (int(near.sum()), int((near & neigh).sum())))
    check(int((near & neigh).sum()) == 0,
          "no near-white frame0 pixel borders alpha<32 (removeWhiteFringe cannot clear the block)")

    # Rendered scene pair F=256 (8-bit vs HD) and per-palette-index colour check.
    h = load_ppm(read_blob(H_REL))
    r = load_ppm(read_blob(R_REL))
    hs = h[486:486 + 312, 504:504 + 288]
    rs = r[243:243 + 156, 252:252 + 144]
    white_h = ((hs >= 250).all(-1))
    white_r = ((rs >= 250).all(-1))
    m2 = np.repeat(np.repeat(m8, 2, axis=0), 2, axis=1)
    fig = int(m2.sum())
    print("scene F=256: HD white in Mort box=%d (%.2f%% of silhouette %d px), 8bit white=%d"
          % (int(white_h.sum()), 100.0 * white_h.sum() / max(1, fig), fig,
             int(white_r.sum())))
    check(int(white_h.sum()) > 5000, "rendered HD frame shows the white block")
    check(int(white_r.sum()) == 0, "8-bit reference frame has no pure white pixel in Mort box")
    hd_mean = hs[m2].mean(axis=0)
    r_mean = rs[m8].mean(axis=0)
    print("figure mean RGB: HD=(%.2f,%.2f,%.2f) 8bit=(%.2f,%.2f,%.2f)"
          % (hd_mean[0], hd_mean[1], hd_mean[2], r_mean[0], r_mean[1], r_mean[2]))
    tex = hd0.reshape(156, 4, 144, 4, 4).mean(axis=(1, 3))
    for idx in (2, 3, 4, 6):
        mm = cel0 == idx
        if not mm.any():
            continue
        rcol = np.median(rs[mm], axis=0)
        tcol = np.median(tex[mm][:, :3], axis=0)
        print("index %2d n=%4d: 8bit=(%.0f,%.0f,%.0f) HD_texture=(%.0f,%.0f,%.0f)"
              % (idx, int(mm.sum()), rcol[0], rcol[1], rcol[2],
                 tcol[0], tcol[1], tcol[2]))

    # Room 72 Mort objects / background (not the actor, checked for completeness).
    extra = [
        "backgrounds/0072_morts.png",
        "objects/0072_morts-crack_0000.png",
        "objects/0072_morts-lantern_0000.png",
        "objects/0072_morts-light-beam_0000.png",
    ]
    missing_extra = [rel for rel in extra if not (HD_ROOT / rel).is_file()]
    for rel in extra:
        print(("EXISTS " if (HD_ROOT / rel).is_file() else "MISSING ")
              + str(HD_ROOT / rel))
    check(not missing_extra, "room 72 Mort objects/background HD files exist")

    print("ERGEBNIS:", "OK" if not failures else "FEHLER %d" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
