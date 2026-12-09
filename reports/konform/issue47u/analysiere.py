import re, sys, collections
base='/opt/data/worktrees/comi-b/reports/konform/issue47u'
actors={21,26,27,29,30}

def probe(run):
    per=collections.defaultdict(list); frame=0; n=0
    for line in open(f'{base}/{run}/hd_actor_probe.log', errors='replace'):
        if not line.startswith('AKTEUR '): continue
        d=dict(re.findall(r'(\w+)=(-?\d+(?:,-?\d+)?)', line))
        ai=int(d['ai'])
        per[frame].append((ai,int(d['akos']),int(d['sichtbar']),int(d['raum']),d['rel']))
        n+=1
        if n%80==0: frame+=1
    return per

def draw(run):
    per=collections.defaultdict(list)
    for line in open(f'{base}/{run}/hd_state.log', errors='replace'):
        if not line.startswith('DRAWHC '): continue
        m=re.match(r'DRAWHC f=(\d+) i=(\d+) room=(-?\d+) vis=(\d+) costume=(\d+) skip=(\S+)',line)
        if not m: continue
        f,i,room,vis,cost,skip=m.groups(); i=int(i)
        if i in actors: per[int(f)].append((i,int(room),int(vis),int(cost),skip))
    return per

for run in ('run_ohne','run_mit'):
    P=probe(run); D=draw(run)
    print('==',run,'frames',len(P),'drawframes',len(D))
    # any actor of interest with room!=14, visible+costume in probe
    for f in sorted(P):
        rows=[r for r in P[f] if r[0] in actors and r[3]!=14]
        if rows:
            print(' probe fremdraum F=%d'%f, rows)
    # drawn entries skip=- per frame for interest
    for f in sorted(D):
        rows=[r for r in D[f] if r[4]=='-']
        if rows:
            print(' drawn F=%d'%f, rows)
