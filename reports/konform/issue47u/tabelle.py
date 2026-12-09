import re, collections
base='/opt/data/worktrees/comi-b/reports/konform/issue47u'
actors=[21,26,27,29,30]

def probe(run):
    per=collections.defaultdict(dict); frame=0; n=0
    for line in open(f'{base}/{run}/hd_actor_probe.log', errors='replace'):
        if not line.startswith('AKTEUR '): continue
        d=dict(re.findall(r'(\w+)=(-?\d+(?:,-?\d+)?)', line)); ai=int(d['ai'])
        if ai in actors: per[frame][ai]=d
        n+=1
        if n%80==0: frame+=1
    return per

def draw(run):
    cnt=collections.Counter(); skips=collections.defaultdict(collections.Counter)
    for line in open(f'{base}/{run}/hd_state.log', errors='replace'):
        m=re.match(r'DRAWHC f=(\d+) i=(\d+) room=(-?\d+) vis=(\d+) costume=(\d+) skip=(\S+)',line)
        if m and int(m.group(2)) in actors:
            f=int(m.group(1)); i=int(m.group(2)); sk=m.group(6)
            if sk=='-': cnt[(f,i)]+=1
            skips[i][sk]+=1
    return cnt,skips

for run in ('run_ohne','run_mit'):
    P=probe(run); C,S=draw(run)
    print('==',run)
    print('actor | pre rel (F14..60 unique) | post rel (F92..199 unique) | post room | drawn post frames | skip counts post')
    for a in actors:
        pre=sorted({P[f][a]['rel'] for f in P if 14<=f<=60 and a in P[f]})
        post=sorted({P[f][a]['rel'] for f in P if f>=92 and a in P[f]})
        rooms=sorted({P[f][a]['raum'] for f in P if f>=92 and a in P[f]})
        frames=sorted({f for (f,i) in C if i==a and f>=92})
        postskip=collections.Counter()
        # recompute skips restricted post
        for line in open(f'{base}/{run}/hd_state.log', errors='replace'):
            m=re.match(r'DRAWHC f=(\d+) i=(\d+) room=(-?\d+) vis=(\d+) costume=(\d+) skip=(\S+)',line)
            if m and int(m.group(2))==a and int(m.group(1))>=92: postskip[m.group(6)]+=1
        print(f'{a} | {pre} | {post} | {rooms} | {len(frames)} | {dict(postskip)}')
