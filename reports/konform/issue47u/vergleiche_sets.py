import re, collections
base='/opt/data/worktrees/comi-b/reports/konform/issue47u'
pat=re.compile(r'^(DRAW8|DRAWHC) f=(\d+) i=(\d+) room=(-?\d+) vis=(\d+) costume=(\d+) skip=(\S+)')
for run in ('run_ohne','run_mit'):
    per=collections.defaultdict(lambda: {'DRAW8':set(),'DRAWHC':set()})
    for line in open(f'{base}/{run}/hd_state.log', errors='replace'):
        m=pat.match(line)
        if not m: continue
        kind,f,i,room,vis,cost,skip=m.groups()
        if skip=='-' and int(cost) in (67,68,69,70):
            per[int(f)][kind].add(int(i))
    diff=[(f,per[f]['DRAW8'],per[f]['DRAWHC']) for f in sorted(per) if per[f]['DRAW8']!=per[f]['DRAWHC']]
    print(run,'frames with chicken:',len(per),'frames where HD set != 8bit set:',len(diff))
    for x in diff[:20]: print(' ',x)
    # totals after return
    for lo,hi in [(14,60),(92,199)]:
        a=set().union(*[per[f]['DRAW8'] for f in per if lo<=f<=hi])
        b=set().union(*[per[f]['DRAWHC'] for f in per if lo<=f<=hi])
        print(' ',lo,hi,'8bit',sorted(a),'HD',sorted(b),'only8',sorted(a-b),'onlyHD',sorted(b-a))
