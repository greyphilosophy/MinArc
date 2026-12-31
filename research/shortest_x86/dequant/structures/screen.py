"""Fit two compact discrete models on a training prefix, then price each family."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json
import hashlib
import struct
import subprocess as sp
from ..search import clock,elapsed,write,require,sha,target
from ..stream.plan import N,LEVELS,SIGNALS,LAWS,header,encoders
from ..stream.build import checkpoint

HERE=Path(__file__).resolve().parent
INCUMBENT='49099546e4b8726823aa870ccfc70dee9e80137f6bfd7e0c1ecf38c78a3d4a2f'
INNER='a42726c6e7a0d44ad273ce086f817af142b54bf52c767cd6371b883fda6d96ee'
CONTROL=header(('15872+(((hist>>8)&232)<<5)+(hist&31)',18,4,1),LAWS[2])
P=1<<20
FLAGS=('-std=c++17 -O3 -ffp-contract=off -DINPUTS=16 -DLAYERS=16 -DRATE=13 '
       '-DBANKS=7 -DPPM_DEPTH=12 -DPPM_ESCAPE=1 -DPPM_UPDATE=1 -DCACHED_PPM').split()

def read(p):
    return json.loads(p.read_text())

def train(table):
    """Farthest-first medoids in the smoothed conditional Hankel rows."""
    v=[[((x+1)<<16)//(sum(row)+8) for x in row] for row in table]
    def dist(a,b):
        return sum((x-y)**2 for x,y in zip(v[a],v[b],strict=True))
    seeds=[max(range(64),key=lambda i:sum(table[i]))]
    nearest=[dist(i,seeds[0]) for i in range(64)]
    while len(seeds)<8:
        a=max(range(64),key=lambda i:nearest[i])
        require(nearest[a]>0,'degenerate Hankel block')
        seeds.append(a)
        nearest=[min(d,dist(i,a)) for i,d in enumerate(nearest)]
    groups=[min(range(8),key=lambda k:dist(i,seeds[k])) for i in range(64)]
    return dict(rows=table,representatives=seeds,groups=groups)

def prepare(out,cache,cal,ref,archive):
    t=clock()
    out.mkdir()
    raw,manifest=target(cal)
    b=ref.read_bytes()
    require(len(b)==572716 and sha(b)==INCUMBENT,'incumbent')
    checkpoint(archive)
    (out/'control').write_bytes(b)
    for name,digest in [('signals',SIGNALS),('levels',LEVELS)]:
        p=(cache/name).resolve(strict=True)
        with p.open('rb') as f:
            require(hashlib.file_digest(f,'sha256').hexdigest()==digest,name)
        (out/name).symlink_to(p)
    (out/'side.bin').write_bytes(b[-23977:-18275])
    (out/'expert.h').write_text(CONTROL)
    (out/'arithmetic.h').write_text(encoders())
    sp.run(['g++',*FLAGS,'-I.',HERE/'fit.cpp','-o','fit'],check=True,cwd=out)
    with (out/'signals').open('rb') as f:
        a=sp.check_output(['./fit'],cwd=out,stdin=f)
    require(len(a)==2048+8*P,'fit dimensions')
    h=train(list(map(list,struct.iter_unpack('<8I',a[:2048]))))
    require(sum(map(sum,h['rows']))==P-8,'Hankel coverage')
    w=memoryview(a)[2048:].cast('q')
    # Distinct peaks in three degree bands, each spanning both input axes.
    bands=((2,3),(4,6),(7,12))
    top=[]
    for low,high in bands:
        m=max((i for i in range(4096,P) if i&4095 and low<=i.bit_count()<=high),
              key=lambda i:abs(w[i]))
        # The selected coefficients also pass a direct character sum in bench.cpp.
        top.append(dict(band=[low,high],mask=m,coefficient=w[m]))
    d=dict(control=INCUMBENT,manifest=manifest,target=sha(raw),levels=LEVELS,signals=SIGNALS,
           pilot=P,hankel=h,peaks=top,spectrum_sha=sha(a[2048:]),time=elapsed(t))
    write(out/'fit.json',d)
    print('fit',top,h['representatives'],d['time'],flush=True)
    return d

NAMES=('hankel','low_rank','walsh','tensor','born')
def specialize(fit,plan):
    """The search host and freestanding reader use the exact same code."""
    from ..stream.plan import change
    require(len(plan)==5 and all(type(n) is int and 0<=n<=3 for n in plan),'policy')
    h,l,w,t,b=plan
    fragments=(HERE/'models.h').read_text()
    fields,rest=fragments.split('// --score--')
    score,rest=rest.split('// --odds--')
    odds,learn=rest.split('// --learn--')
    masks=[k['mask'] for k in fit['peaks']]
    groups=fit['hankel']['groups']
    require(len(groups)==64 and all(type(g) is int and 0<=g<8 for g in groups),'groups')
    require(len(masks)==3 and all(type(m) is int and 0<m<P for m in masks),'peaks')
    defs=''.join(f'#define {k} {n}\n' for k,n in zip(
        ['LOW','TRAIN','BORN','MASK0','MASK1','MASK2'],[l,t,b,*masks],strict=True))
    if not any(plan):
        return defs+CONTROL
    pre=''
    banks=[]
    if h:
        pre+='static constexpr unsigned char states[]={'+','.join(map(str,groups))+'};\n        '
        context=['states[hist&63]*32+(order&31)',
                 'states[(hist>>8)&63]*256+prefix',
                 'states[(hist>>6)&63]*64+(fails&63)'][h-1]
        banks.append('24064+'+context)
    if w:
        pre+='U wx=((fails&255)<<12)|(hist&4095);\n        '
        parity='+'.join(f'(__builtin_parity(wx&MASK{i})<<{i})' for i in range(w))
        key=['prefix','votes','hist&255'][w-1]
        banks.append('26112+('+parity+')*256+('+key+')')
    text=change(CONTROL,'    U fails=0,',fields+'    U fails=0,')
    if banks:
        text=change(text,'U idx[]={',pre+'U idx[]={')
        text=change(text,'+(fails&7)};','+(fails&7),'+','.join(banks)+'};')
        text=text.replace('weights[24064]','weights[28160]').replace('LAYERS',f'(LAYERS+{len(banks)})')
    text=change(text,'        // Linear interpolation',score+'        // Linear interpolation')
    text=change(text,'        U v=U(prob*32768);',odds+'        U v=U(prob*32768);')
    text=change(text,'        fails=2*fails',learn+'        fails=2*fails')
    return defs+text

def encode(out,d,fit,plan,full):
    d.mkdir()
    for k in ['levels','side.bin','arithmetic.h']:
        (d/k).symlink_to(out/k)
    h=specialize(fit,plan)
    (d/'expert.h').write_text(h)
    sp.run(['g++',*FLAGS,'-I.',HERE/'bench.cpp','-o','encode'],cwd=d,check=True)
    with (out/'signals').open('rb') as f:
        checks=sp.check_output(['./encode','full' if full else 'pilot','alt' if any(plan) else 'base'],
                               cwd=d,stdin=f,text=True)
    if not any(plan):
        require(list(map(int,checks.split()))==[r['coefficient'] for r in fit['peaks']],'direct spectrum')
    content=(d/'main').read_bytes()
    return dict(plan=list(plan),decisions=N if full else P,main=len(content),stream=sha(content),
                model=sha(h.encode()),readback=True)

def pilots(out,fit,jobs):
    start=clock()
    plans=[[0]*5]+[[level if i==j else 0 for i in range(5)] for j in range(5) for level in (1,2,3)]
    def task(i):
        row=encode(out,out/f'p{i}',fit,plans[i],False)
        print('pilot',i,row['plan'],row['main'],flush=True)
        return row
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows=list(pool.map(task,range(len(plans))))
    pick=[min(rows[1+i*3:4+i*3],key=lambda r:r['main'])['plan'][i] for i in range(5)]
    result=dict(rows=rows,selected=pick,jobs=jobs,time=elapsed(start))
    write(out/'pilots.json',result)
    return result

def plan_for(index,picks):
    require(0<=index<32 and len(picks)==5 and all(type(p) is int and 1<=p<=3 for p in picks),'plan')
    return [p if index>>i&1 else 0 for i,p in enumerate(picks)]

def full_streams(out,fit,screen,jobs):
    t=clock()
    def task(i):
        d=out/f's{i}'
        plan=plan_for(i,screen['selected'])
        r=encode(out,d,fit,plan,True)
        if i==0:
            require((d/'main').read_bytes()==(out/'control').read_bytes()[-521003:-23977],'baseline stream')
        r['id']=i
        write(d/'receipt.json',r)
        print('stream',i,r['main'],r['main']-497026,flush=True)
        return r
    # Begin with the incumbent, five individual offers and the full combination.
    order=sorted(range(32),key=lambda i:(min(i.bit_count(),2),i!=31,i))
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows=sorted(pool.map(task,order),key=lambda r:r['id'])
    result=dict(rows=rows,jobs=jobs,time=elapsed(t))
    write(out/'streams.json',result)
    return result
