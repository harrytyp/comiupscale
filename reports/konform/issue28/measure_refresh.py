#!/usr/bin/env python3
"""Liest eine hd_anim.log aus einem Lauf mit HD_TRACE_ANIM=1.

Aufruf: measure_refresh.py <hd_anim.log>
Zeigt BGAREAS-, STRIP- und REFRESH-Zahlen. Ein REFRESH mit reason=bg ist die
Aufnahme nach gezeichneten Hintergrundstreifen; reason=heal ist die Selbstheilung
in renderHDComposite. Entscheidend fuer Issue 28 sind REFRESH-Aufrufe ohne jede
Streifenzeichnung: sie nehmen Figuren/Animationen des vorigen Bildes in die
Vergleichsvorlage auf.
"""
import re
import sys

bg = strip = strip_total = 0
refreshes = []
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    if line.startswith("BGAREAS"):
        bg += 1
    elif line.startswith("STRIP"):
        strip += 1
        strip_total += 1
    elif line.startswith("REFRESH"):
        m = re.search(r"reason=(\w+).*changed=(\d+)", line)
        reason = m.group(1) if m else "?"
        changed = int(m.group(2)) if m else -1
        refreshes.append((reason, strip, changed))
        strip = 0
print("bgareas=%d strip=%d refresh=%d" % (bg, strip_total, len(refreshes)))
ohne = [c for r, s, c in refreshes if r == "bg" and s == 0]
print("refresh_bg_ohne_strip=%d" % len(ohne))
if refreshes:
    print("changed_erste=%d changed_ohne_strip_summe=%d changed_ohne_strip_max=%d" %
          (refreshes[0][2], sum(ohne), max(ohne) if ohne else 0))
print("refresh=" + " ".join("%s/%d/%d" % (r, s, c) for r, s, c in refreshes))
