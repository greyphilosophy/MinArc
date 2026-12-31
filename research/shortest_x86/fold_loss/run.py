"""Opt-in Calgary final-loss folds. The public inputs are only measurements."""
import json
import subprocess
from pathlib import Path
from ..suffix import bench,screen
from ..suffix.models import r
from ..tempering.build import link
from ..recipe_proof.search import masks
from ..final_loss.run import BASE,PINS,cpu
from ..champions.native import verify_pinned
from .cache import capture,digest,compile_cached
from .models import generate,PLANS

HERE=Path(__file__).resolve().parent


def save(path,obj):
    path.write_text(json.dumps(obj,indent=2)+'\n')


def pilot(w,signals,features):
    t=r.clock()
    w.mkdir()
    screen.signals(signals)
    losses={}
    for name in PLANS:
        src,trie=generate(name)
        (w/'backoff.h').write_text(trie)
        compile_cached(w,src)
        result=subprocess.check_output([w/'cached',signals,'524288',features])
        losses[name]=float(result.split()[0])
        print(name,losses[name],flush=True)
    save(w/'screen.json',dict(losses=losses,cost=r.elapsed(t)))


def price(w,seed,cal,signals,features,names=PLANS):
    t=r.clock()
    w.mkdir()
    screen.signals(signals)
    r.check(features.stat().st_size==r.N*16)
    pin=digest(features)
    packet=bench.setup(w,seed,cal)
    header=bench.configure(w,bench.audit.read('descent')['winner'],bench.audit.read('pool')['params'],64)
    geo=bench.bank.stream(w,(0,0,0),(cal/'geo').read_bytes(),header)
    r.check(len(geo)==42267)
    packet=geo+packet[-496323-22826:]
    subprocess.run(['g++','-O3','-I',w,r.X/'precision/trace.cpp','-o',w/'trace'],check=True)
    data=dict(features=pin,setup=r.elapsed(t),rows=[])
    best=None
    for name in names:
        start=r.clock()
        src,trie=generate(name)
        (w/'backoff.h').write_text(trie)
        compile_cached(w,src)
        with (w/'forecast').open('wb') as out:
            subprocess.run([w/'cached',signals,str(r.N),features],stdout=out,check=True)
        forecast=digest(w/'forecast')
        if name=='control':
            r.check(forecast==PINS['cross'])
        with (w/'forecast').open('rb') as f:
            counts=json.loads(subprocess.check_output([w/'trace','0','8'],cwd=w,stdin=f))
        r.check(sum(x['coded'] for x in counts)==r.N-8064)
        size=(w/'main').stat().st_size
        print(name,'main',size,flush=True)
        if name in ('exact16','exact256'):
            with (w/'forecast').open('rb') as f:
                check_exact(w,name,f,features.parent/'forecast')
        for columns in (True,False):
            elf,row=link(w,packet,columns,src)
            inner=r.handoff(elf)
            words=masks(5)
            raw,packed,digits=r.outer(w,inner,inner[-(size+60293):],words,speed_pm=107)
            elf=r.compact(raw,words,digits)
            r.check(r.handoff(elf)==inner and len(elf)==size+61369+packed)
            row.update(sha=r.sha256(elf).hexdigest(),total=len(elf),packed=packed,
                       name=name,source=r.sha256(src.encode()).hexdigest(),forecast=forecast)
            if name=='control' and columns:
                r.check(row['sha']==BASE['cross'])
            print(name,columns,len(elf),flush=True)
            data['rows'].append(row)
            if best is None or len(elf)<best:
                best=len(elf)
                (w/'winner.run').write_bytes(elf)
        data['rows'][-1]['pair']=r.elapsed(start)
        data['cost']=r.elapsed(t)
        save(w/'results.json',data)
    return data


def check_exact(w,name,f,control):
    r.check(digest(control)==PINS['cross'])
    subprocess.run(['g++','-O2',HERE/'compare.cpp','-o',w/'compare'],check=True)
    subprocess.run([w/'compare',control,'79' if name=='exact16' else '140'],stdin=f,check=True)


def read(p):
    return json.loads(p.read_text())


def validate(data):
    losses=data['screen']['losses']
    r.check(list(losses)==list(PLANS) and all(0<x<524288 for x in losses.values()))
    r.check(data['capture']['features']=='b7a7bf4982efb092cdefb42420158fe6634ec2a16f08f192c2bc3bead2f343f1')
    rows={}
    r.check(len(data['batches'])==2)
    for i,batch in enumerate(data['batches']):
        r.check(batch['features']==data['capture']['features'])
        r.check([(x['name'],x['columns']) for x in batch['rows']]==
                [(n,c) for n in PLANS[i::2] for c in (True,False)])
        rest=cpu(batch['cost'])-cpu(batch['setup'])-sum(
            cpu(x['pair']) for x in batch['rows'] if not x['columns'])
        r.check(0<=rest<1)
        for x in batch['rows']:
            name=x['name']
            r.check(type(x['columns']) is bool and x['geo']==42267)
            r.check(all(type(x[k]) is int and x[k]>0 for k in ('main','packed','total')))
            r.check(x['total']==x['main']+x['packed']+61369)
            r.check(x['source']==r.sha256(generate(name)[0].encode()).hexdigest())
            r.check(isinstance(x['forecast'],str) and isinstance(x['sha'],str))
            r.check(len(bytes.fromhex(x['forecast']))==len(bytes.fromhex(x['sha']))==32)
            rows[name,x['columns']]=x
    for name in PLANS:
        for key in ('main','forecast'):
            r.check(rows[name,True][key]==rows[name,False][key])
    for name in ('exact16','exact256'):
        r.check(rows[name,True]['main']==493659)
    r.check(rows['control',True]['forecast']==PINS['cross'])
    r.check(rows['control',True]['sha']==BASE['cross'])
    return [rows[n,c] for n in PLANS for c in (True,False)]


def certificate(data):
    rows=validate(data)
    pairs=[(x['main'],x['packed']) for x in rows]
    best=min(x['total'] for x in rows)
    return f"""namespace FoldLoss
-- PLANS order, columns first within each pair. Actual measurements are premises.
def prices : List (Nat × Nat) := {pairs}
def total (x : Nat × Nat) := x.1 + x.2 + 37467 + 4573 + 18249 + 1080
theorem measured : prices.length = 24 ∧ {best} ∈ prices.map total ∧
    prices.all (fun p => decide ({best} ≤ total p)) = true := by decide
theorem minimum (x : Nat × Nat) (h : x ∈ prices) : {best} ≤ total x :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 x h)
end FoldLoss
"""


def audit():
    from ..suffix.audit import verify_native
    data=read(HERE/'results.json')
    rows=validate(data)
    winner=min(rows,key=lambda x:x['total'])
    verify_native(winner,data['native'])
    r.check(certificate(data)==(HERE/'Prices.lean').read_text())
    costs=[data[k]['cost'] for k in ('screen','capture')]
    costs.append(data['native']['cost'])
    costs.extend(batch['cost'] for batch in data['batches'])
    r.check(len(data['extra'])==1)
    for attempt in data['extra']:
        r.check(attempt['sha']==winner['sha'] and attempt['status']==-9)
        r.check(attempt['native'] and not attempt['exact'] and attempt['size']==0)
        costs.append(attempt['cost'])
    r.check(all(cpu(c)>0 for c in costs))
    return dict(name=winner['name'],total=winner['total'],sha=winner['sha'],cpu=sum(map(cpu,costs)))


def rebuild(w,seed,cal,signals):
    start=r.clock()
    w.mkdir()
    cap=capture(w/'cache',signals)
    features=w/'cache/features'
    pilot(w/'pilot',signals,features)
    batches=[price(w/str(i),seed,cal,signals,features,PLANS[i::2]) for i in range(2)]
    data=dict(capture=cap,batches=batches,screen=read(w/'pilot/screen.json'))
    rows=validate(data)
    r.check(certificate(data)==(HERE/'Prices.lean').read_text())
    best=min(rows,key=lambda x:x['total'])
    i=PLANS.index(best['name'])%2
    verify_pinned(w/str(i)/'winner.run',cal,w/'native.json',best['total'],best['sha'])
    return dict(winner=best,cost=r.elapsed(start))
