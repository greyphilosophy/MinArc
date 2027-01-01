"""Kernel-check the search certificate with no private corpus or binaries."""
import json
import subprocess
import tempfile
from pathlib import Path
from ..suffix.audit import verify_native
from ..suffix.runner import cpu
from .reader import BASE, HEADER, HERE, r

UNIT=1<<27
SPANS=((8,16,32,64),(128,256,512,1024),(1536,2048,4096,8192),
       (12288,16384,32768,65536),(131072,196608,233472,327680))


def check(ok):
    if not ok:
        raise ValueError('invalid joint window certificate')


def lengths(i):
    check(type(i) is int and 0<=i<1024)
    return [v[(i>>(2*j))&3] for j,v in enumerate(SPANS)]


def validate(d):
    i=d['index']
    spans=lengths(i)
    floors=d['floors']
    check(len(floors)==1024 and all(type(q) is int and 0<q<=66235176952677 for q in floors))
    check(i==floors.index(min(floors)))
    cells=d['cells']
    check(len(cells)==32 and all(len(p)==2 and all(type(x) is int and x>=0 for x in p) for p in cells))
    check(list(map(sum,zip(*cells)))==[66235176952677,66251196722451])
    check(sum(min(a,b) for a,b in cells)==floors[i])
    for k in ('mask','main','packed','total'):
        check(type(d[k]) is int and d[k]>=0)
    check(d['mask']==sum(1<<j for j,(a,b) in enumerate(cells) if b<a))
    check(d['main']==(floors[i]+UNIT-1)//UNIT and d['main']<2**22)
    check(0<d['packed'] and d['total']==61369+d['packed']+HEADER.size+d['main'])
    check(len(bytes.fromhex(d['sha']))==32)
    # Prior four-window and five-window conditional optimum at the old lengths.
    check(floors[598]==66207079970756)
    return spans


def source(d):
    spans=validate(d)
    i,m,n,p,t=(d[k] for k in ('index','mask','main','packed','total'))
    best=min(t,569283)
    cells=','.join(f'⟨{j},{a},{b}⟩' for j,(a,b) in enumerate(d['cells']))
    chunks = ",".join("#v"+str(d["floors"][i:i+32]) for i in range(0,1024,32))
    return ((HERE.parent/'quant'/'Envelope.lean').read_text()+'\n'+
            (HERE/'Joint.lean').read_text().removeprefix('import Envelope')+f'''
namespace Joint
set_option maxRecDepth 8192
set_option maxHeartbeats 12000000
def observed : Floors := #v[{chunks}]
def selected := decode {i}
def mask : Fin (2^32) := {m}
def bins : List Cell := [{cells}]
theorem config : lengths selected = {spans} := by decide
theorem exactBin : bins.map Cell.key = List.range 32 ∧
    total bins mask = oracle bins ∧ oracle bins = atIndex observed (index selected) := by decide
theorem cuts : ∀ k : Fin 1024, ({n}-1)*unitB < atIndex observed k := by
  have all : ∀ i j : Fin 32, ({n}-1)*unitB < observed[i][j] := by decide
  intro k
  exact all _ _
theorem feasibleMinimum (attain : Encoded observed selected mask {n}) :
    Feasible observed {p} {t} ∧ ∀ b, Feasible observed {p} b → {t} ≤ b :=
  sharp observed {p} {n} cuts selected mask attain
theorem minimum (payload : Choice → Fin (2^32) → Nat)
    (valid : Realizes observed payload) (replay : payload selected mask = {n}) :
    price {p} (payload selected mask) = {t} ∧
    (∀ x a, price {p} (payload selected mask) ≤ price {p} (payload x a)) ∧
    min 569283 (price {p} (payload selected mask)) = {best} := by
  rw [replay]
  refine ⟨by decide, ?_, by decide⟩
  intro x a
  exact Nat.add_le_add_left (bound observed {n} cuts payload valid x a) _
theorem budget (packed : Nat) :
    price packed {n} < 569283 ↔ packed ≤ {569282-61369-8-n} := by
  unfold price fixed
  omega
end Joint
''')


def audit(d,lean='lean'):
    start=r.clock()
    spans=validate(d)
    verify_native(dict(sha=BASE),d['base'])
    verify_native(d,d['native'])
    costs={k:cpu(d[k]) for k in ('build','search','replay_link')}
    for k in ('native','base'):
        costs[k]=cpu(d[k]['cost'])
    check(min(costs.values())>0)
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'Check.lean'
        path.write_text(source(d))
        subprocess.run([lean,'-j2','-DwarningAsError=true',path],check=True)
    return dict(lengths=spans,mask=hex(d['mask']),main=d['main'],packed=d['packed'],
                header=HEADER.size,fixed=61369,joint=d['total'],minimum=min(569283,d['total']),
                cpu=costs,audit=r.elapsed(start))


def snapshot():
    return json.loads((HERE/'results.json').read_text())
