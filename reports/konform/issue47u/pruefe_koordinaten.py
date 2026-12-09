import re
base='/opt/data/worktrees/comi-b/reports/konform/issue47u'
pat=re.compile(r'^F=(\d+) DRAW kostuem actor=(\d+) costume=(\d+) cel=(\d+) hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(\d+)x(\d+)')
for run in ('run_ohne','run_mit'):
    n=0; bad=[]
    for line in open(f'{base}/{run}/hd_state.log', errors='replace'):
        m=pat.match(line)
        if not m: continue
        c=m.group(3)
        if c not in ('0067','0068','0069','0070'): continue
        n+=1
        hx,hy,bx,by=map(int,(m.group(5),m.group(6),m.group(7),m.group(8)))
        if (hx,hy)!=(4*bx,4*by): bad.append((m.group(1),m.group(2),c,(hx,hy),(bx,by)))
    print(run,'huhn_zeichnungen',n,'abweichungen_hd_4x8bit',len(bad),bad[:5])
