#!/usr/bin/env python3
import re, collections
LOG=".agent-runs/new52/hd_state.log"
fF=re.compile(r"^F=(\d+)\b")
# frames ordered per session with blast114/rclick
frames=collections.defaultdict(lambda:{"blast":False,"rclick":False,"count":None,"inv":None})
order=collections.defaultdict(list)
session=0; prevF=-1; F=None
for ln,line in enumerate(open(LOG,errors="replace"),1):
    m=fF.match(line)
    if m:
        f=int(m.group(1))
        if f<prevF: session+=1
        prevF=f; F=f
        if not order[session] or order[session][-1]!=f: order[session].append(f)
    if F is None: continue
    cur=frames[(session,F)]
    if "MOUSE RCLICK" in line: cur["rclick"]=True
    if "INV-BLAST obj=114" in line: cur["blast"]=True
    if "INVTICK: count=" in line:
        mm=re.search(r"count=(\d+)",line)
        if mm: cur["count"]=int(mm.group(1))
    if line.startswith("FRAMESTATE"):
        mm=re.search(r"\binv=(\d+)",line)
        if mm: cur["inv"]=int(mm.group(1))

hits=[(181,330,2097168),(181,360,2097463),(181,420,2097946),(181,450,2098160),
      (219,510,2519405),(221,450,2531556),(221,480,2531935)]
for sess,F,ln in hits:
    seq=order[sess]
    idx=seq.index(F)
    # walk back to last rclick
    rc=None
    for j in range(idx,-1,-1):
        if frames[(sess,seq[j])]["rclick"]:
            rc=seq[j]; rci=j; break
    # run start of blast114: go back while blast present OR small gaps? find first blast after rc
    starts=None
    for j in range(rci, idx+1):
        if frames[(sess,seq[j])]["blast"]:
            starts=seq[j]; si=j; break
    # count blast frames rc..F and gaps
    bl=[seq[j] for j in range(rci,idx+1) if frames[(sess,seq[j])]["blast"]]
    # detect contiguous spans
    spans=[]; cur=[bl[0]] if bl else []
    for x in bl[1:]:
        if x==cur[-1]+1: cur.append(x)
        else: spans.append((cur[0],cur[-1],len(cur))); cur=[x]
    if cur: spans.append((cur[0],cur[-1],len(cur)))
    print(f"hit L{ln} sess={sess} F={F}: lastRCLICK=F{rc} firstBlast=F{starts} "
          f"blastFrames={len(bl)} inv={frames[(sess,F)]['inv']} count={frames[(sess,F)]['count']}")
    print(f"    blast spans (start,end,n): {spans}")
