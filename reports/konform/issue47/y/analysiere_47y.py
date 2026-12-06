#!/usr/bin/env python3
# Issue #47y: Wird eine Cabana (Kostueme 0129/0130, Aktoren 47/46) doppelt
# gezeichnet?  Liest hd_state.log (hdPrintf-Spur).  Das Log ist ein Append
# ueber viele Prozesslaeufe: ein Ruecksprung von F auf einen kleineren Wert
# beginnt eine neue Sitzung.
#
# Semantik der "costume HIT"-Zeile (scummvm/fork/engines/scumm/gfx.cpp:4341):
#   steht im Eintrags-Loop von Step 2.6, einmal je gezeichnetem HD-Kostuem-
#   Eintrag, nur wenn _hdFrameCount % 30 == 0.  actor=ai ist der Actor-Slot,
#   costume=a->_costume, cel die gewaehlte Cel, pos=(hdCX,hdCY) der HD-Anker.
#
# Aufruf:
#   python3 reports/konform/issue47/y/analysiere_47y.py .agent-runs/new47b/hd/hd_state.log
import re
import sys
from collections import defaultdict, Counter

LOG = sys.argv[1] if len(sys.argv) > 1 else ".agent-runs/new47b/hd/hd_state.log"

fre = re.compile(r"^F=(\d+)\b")
hit = re.compile(
    r"costume HIT: actor=(\d+) costume=(\d+) cel=(\d+) "
    r"pos=\((-?\d+),(-?\d+)\) surf=(\d+)x(\d+) sort=(-?\d+) "
    r"scl=(\d+),(\d+) blit=(-?\d+)x(-?\d+)")
room = re.compile(r"^F=(\d+) ROOM CHANGE: entering room (\d+)")
geom = re.compile(r"^F=(\d+) hdgeom:.* comp=(\d+)x(\d+) xstart=(-?\d+)")
step2 = re.compile(r"^F=(\d+) step2info:.* xstart=(-?\d+)")

session = -1
last_frame = -1
sess_start_line = 0
hits = defaultdict(list)        # (session, frame) -> [(ai,cos,cel,x,y,sw,sh,sort,sx,sy,bw,bh)]
rooms = defaultdict(list)       # session -> [(frame, room)]
comps = {}                      # session -> (hdW, hdH) from hdgeom
xs = defaultdict(dict)          # session -> frame -> xstart
sess_lines = defaultdict(int)   # session -> line count
sess_first_last = {}            # session -> (firstF, lastF)

with open(LOG, "r", errors="replace") as fh:
    lineno = 0
    for line in fh:
        lineno += 1
        s = line.rstrip("\n")
        m = fre.match(s)
        if not m:
            continue
        fr = int(m.group(1))
        if fr < last_frame:
            session += 1
            sess_start_line = lineno
        last_frame = fr
        sess_lines[session] += 1
        f0, l0 = sess_first_last.get(session, (fr, fr))
        sess_first_last[session] = (f0, fr)
        rm = room.match(s)
        if rm:
            rooms[session].append((int(rm.group(1)), int(rm.group(2))))
        gm = geom.match(s)
        if gm:
            comps[session] = (int(gm.group(2)), int(gm.group(3)))
            xs[session][fr] = int(gm.group(4))
        sm = step2.match(s)
        if sm:
            xs[session].setdefault(fr, int(sm.group(2)))
        h = hit.search(s)
        if h:
            hits[(session, fr)].append(tuple(map(int, h.groups())))

def room_at(s, fr):
    r = None
    for f, rm in rooms.get(s, []):
        if f <= fr:
            r = rm
        else:
            break
    return r

def xstart_at(s, fr):
    d = xs.get(s, {})
    if fr in d:
        return d[fr]
    best = None
    for f in sorted(d):
        if f <= fr:
            best = d[f]
        else:
            break
    return best

CAB = {46: 130, 47: 129}

print(f"Log: {LOG}")
print(f"erkannte Sitzungen: {session + 1}")
print(f"letzte Sitzung: {session}, F {sess_first_last[session]}, Zeilen {sess_lines[session]}")

# Sitzungen mit Cabana-Kostuemen
sess_cab = defaultdict(lambda: defaultdict(list))
for (s, fr), hs in hits.items():
    for h in hs:
        if CAB.get(h[0]) == h[1]:
            sess_cab[s][fr].append(h)

print("\n== Sitzungen mit actor46/costume0130 oder actor47/costume0129 ==")
for s in sorted(sess_cab):
    frames = sess_cab[s]
    allhits = [h for hs in frames.values() for h in hs]
    acts = Counter(h[0] for h in allhits)
    cels = defaultdict(Counter)
    for h in allhits:
        cels[h[0]][h[2]] += 1
    rms = sorted(set(room_at(s, fr) for fr in frames))
    fmin, fmax = min(frames), max(frames)
    comp = comps.get(s)
    print(f"  Sitzung {s}: F {fmin}..{fmax}, {len(frames)} Frames, "
          f"{len(allhits)} HIT-Zeilen, rooms={rms}, comp={comp}, "
          f"actors={dict(sorted(acts.items()))}, cels={ {a: dict(c) for a, c in cels.items()} }")

# Detailanalyse ueber alle Cabana-Sitzungen zusammen
print("\n== Detail je (Sitzung,Frame,Aktor) ==")
pairs = 0
multi = 0
same_cel_diff_pos = 0
same_cel_same_pos = 0
diff_cel = 0
hist = Counter()
pos_examples = []
for (s, fr), hs in sorted(hits.items()):
    cab = [h for h in hs if CAB.get(h[0]) == h[1]]
    if not cab:
        continue
    by_actor = defaultdict(list)
    for h in cab:
        by_actor[h[0]].append(h)
    for ai, sel in by_actor.items():
        pairs += 1
        hist[len(sel)] += 1
        if len(sel) > 1:
            multi += 1
            celgroups = defaultdict(list)
            for h in sel:
                celgroups[h[2]].append(h)
            if any(len(v) > 1 for v in celgroups.values()):
                for cel, v in celgroups.items():
                    if len(v) > 1:
                        poss = set((h[3], h[4]) for h in v)
                        if len(poss) > 1:
                            same_cel_diff_pos += 1
                            if len(pos_examples) < 20:
                                pos_examples.append((s, fr, ai, cel, sorted(poss)))
                        else:
                            same_cel_same_pos += 1
            else:
                diff_cel += 1

print(f"  (Frame,Aktor)-Paare gesamt: {pairs}")
print(f"  davon >1 HIT-Zeile: {multi}")
print(f"  Zeilen/Paar-Verteilung: {dict(sorted(hist.items()))}")
print(f"  gleiche cel, VERSCHIEDENE pos: {same_cel_diff_pos}")
print(f"  gleiche cel, gleiche pos: {same_cel_same_pos}")
print(f"  >1 Zeile nur verschiedene cels: {diff_cel}")
for ex in pos_examples:
    print(f"    Sitzung {ex[0]} F={ex[1]} actor={ex[2]} cel={ex[3]} pos varianten={ex[4]}")

# Pro Frame: Actor 46 und 47, Cel, Position, Sort, scl, blit als Tabelle
print("\n== Frames mit beiden Aktoren (Auszug, erstes/letztes je Sitzung + Sprünge) ==")
for s in sorted(sess_cab):
    frames = sorted(sess_cab[s])
    print(f"-- Sitzung {s}: {len(frames)} Frames --")
    show = frames if len(frames) <= 12 else frames[:6] + frames[-6:]
    for fr in show:
        r = room_at(s, fr)
        x = xstart_at(s, fr)
        parts = []
        for h in sorted(sess_cab[s][fr], key=lambda z: z[0]):
            parts.append(f"a{h[0]} cos={h[1]:04d} cel={h[2]} pos=({h[3]},{h[4]}) "
                         f"surf={h[5]}x{h[6]} sort={h[7]} scl={h[8]},{h[9]} blit={h[10]}x{h[11]}")
        print(f"  F={fr} room={r} xstart={x}: " + " | ".join(parts))

# Zeitfenster, in dem beide Aktoren im sichtbaren HD-Fenster liegen
# HD-Fenster: 0..hdW-1 (hdW aus comp=).  off-screen-Warnung ab pos>=hdW.
print("\n== Sichtbares HD-Fenster (0..hdW-1) ==")
for s in sorted(sess_cab):
    comp = comps.get(s)
    if not comp:
        continue
    hdW = comp[0]
    vis = []
    for fr in sorted(sess_cab[s]):
        hs = sess_cab[s][fr]
        pos46 = [h for h in hs if h[0] == 46]
        pos47 = [h for h in hs if h[0] == 47]
        if not pos46 or not pos47:
            continue
        # Actors sichtbar, wenn 0 <= pos < hdW (Anker im Fenster)
        v46 = any(0 <= h[3] < hdW for h in pos46)
        v47 = any(0 <= h[3] < hdW for h in pos47)
        if v46 and v47:
            vis.append(fr)
    if vis:
        print(f"  Sitzung {s} hdW={hdW}: beide sichtbar in {len(vis)} Frames "
              f"{vis[0]}..{vis[-1]}")
    else:
        print(f"  Sitzung {s} hdW={hdW}: kein Frame mit beiden Ankern im Fenster")

# ---------------------------------------------------------------------------
# Gegenprobe zur Orchestrator-Vorzaehlung: dieselben Zahlen einmal
# (a) sitzungsbewusst (Frame = (Sitzung,F)) und (b) nur nach F-Nummer global.
# Die F-Nummer beginnt bei jedem Prozesslauf neu bei 0; ein globales
# "F=6270" ist also der 6270. Frame aus 230 verschiedenen Laeufen.
print("\n== Vorzaehlung: sitzungsbewusst vs. nur F-Nummer ==")
global_frames = defaultdict(list)   # F -> list of (session, actor)
for (s, fr), hs in hits.items():
    for h in hs:
        if CAB.get(h[0]) == h[1]:
            global_frames[fr].append((s, h[0]))
distinct_f = sorted(global_frames)
print(f"  sitzungsbewusste (Sitzung,Frame,Aktor)-Paare: {pairs}  (jede genau 1 Zeile: {pairs == hist.get(1, 0)})")
print(f"  verschiedene F-Nummern global (ohne Sitzung): {len(distinct_f)}")
print(f"  daraus gebildete (F,Aktor)-Paare: {len(distinct_f) * 2}")
multi_f = sum(1 for fr, v in global_frames.items() if len(v) > 2)
print(f"  (F,Aktor)-Paare mit >1 Zeile, wenn man Sitzungen ignoriert: {2 * multi_f} "
      f"(aus {multi_f} F-Nummern mit mehr als einer Sitzung)")
print(f"  betroffene Sitzungen: {len(sess_cab)} / {session + 1}")
print(f"  Frames der Melder-Sitzung 229 in Raum 22 mit Cabana:")
if 229 in sess_cab:
    for fr in sorted(sess_cab[229]):
        r = room_at(229, fr)
        if r != 22:
            continue
        hs = sorted(sess_cab[229][fr], key=lambda z: z[0])
        print(f"    F={fr}: " + " | ".join(
            f"a{h[0]} cos={h[1]:04d} cel={h[2]} pos=({h[3]},{h[4]}) surf={h[5]}x{h[6]} blit={h[10]}x{h[11]}"
            for h in hs))
