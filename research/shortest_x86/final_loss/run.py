"""Recode cached forecasts and price freestanding executables."""
import json
import subprocess
from pathlib import Path
from ..suffix import bench, screen
from ..suffix.models import r, once
from ..recipe_proof.search import masks, digest
from ..tempering.build import link
from .models import generate, HERE

MENU=[(0,0)]+[(m,n) for m in (1,2,3) for n in (1,4,8,16,32,73,76,79,137,140,143)]
PINS={'cross':'aa3b77c2c080873d60ede3124d2d20e78fdf880387c26e09148a9b3070f2cde8','shared':'2bcc1c4aa58c4a35e20c8fb7eae6e3963b7a1006b4649386370b5b3a2829a51d'}
BASE={'shared':'d8e513e0b3317d302e6dd2d2b5e260af733d368e2bac1629ab6ca3d86340c06b',
      'cross':'3be3af5fc6eaaa64bd358ddc53f10caba3681b7099b3ad666a8b6ff59e0932d3'}


def selected(base):
    return [(0,0),(1,79),(3,79)]+([(1,140),(3,140)] if base=='cross' else [])


def capture(w,base,path):
    start=r.clock()
    w.mkdir()
    screen.signals(path)
    screen.compile_model(w,base,generate)
    with (w/'forecast').open('wb') as f:
        subprocess.run([w/'probe',path,str(r.N)],stdout=f,check=True)
    return r.elapsed(start)


def compile_trace(w):
    source=(r.X/'precision/trace.cpp').read_text()
    source=once(source,'#include "../../dynamics_interval.h"','#include "dynamics_interval.h"')
    source=once(source,'#include "window.h"','''#ifdef CUSTOM
#include "residual.h"
using Bias=Residual;
#else
#include "window.h"
#endif''')
    source=once(source,'if(!pass)hist[g][state[g].cell-state[g].weight]++;','')
    source=once(source,'d<=n','d<=0')
    (w/'price.cpp').write_text(source)
    for exe,flags in [('old',[]),('new',['-DCUSTOM'])]:
        subprocess.run(['g++','-O3',*flags,'-I',HERE,'-I',r.X.parent,'-I',r.X/'precision',
                        w/'price.cpp','-o',w/exe],check=True)


def price(w,base,seed,cal,forecast):
    t=r.clock()
    w.mkdir()
    pin=digest(forecast.read_bytes())
    r.check(pin==PINS[base])
    packet=bench.setup(w,seed,cal)
    header=bench.configure(w,bench.audit.read('descent')['winner'],bench.audit.read('pool')['params'],64)
    geo=bench.bank.stream(w,(0,0,0),(cal/'geo').read_bytes(),header)
    r.check(len(geo)==42267)
    packet=geo+packet[-496323-22826:]
    compile_trace(w)
    data=dict(base=base,forecast=pin,setup=r.elapsed(t),stream=[],images=[])
    best=None
    for m,n in MENU:
        start=r.clock()
        with forecast.open('rb') as f:
            counts=json.loads(subprocess.check_output([w/('old' if n<64 else 'new'),
                              str(m),str(n or 1)],stdin=f,cwd=w))
        r.check(sum(x['coded'] for x in counts)==r.N-8064)
        size=(w/'main').stat().st_size
        data['stream'].append([m,n,size])
        print(base,m,n,size,flush=True)
        if (m,n) not in selected(base):
            continue
        src,trie=generate(base,m,n or 79)
        (w/'backoff.h').write_text(trie)
        for columns in (True,False):
            elf,row=link(w,packet,columns,src)
            inner=r.handoff(elf)
            if base=='cross':
                words=masks(5)
                raw,packed,digits=r.outer(w,inner,inner[-(size+60293):],words,speed_pm=107)
                elf=r.compact(raw,words,digits)
                r.check(r.handoff(elf)==inner and len(elf)==size+61369+packed)
                row.update(sha=digest(elf),total=len(elf),packed=packed)
            if m==0 and columns:
                r.check(row['sha']==BASE[base])
            row.update(mask=m,policy=n,source=digest(src.encode()))
            data['images'].append(row)
            print('ELF',row['total'],flush=True)
            if best is None or len(elf)<best:
                best=len(elf)
                (w/'winner.run').write_bytes(elf)
        data['images'][-1]['pair']=r.elapsed(start)
    data['cost']=r.elapsed(t)
    (w/'prices.json').write_text(json.dumps(data,indent=2)+'\n')
    return data


def validate(data):
    b=data['base']
    r.check(data['forecast']==PINS[b])
    prices=data['stream']
    r.check([(m,n) for m,n,_ in prices]==MENU)
    r.check(all(type(k) is int and k>0 for _,_,k in prices))
    if b=='shared':
        lean=(HERE/'FinalLoss.lean').read_text()
        r.check(':= [\n'+',\n'.join('  '+str(tuple(row)) for row in prices)+']' in lean)
    best=min(k for _,_,k in prices)
    r.check({(m,n) for m,n,k in prices if k==best}==set(selected(b))-{(0,0)})
    images=data['images']
    r.check([(x['mask'],x['policy'],x['columns']) for x in images]==
            [(m,n,c) for m,n in MENU if (m,n) in selected(b) for c in (True,False)])
    for x in images:
        m,n=x['mask'],x['policy']
        r.check(x['main']==prices[MENU.index((m,n))][2])
        r.check(x['geo']==42267 and type(x['columns']) is bool)
        r.check(x['source']==digest(generate(b,m,n or 79)[0].encode()))
        r.check(x['packed']>0 and x['total']==61369+x['packed']+x['main'])
        r.check(len(bytes.fromhex(x['sha']))==32)
    r.check(images[0]['sha']==BASE[b])
    return images


def proof(data):
    prices=[]
    for b in ('shared','cross'):
        r.check(data[b]['base']==b)
        prices.extend((x['main'],x['packed']) for x in validate(data[b]))
    best=min(m+p+61369 for m,p in prices)
    cross=[k for _,_,k in data['cross']['stream']]
    return f"""namespace FinalLoss
def cross : List Nat := {cross}
theorem crossMinimum : cross.length = 34 ∧ {min(cross)} ∈ cross ∧
    cross.all (fun k => decide ({min(cross)} ≤ k)) = true := by decide

-- Shared then cross, screen order and columns first in each pair.
def images : List (Nat × Nat) := {prices}
def total (x : Nat × Nat) := x.1 + x.2 + 37467 + 4573 + 18249 + 1080
theorem certificate : images.length = 16 ∧ {best} ∈ images.map total ∧
    images.all (fun x => decide ({best} ≤ total x)) = true := by decide
theorem minimum (x : Nat × Nat) (h : x ∈ images) : {best} ≤ total x :=
  of_decide_eq_true (List.all_eq_true.mp certificate.2.2 x h)
end FinalLoss
"""


def cpu(c):
    return sum(c[k] for k in ('parent','child_user','child_system'))


def audit():
    from ..suffix.audit import verify_native
    data=json.loads((HERE/'results.json').read_text())
    r.check(proof(data)==(HERE/'Prices.lean').read_text())
    winner=min((x for b in ('shared','cross') for x in data[b]['images']),key=lambda x:x['total'])
    r.check(data['native']==json.loads((HERE.parent/'recipe_proof/native.json').read_text()))
    verify_native(winner,data['native'])
    costs=[data[b]['cost'] for b in ('shared','cross')]+[data['capture']]
    costs.append(data['pilot'])
    r.check(all(cpu(c)>0 for c in costs))
    return dict(total=winner['total'],sha=winner['sha'],cpu=sum(map(cpu,costs)),prior_native_cpu=cpu(data['native']['cost']))


def rebuild(w,seed,cal,signals):
    from ..champions.native import verify_pinned
    start=r.clock()
    w.mkdir()
    data={}
    for b in ('shared','cross'):
        d=w/(b+'-capture')
        capture(d,b,signals)
        data[b]=price(w/b,b,seed,cal,d/'forecast')
    r.check(proof(data)==(HERE/'Prices.lean').read_text())
    best,b=min((x['total'],b) for b in data for x in data[b]['images'])
    winner=min(data[b]['images'],key=lambda x:x['total'])
    verify_pinned(w/b/'winner.run',cal,w/'native.json',best,winner['sha'])
    return dict(total=best,cost=r.elapsed(start))
