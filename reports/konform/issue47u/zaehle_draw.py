import re, collections
base='/opt/data/worktrees/comi-b/reports/konform/issue47u'
pat=re.compile(r'^F=(\d+) DRAW kostuem actor=(\d+) costume=(\d+) cel=(\d+) hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(\d+)x(\d+)')
for run in ('run_ohne','run_mit'):
    per=collections.defaultdict(list)
    for line in open(f'{base}/{run}/hd_state.log', errors='replace'):
        m=pat.match(line)
        if m:
            f=int(m.group(1)); c=m.group(3)
            if c in ('0067','0068','0069','0070'):
                per[f].append((int(m.group(2)),c,(int(m.group(5)),int(m.group(6))),(int(m.group(7)),int(m.group(8)),int(m.group(9)),int(m.group(10)))))
    print('==',run)
    for label,lo,hi in [('erster Aufenthalt',14,60),('Rueckkehr',92,199)]:
        fs=[f for f in per if lo<=f<=hi]
        cnt=collections.Counter(len(per[f]) for f in fs)
        print(label,'frames_mit_huhn',len(fs),'zeichnungen_pro_frame',dict(sorted(cnt.items())))
        # duplicate same costume at different boxes within a frame
        dup=[]
        for f in fs:
            bc=collections.Counter((c,b) for _,c,b,_ in per[f])
            cc=collections.Counter(c for _,c,_,_ in per[f])
            if any(v>1 for v in cc.values()) or any(v>1 for v in bc.values()):
                dup.append((f,[(c,sum(1 for x in per[f] if x[1]==c)) for c in sorted(cc)]))
        print(' frames_mit_mehr_als_einer_zeichnung_je_kostuem',len(dup),dup[:6])
        # actors and HD vs 8bit coordinate deltas
        actors=sorted({x[0] for f in fs for x in per[f]})
        print(' akteure',actors)
        for a in actors:
            rows=[x for f in fs for x in per[f] if x[0]==a]
            hd=sorted({x[2] for x in rows}); b8=sorted({x[3][:2] for x in rows})
            print(f'  actor {a}: n={len(rows)} hd_boxes={hd} 8bit_boxes={b8}')
