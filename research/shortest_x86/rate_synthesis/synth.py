"""Exact finite local rate synthesis, then charge each native executable."""
from bench import *
import math,os,multiprocessing as mp,shutil,re
import link,replay
ROOT=P(__file__).resolve().parent
A=ROOT/'newer'
D=ROOT/'out'
def replace(s,a,b):
    require(s.count(a)==1)
    return s.replace(a,b)
def solve(G,h):
    # Smallest minimizer of G*(q-8)+h*(q-8)^2, 0<=q<=16, h>0.
    return max(0,min(16,8+(-G+h-1)//(2*h)))
def derive(name,axis,h,values):
    gs=[round(x*1024) for x in values]
    h=round(h*1024)
    qs=[solve(x,h) for x in gs]
    require(all(all(x*(q-v)<=h*((v-8)**2-(q-8)**2) for v in range(17)) for x,q in zip(gs,qs)))
    return dict(name=name,axis=axis,h=h,G=gs,q=qs)
def arr(name,qs):
    return 'static const unsigned char '+name+'[]={'+','.join(map(str,qs))+'};\n'
def model(plan):
    s=(A/'expert.h').read_text()
    dec=(A/'decoder.cpp').read_text()
    if 'palette' in plan:
        from palette import compile_palette
        return compile_palette(s,plan),dec
    r,c=plan.get('row'),plan.get('col')
    if not (r or c):return s,dec
    additions=''
    factor=1
    if r:
        qs=r['q']
        factor*=8
        omitted=[i for i,v in enumerate(qs) if v==0] if plan.get('prune') else []
        if omitted:
            old=s.split('U idx[]={',1)[1].split('};',1)[0]
            fields=old.split(',')
            require(len(fields)==16)
            s=replace(s,old,','.join(v for i,v in enumerate(fields) if i not in omitted))
            qs=[q for q in qs if q]
            dec=replace(dec,'#define LAYERS 16','#define LAYERS '+str(len(qs)))
        additions+=arr('alphaJ',qs)
    if c:
        factor*=8
        additions+=arr('alphaK',c['q'])
    s=replace(s,'(18.f/(16*(1<<RATE)))','(18.f/('+str(factor*16)+'*(1<<RATE)))')
    s=replace(s,'        float e=(float(y)',additions+'        float e=(float(y)')
    s=replace(s,'rows[j][k]+=e*features[k];','rows[j][k]+=e'+('*alphaJ[j]' if r else '')+('*alphaK[k]' if c else '')+'*features[k];')
    return s,dec
def host(d,s,dec,cache):
    (d/'expert.h').write_text(s)
    host=(ROOT/'src/experts.cpp').read_text().replace('p>=4096','p>=32768')
    (d/'host.cpp').write_text(host)
    (d/'pasqda').mkdir()
    for file in ('recode','validate'):
        a=(ROOT/f'src/pasqda/{file}.cpp').read_text()
        a=a.split('#ifndef MINARC_CODER_ONLY')[0]
        if file=='recode':
            a=replace(a,'p>4095','p>32767').replace('>>13','>>16')
        else:
            a=a.replace('8192','65536').replace('p>=4096','p>=32768')
        (d/f'pasqda/{file}.cpp').write_text(a)
    (d/'side.bin').write_bytes((A/'inner').read_bytes()[-23977:-18275])
    (d/'levels').symlink_to(cache/'levels')
    layers=int(re.search('#define LAYERS (\\d+)',dec)[1])
    defs=f'INPUTS=16 LAYERS={layers} RATE=13 BANKS=7 PPM_DEPTH=12 PPM_ESCAPE=1 PPM_UPDATE=1 CACHED_PPM'
    sp.run(['g++','-O3','-ffp-contract=off',*['-D'+x for x in defs.split()],'host.cpp','-o','host'],cwd=d,check=True)
    with open(cache/'signals','rb') as f:sp.run(['./host'],cwd=d,stdin=f,check=True)
    return (d/'trial.bin').read_bytes()
def test(args):
    plan,cache,cal=args
    t=clock()
    d=D/plan['name']
    d.mkdir()
    s,dec=model(plan)
    raw=host(d,s,dec,cache)
    enc=elapsed(t)
    print(plan['name'],'main',len(raw),flush=True)
    t1=clock()
    info=link.build(d,s,dec,raw,newer=True)
    if plan['name']=='base':
        require((d/'winner.run').read_bytes()==(A/'candidate.run').read_bytes())
    linkcost=elapsed(t1)
    result=replay.verify(d/'winner.run',cal,ROOT/'calgary.sha256',d/'inner')
    require(result['elf']==info['sha'] and result['handoff']['inner_sha256']==info['inner'])
    info.update(plan=plan,encode=enc,build=linkcost,handoff=result['total'],time=elapsed(t))
    (d/'row.json').write_text(json.dumps(info,indent=1))
    print(plan['name'],'total',info['total'],flush=True)
    return info
def batch(name, plans, workers=3, *, cache=None, corpus=None):
    t = clock()
    # Keep the original standalone control, fit and palette entry points.
    if cache is None and corpus is None:
        cache, corpus = sys.argv[1:3]
    cache, cal = P(cache).resolve(), P(corpus).resolve()
    D.mkdir(exist_ok=True)
    with mp.get_context('fork').Pool(workers) as pool:
        rows=pool.map(test,[(p,cache,cal) for p in plans],chunksize=1)
        pool.close();pool.join()
    (D/(name+'.json')).write_text(json.dumps(dict(rows=rows,timing=elapsed(t)),indent=1))
