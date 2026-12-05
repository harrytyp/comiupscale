import re,sys,statistics,json
def parse(path):
    txt=open(path,errors='replace').read().splitlines()
    ft=[];st={'hintergrund':[],'vordergrund':[],'obj':[],'o25':[],'o26':[],'uebergabe':[],'vor':[],'maske':[],'mid':[],'gesamt':[]}
    for l in txt:
        m=re.search(r'FRAME-TIMING: avg=(\d+)ms',l)
        if m: ft.append(int(m.group(1)))
        m=re.search(r'hdperf: hintergrund (\d+) ms',l)
        if m: st['hintergrund'].append(int(m.group(1)))
        m=re.search(r'hdperf: vordergrund (\d+) ms',l)
        if m: st['vordergrund'].append(int(m.group(1)))
        m=re.search(r'hdperf: objekte\+kostueme\+schrift (\d+) ms',l)
        if m: st['obj'].append(int(m.group(1)))
        m=re.search(r'hdperf: step2\.5 objekte (\d+) ms, step2\.6 kostueme (\d+) ms',l)
        if m: st['o25'].append(int(m.group(1))); st['o26'].append(int(m.group(2)))
        m=re.search(r'hdperf: uebergabe an die grafik (\d+) ms',l)
        if m: st['uebergabe'].append(int(m.group(1)))
        m=re.search(r'hdperf: vorstufe (\d+) ms, maskenaufbau (\d+) ms, zwischenschritt (\d+) ms',l)
        if m: st['vor'].append(int(m.group(1))); st['maske'].append(int(m.group(2))); st['mid'].append(int(m.group(3)))
        m=re.search(r'hdperf: komposition gesamt (\d+) ms',l)
        if m: st['gesamt'].append(int(m.group(1)))
    return ft,st
for p in sys.argv[1:]:
    ft,st=parse(p)
    print("DATEI",p)
    print("FRAME-TIMING avg mean=%.2f min=%d max=%d n=%d"%(statistics.mean(ft),min(ft),max(ft),len(ft)))
    tot=statistics.mean(st['gesamt']) if st['gesamt'] else 0
    print("komposition gesamt mean=%.2f n=%d"%(tot,len(st['gesamt'])))
    for k in ['hintergrund','vordergrund','vor','maske','mid','o25','o26','obj','uebergabe']:
        v=st[k]
        print("  %-12s mean=%.2f n=%d"%(k,statistics.mean(v) if v else -1,len(v)))
    vals={k:(statistics.mean(v) if v else None) for k,v in st.items()}
    print("SUMME_STUFEN=%.2f (step1+fg+vor+maske+mid+step2.5+step2.6+present; 'obj' ist der Elternwert und wird nicht mitgezaehlt)"%sum((vals[k] or 0) for k in ['hintergrund','vordergrund','vor','maske','mid','o25','o26','uebergabe']))
