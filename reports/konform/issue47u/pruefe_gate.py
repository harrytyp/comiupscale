import re, collections
base='/opt/data/worktrees/comi-b/reports/konform/issue47u'

def cur_rooms(run):
    cur={}; room=None
    for line in open(f'{base}/{run}/hd_state.log', errors='replace'):
        m=re.match(r'F=(\d+) ROOM CHANGE: entering room (\d+)', line)
        if m: room=int(m.group(2))
        m=re.match(r'F=(\d+) ', line)
        if m and room is not None: cur[int(m.group(1))]=room
    return cur

def probe(run):
    per=collections.defaultdict(list); frame=0; n=0
    for line in open(f'{base}/{run}/hd_actor_probe.log', errors='replace'):
        if not line.startswith('AKTEUR '): continue
        d=dict(re.findall(r'(\w+)=(-?\d+(?:,-?\d+)?)', line))
        per[frame].append((int(d['ai']),int(d['akos']),int(d['sichtbar']),int(d['raum']),d['rel']))
        n+=1
        if n%80==0: frame+=1
    return per

for run in ('run_ohne','run_mit'):
    C=cur_rooms(run); P=probe(run)
    cand=[]
    for f,rows in P.items():
        cr=C.get(f)
        for ai,akos,sich,raum,rel in rows:
            if cr is not None and raum!=cr and akos!=0 and sich==1:
                cand.append((f,cr,ai,akos,raum,rel))
    print(run,'frames',len(P),'fremd+sichtbar+kostuem',len(cand))
    for x in cand[:30]: print(' ',x)
    # number of drawn entries total and per frame, skipping nondeterminism
    D=collections.Counter(); acts=collections.defaultdict(set)
    for line in open(f'{base}/{run}/hd_state.log', errors='replace'):
        m=re.match(r'DRAWHC f=(\d+) i=(\d+) room=(-?\d+) vis=(\d+) costume=(\d+) skip=(\S+)',line)
        if m and m.group(6)=='-':
            D[int(m.group(1))]+=1; acts[int(m.group(1))].add(int(m.group(2)))
    print(' drawn entries total',sum(D.values()),'frames',len(D),'per-frame min/max',min(D.values()),max(D.values()))
    print(' drawn actors first/second stay F14-40:',sorted(set().union(*[acts[f] for f in acts if 14<=f<=40])),
          'F92-199:',sorted(set().union(*[acts[f] for f in acts if 92<=f<=199])))
