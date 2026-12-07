#!/usr/bin/env python3
"""Issue #55d: Frame-Zaehler fuer Coin/Inventar aus dem HD-Zustandslog.

Aufruf:
  python3 messung_55d.py <state_log> [--json out.json]

Gezaehlt wird ausschliesslich, was im Log steht; es wird nichts gedeutet.
"""
import argparse
import collections
import json
import re
import sys

FRAME = re.compile(r"(?:^|\s)F=(\d+)\s")
FRAMESTATE = re.compile(r"FRAMESTATE.*?\binv=(\d+)\s+verb=(0x[0-9a-fA-F]+|\d+)")
KEYS = {
    "step2.6": "step2.6 costumes:",
    "step2.6b": "step2.6b ui-overlay:",
    "step2.6c": "step2.6c inv-board:",
    "step2.6d": "step2.6d inv-items-over-board:",
    "step2.8": "step2.8 verb-overlay:",
    "step2.8b": "step2.8b verb-items:",
    "invboard_overlay": "INVBOARD overlay deferred=1",
    "drawVerb": "drawVerb CALL:",
    "drawVerbBitmap": "drawVerbBitmap CALL:",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("state_log")
    ap.add_argument("--json")
    args = ap.parse_args()

    frames = collections.defaultdict(lambda: collections.Counter())
    frame_state = {}
    pending_state = None
    counts = collections.Counter()

    try:
        fh = open(args.state_log, "r", encoding="utf-8", errors="replace")
    except OSError as exc:
        print(f"FEHLER: {exc}", file=sys.stderr)
        return 2

    with fh:
        for line in fh:
            ms = FRAMESTATE.search(line)
            if ms:
                pending_state = (int(ms.group(1)), int(ms.group(2), 0))
                counts["FRAMESTATE"] += 1
                if pending_state[0] == 1:
                    counts["FRAMESTATE_inv1"] += 1
                if pending_state[1] != 0:
                    counts["FRAMESTATE_verb_ne0"] += 1
                continue

            # Klicks/Haltezustand/Entrypoints tauchen auch mit F=-Praefix auf.
            if "MOUSE LCLICK" in line:
                counts["MOUSE_LCLICK"] += 1
            if "MOUSE RCLICK" in line:
                counts["MOUSE_RCLICK"] += 1
            if "JEV INPUT:" in line and "leftBtn=1" in line:
                counts["JEV_INPUT_leftBtn1"] += 1
            if "JEV ENTRY:" in line and " -> 0 " not in line:
                counts["ENTRY_nonzero"] += 1

            fm = FRAME.search(line)
            if not fm:
                continue

            fno = int(fm.group(1))
            if pending_state is not None:
                frame_state[fno] = pending_state
                pending_state = None
            for name, needle in KEYS.items():
                if needle in line:
                    frames[fno][name] += 1
                    counts[name] += 1

    both = []
    inv_frames = 0
    for fno in sorted(frame_state):
        inv, verb = frame_state[fno]
        if inv == 1:
            inv_frames += 1
        has_draw = frames[fno]["drawVerb"] > 0 or frames[fno]["drawVerbBitmap"] > 0
        if inv == 1 and (verb != 0 or has_draw):
            both.append((fno, verb, frames[fno]["drawVerb"], frames[fno]["drawVerbBitmap"]))

    result = {
        "state_log": args.state_log,
        "frames_seen": len(frame_state),
        "frames_inv1": inv_frames,
        "counts": dict(counts),
        "frames": {str(k): dict(v) for k, v in frames.items() if v},
        "simultaneous_inv_and_verb_or_draw": both,
    }

    print(f"Log: {args.state_log}")
    print(f"Frames mit FRAMESTATE: {len(frame_state)}  davon inv=1: {inv_frames}")
    for name in ("drawVerb", "drawVerbBitmap", "step2.6", "step2.6b", "step2.6c",
                 "step2.6d", "step2.8", "step2.8b", "invboard_overlay"):
        print(f"  {name:20s} {counts[name]}")
    print(f"  MOUSE_LCLICK         {counts['MOUSE_LCLICK']}")
    print(f"  MOUSE_RCLICK         {counts['MOUSE_RCLICK']}")
    print(f"  leftBtn=1-Frames     {counts['JEV_INPUT_leftBtn1']}")
    print(f"  FRAMESTATE verb!=0   {counts['FRAMESTATE_verb_ne0']}")
    print(f"  Entrypoints != 0     {counts['ENTRY_nonzero']}")
    if both:
        print("Frames mit inv=1 UND Verb/Draw:")
        for row in both:
            print(f"  F={row[0]} verb={row[1]:#x} drawVerb={row[2]} drawVerbBitmap={row[3]}")
    else:
        print("Frames mit inv=1 UND Verb/Draw: keine")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as out:
            json.dump(result, out, indent=2, sort_keys=True)
            out.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
