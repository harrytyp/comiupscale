#!/usr/bin/env python3
"""Issue #41: Zeichenaufrufe der Hennen (AKOS 68/70) je Frame zaehlen.

Quellen:
  --hd-state   hd_state.log aus einem Lauf mit HD_TRACE_DRAW=1
               Zeilen: F=<f> DRAW kostuem actor=.. costume=.... cel=.. hd=(x,y) ...
  --hd-stdout  stdout desselben Laufs (off-screen-Warnungen ohne F-Nr.)
  --spy        8-Bit-Spur aus HD_SPY=1: AKOS nr=<akos> frame=<anim> x=<rX> y=<rY>
  --csv        Ziel-CSV der Einzelaufrufe

Die 8-Bit-Spur hat keine Framenummer. Da jedes Kostuem in diesem Lauf genau
einmal je Frame gezeichnet wird, ist der n-te Aufruf eines Kostuems Frame n.
"""
import argparse
import csv
import os
import re

CHICKENS = (68, 70)
HD_DRAW = re.compile(r"F=(\d+) DRAW kostuem actor=(\d+) costume=(\d+) cel=(\d+) hd=\((-?\d+),(-?\d+)\)")
HD_OFF = re.compile(r"costume (\d+) frame \d+ off-screen \(pos=(-?\d+),(-?\d+) surf=(\d+)x(\d+) blit=(-?\d+)x(-?\d+)\)")
SPY = re.compile(r"AKOS nr=(\d+) frame=(\d+) x=(-?\d+) y=(-?\d+)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hd-state", required=True)
    ap.add_argument("--hd-stdout", required=True)
    ap.add_argument("--spy", required=True)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--frames", type=int, default=0,
                    help="Bildzahl des Laufs; 0 = aus den F=-Marken in --hd-state ableiten")
    a = ap.parse_args()

    rows = []

    # Bildzahl: hoechste F=-Marke + 1, sonst Anzahl verschiedener F=-Marken.
    frame_ids = set()
    with open(a.hd_state, errors="replace") as f:
        for line in f:
            m = re.match(r"F=(\d+)", line)
            if m:
                frame_ids.add(int(m.group(1)))
    frames_total = a.frames or (max(frame_ids) + 1 if frame_ids else 0)

    # HD: tatsaechlich gezeichnete Kostueme (on-screen)
    with open(a.hd_state, errors="replace") as f:
        for line in f:
            m = HD_DRAW.search(line)
            if m and int(m.group(3)) in CHICKENS:
                fno, actor, akos, cel, x, y = map(int, m.groups())
                rows.append(dict(ebene="HD", frame=fno, kostuem=akos, cel=cel,
                                 akteur=actor, x=x, y=y, status="gezeichnet"))
    # HD: pro Frame verworfene (off-screen) Hennen. Die Warnung traegt keine
    # Framenummer; die Reihenfolge ist chronologisch. Wir ordnen sie je Kostuem
    # der laufenden Nummer zu (ein Aufruf je Frame).
    off = {c: [] for c in CHICKENS}
    with open(a.hd_stdout, errors="replace") as f:
        for line in f:
            m = HD_OFF.search(line)
            if m and int(m.group(1)) in CHICKENS:
                off[int(m.group(1))].append((int(m.group(2)), int(m.group(3))))
    for c in CHICKENS:
        n = len(off[c])
        per = max(1, round(n / frames_total)) if frames_total else 1
        for i, (x, y) in enumerate(off[c]):
            rows.append(dict(ebene="HD", frame=i // per, kostuem=c, cel=-1,
                             akteur=-1, x=x, y=y, status="off-screen"))

    # 8-Bit: AKOS-Zeichenaufrufe aus der Spy-Spur, Frame = n-ter Aufruf je Kostuem
    seen = {c: 0 for c in CHICKENS}
    with open(a.spy, errors="replace") as f:
        for line in f:
            m = SPY.search(line)
            if not m:
                continue
            akos, anim, x, y = map(int, m.groups())
            if akos in CHICKENS:
                seen[akos] += 1
    # zweiter Durchlauf ist nicht noetig: Frame = n-ter Aufruf / Aufrufe je Bild
    spy_calls = {c: [] for c in CHICKENS}
    with open(a.spy, errors="replace") as f:
        for line in f:
            m = SPY.search(line)
            if not m:
                continue
            akos, anim, x, y = map(int, m.groups())
            if akos in CHICKENS:
                spy_calls[akos].append((x, y))
    for c in CHICKENS:
        n = len(spy_calls[c])
        per = max(1, round(n / frames_total)) if frames_total else 1
        for i, (x, y) in enumerate(spy_calls[c]):
            rows.append(dict(ebene="8BIT", frame=i // per, kostuem=c,
                             cel=-1, akteur=-1, x=x, y=y, status="gezeichnet"))

    rows.sort(key=lambda r: (r["ebene"], r["kostuem"], r["frame"], r["status"]))
    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["ebene", "frame", "kostuem", "cel",
                                          "akteur", "x", "y", "status"])
        w.writeheader()
        w.writerows(rows)

    # Zusammenfassung
    print(f"CSV: {a.csv} ({len(rows)} Zeilen), bilder={frames_total}")
    for ebene in ("HD", "8BIT"):
        for c in CHICKENS:
            rs = [r for r in rows if r["ebene"] == ebene and r["kostuem"] == c]
            frames = sorted({r["frame"] for r in rs})
            pos = {(r["x"], r["y"]) for r in rs}
            per_frame = {}
            for r in rs:
                per_frame[r["frame"]] = per_frame.get(r["frame"], 0) + 1
            counts = list(per_frame.values())
            drawn = [r for r in rs if r["status"] == "gezeichnet"]
            print(f"{ebene} AKOS {c}: aufrufe={len(rs)} frames={len(frames)} "
                  f"je_frame_min={min(counts) if counts else 0} je_frame_max={max(counts) if counts else 0} "
                  f"positionen={len(pos)} gezeichnet={len(drawn)} "
                  f"doppel_frames={sum(1 for v in counts if v > 1)}")
            if pos:
                xs = sorted({r['x'] for r in rs}); ys = sorted({r['y'] for r in rs})
                print(f"    x={xs[:5]}{'...' if len(xs)>5 else ''} y={ys[:5]}{'...' if len(ys)>5 else ''}")


if __name__ == "__main__":
    main()
