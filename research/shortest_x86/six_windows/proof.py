"""Verify the aggregate ledger and generate the bounded Lean certificate."""
import json
import subprocess
import tempfile
from pathlib import Path
from ..suffix.audit import verify_native
from ..suffix.runner import cpu
from ..joint_windows.reader import BASE, r
from ..joint_windows import proof as five

HERE=Path(__file__).parent
UNIT=five.UNIT
SPANS=five.SPANS+((1,4,98304,458752),)


def check(ok):
    if not ok:
        raise ValueError('invalid six-window certificate')


def lengths(i):
    check(type(i) is int and 0<=i<4096)
    return five.lengths(i%1024)+[SPANS[5][i//1024]]


def ceil_bytes(q):
    return (q+UNIT-1)//UNIT


def pairs(cells,j):
    for k in range(64):
        if not k & (1<<j):
            l=k|(1<<j)
            a,b=map(sum,zip(cells[k],cells[l]))
            yield k,l,a,b


def verify_cells(cells,i,q,mask,drop=None):
    check(len(cells)==64 and all(len(p)==2 and all(type(x) is int and x>=0 for x in p) for p in cells))
    check(list(map(sum,zip(*cells)))==[66235176952677,66251196722451])
    check(sum(min(a,b) for a,b in cells)==q)
    check(sum(min(a,b) for _,_,a,b in pairs(cells,5))==five.snapshot()['floors'][i%1024])
    if drop is None:
        check(mask==sum(1<<k for k,(a,b) in enumerate(cells) if b<a))
    else:
        check(mask==sum((1<<k)|(1<<l) for k,l,a,b in pairs(cells,drop) if b<a))


def validate(d):
    i=d['index']
    spans=lengths(i)
    f,t=d['floors'],d['tied']
    check(len(f)==len(t)==4096 and len(d['by_signal'])==6 and len(d['bounds'])==2)
    for group in (f,t,d['by_signal'],d['bounds'],d['dropped']):
        check(all(type(v) is int and v>=0 for v in group))
    event,full=d['bounds']
    old=five.snapshot()['floors']
    check(0<event<=full and all(full<=f[k]<=t[k]<=old[k%1024] for k in range(4096)))
    check(i==f.index(min(f)))
    q,j,k,m=d['dropped']
    check(k<4096 and j<6 and q==min(t)==t[k]==min(d['by_signal'])==d['by_signal'][j])
    check(d['by_signal'][5]==min(old))
    for key in ('mask','main','packed','total','reduced_bytes'):
        check(type(d[key]) is int and d[key]>=0)
    verify_cells(d['cells'],i,f[i],d['mask'])
    verify_cells(d['reduced'],k,f[k],m,j)
    for idx,name in ((i,'cells'),(k,'reduced')):
        costs=[sum(min(a,b) for _,_,a,b in pairs(d[name],s)) for s in range(6)]
        check(min(costs)==t[idx] and all(x>=y for x,y in zip(costs,d['by_signal'])))
    check(sum(min(a,b) for _,_,a,b in pairs(d['reduced'],j))==q)
    check(d['main']==ceil_bytes(f[i])<d['reduced_bytes']==ceil_bytes(q)<2**20)
    check(d['packed']>0 and d['total']==61369+d['packed']+12+d['main'])
    check(len(bytes.fromhex(d['sha']))==32)
    return spans


def grid(values):
    # Pack 64 little-endian 48-bit prices per numeral to reduce Lean
    # elaboration time. The kernel expands every row before checking it.
    check(len(values)==4096 and all(0<=q<2**48 for q in values))
    words=[sum(q<<(48*j) for j,q in enumerate(values[k:k+64])) for k in range(0,4096,64)]
    return '['+','.join(map(hex,words))+'].map (unpack 64)'


def source(d):
    spans=validate(d)
    i,m,n,p,t=(d[k] for k in ('index','mask','main','packed','total'))
    event,full=d['bounds']
    tied=d['reduced_bytes']
    _,drop,idx,policy=d['dropped']
    merged=list(pairs(d['reduced'],drop))
    shorter=','.join(f'⟨{k},{a},{b}⟩' for k,_,a,b in merged)
    keys=','.join(str(k) for k,_,_,_ in merged)
    cells=','.join(f'⟨{j},{a},{b}⟩' for j,(a,b) in enumerate(d['cells']))
    return ((HERE.parent/'quant'/'Envelope.lean').read_text()+'\n'+
            (five.HERE/'Joint.lean').read_text().removeprefix('import Envelope')+'\n'+
            (HERE/'Six.lean').read_text().removeprefix('import Joint')+f'''
namespace Six
open Joint
set_option maxRecDepth 8192
set_option maxHeartbeats 40000000
def unpack : Nat → Nat → List Nat
  | 0, _ => []
  | n+1, word => word % 281474976710656 :: unpack n (word / 281474976710656)
def observed : Grid := {grid(d['floors'])}
def omitted : Grid := {grid(d['tied'])}
def selected := decode6 {i}
def mask : Policy := {m}
def bins : List Cell := [{cells}]
theorem config : spans selected = {spans} := by decide
theorem exactBin : bins.map Cell.key = List.range 64 ∧
    bill bins mask.val.testBit = oracle bins ∧ oracle bins = entry observed (index6 selected) := by decide
theorem sixthSignal :
    oracle bins = {d["floors"][i]} ∧
    tiedBill ((bins.take 32).zip (bins.drop 32)) = {five.snapshot()["floors"][i%1024]} ∧
    oracle bins < tiedBill ((bins.take 32).zip (bins.drop 32)) := by decide
theorem cuts : ∀ i : Fin 4096, ({n}-1)*unitB < entry observed i :=
  coverage _ _ (by decide +kernel)
theorem tiedCuts : ∀ i : Fin 4096, ({tied}-1)*unitB < entry omitted i :=
  coverage _ _ (by decide +kernel)
def reducedBins : List Cell := [{shorter}]
def reducedMask : Policy := {policy}
theorem tiedReplay :
    reducedBins.map Cell.key = [{keys}] ∧
    (∀ k : Fin 64, reducedMask.val.testBit k.val =
      reducedMask.val.testBit (k.val ^^^ {1<<drop})) ∧
    bill reducedBins reducedMask.val.testBit = oracle reducedBins ∧
    oracle reducedBins = entry omitted {idx} := by decide
theorem reducedFloor (x : Plan) (xs : List Cell) (pick : Nat → Bool) (b : Nat)
    (h : entry omitted (index6 x) ≤ oracle xs) (tr : Stream xs pick b) : {tied} ≤ b := by
  have cut : ({tied}-1)*unitB < entry omitted (index6 x) := tiedCuts _
  have bound := floorBound _ _ _ tr
  unfold unitB at cut bound
  omega
theorem strictPayload (run : Stream bins mask.val.testBit {n})
    (x : Plan) (xs : List Cell) (pick : Nat → Bool) (b : Nat)
    (h : entry omitted (index6 x) ≤ oracle xs) (tr : Stream xs pick b) :
    Valid observed selected mask {n} ∧ {n} + {tied-n} ≤ b :=
  ⟨⟨bins,exactBin.2.2.symm,exactBin.1,run⟩,reducedFloor x xs pick b h tr⟩
theorem winner (run : Stream bins mask.val.testBit {n}) :
    Feasible6 observed {p} {t} ∧
    (∀ b, Feasible6 observed {p} b → {t} ≤ b) ∧
    min 569283 (min 570913 {t}) = {min(569283,t)} := by
  have ans := minimum6 observed {p} {n} cuts selected mask
    ⟨bins,exactBin.2.2.symm,exactBin.1,run⟩
  exact ⟨ans.1,ans.2,by decide⟩
theorem remaining (xs : List Cell) (pick : Nat → Bool) (b : Nat)
    (tr : Stream xs pick b) :
    (oracle xs = {event} → {n} ≤ b + {n-ceil_bytes(event)}) ∧
    (oracle xs = {full} → {n} ≤ b + {n-ceil_bytes(full)} ∧
      (∀ table, 4096 ≤ table → size {p} {n} ≤ fixed + {p} + 4 + table + b)) := by
  have bound := floorBound _ _ _ tr
  unfold unitB at bound
  unfold size
  constructor
  · omega
  · intro eq
    exact ⟨by omega,by intros; omega⟩
theorem cannotBeatControl (xs : List Cell) (pick : Nat → Bool) (b k : Nat)
    (tr : Stream xs pick b) (eq : oracle xs = {full}) (many : 14 ≤ k) :
    569283 ≤ fixed + {p} + 4 + 2^(k-3) + b := by
  have bound := floorBound _ _ _ tr
  have table := tableFloor k many
  unfold unitB at bound
  unfold fixed
  omega
theorem budget (packed : Nat) : size packed {n} < 569283 ↔ packed ≤ {569282-61369-12-n} := by
  unfold size fixed
  omega
end Six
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
                header=12,omitted=d['reduced_bytes'],bounds=list(map(ceil_bytes,d['bounds'])),
                fixed=61369,joint=d['total'],minimum=min(569283,570913,d['total']),
                cpu=costs,audit=r.elapsed(start))


def snapshot():
    return json.loads((HERE/'results.json').read_text())
