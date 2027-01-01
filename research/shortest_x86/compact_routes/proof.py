"""Support and cost certificates for compressed six-vote policies."""
import json
import subprocess
import tempfile
from pathlib import Path
from ..six_windows import proof as six
from ..suffix.audit import verify_native
from ..suffix.runner import cpu
from .formats import FORMATS, fold

HERE=Path(__file__).parent
CONTROL='d51ceefb3b4ea1df645868a3973680e8ab2d62db7570dddde4b2aabaa9fb75fb'


def check(ok):
    if not ok:
        raise ValueError('invalid compact policy certificate')


def frontier(d):
    # Enumerate only policies whose charge still permits a tie. Refuse
    # a different experiment rather than silently overlooking another grid.
    cap=d['main']*six.UNIT
    check([i for i,q in enumerate(d['floors']) if q<=cap]==[d['index']])
    todo=[(0,cap-d['floors'][d['index']])]
    for j,(a,b) in enumerate(d['cells']):
        todo=[(mask|(bit<<j),left-fee) for mask,left in todo
              for bit,fee in enumerate((max(a-b,0),max(b-a,0))) if fee<=left]
    return sorted(mask for mask,_ in todo)



def validate(data):
    d=six.snapshot()
    six.validate(d)
    masks=frontier(d)
    check(data['masks']==masks and len(masks)==12)
    if data['replay'] is not None:
        sizes=data['replay']['sizes']
        check(len(sizes)==len(masks) and all(type(n) is int and n>=d['main'] for n in sizes))
        check(sizes[masks.index(d['mask'])]==d['main'])
    rows=data['rows']
    check([x['name'] for x in rows]==[f.name for f in FORMATS])
    check(d['dropped'][1]==3)
    for row,f in zip(rows,FORMATS):
        i,m=(d['index'],d['mask']) if f.six else fold(*d['dropped'][2:])
        if f.six:
            check(all(f.decode(f.encode(v))==v for v in masks))
        check((row['index'],row['mask'])==(i,m))
        check(type(row['packed']) is int and row['packed']>0)
        payload=d['main'] if f.six else d['reduced_bytes']
        check(row['total']==61369+row['packed']+4+f.width+payload)
        check(len(bytes.fromhex(row['sha']))==32)
    return d


def source(data):
    d=validate(data)
    # Depth-first enumeration takes bit zero first.
    masks=sorted(data['masks'],key=lambda m:f'{m:064b}'[::-1])
    rows=data['rows']
    codes=[int.from_bytes(f.encode(r['mask']),'little') for r,f in zip(rows,FORMATS)]
    compact=min(x['total'] for x in rows)
    prices=[(x['packed'],f.width) for x,f in zip(rows,FORMATS)]
    return (six.source(d)+'\n'+(HERE/'Compact.lean').read_text().removeprefix('import Six')+f'''
namespace Compact
open Joint Six
set_option maxRecDepth 8192
set_option maxHeartbeats 40000000

theorem onlyIndex (x : Plan) (m : Policy) (n : Nat) (h : Valid observed x m n)
    (best : n ≤ {d['main']}) : index6 x = {d['index']} := by
  apply Classical.byContradiction
  intro ne
  have bad := other observed {d['index']} (index6 x) ({d['main']}*unitB) (by decide +kernel) ne
  obtain ⟨xs,eq,_,tr⟩ := h
  rw [eq] at bad
  have b := floorBound _ _ _ tr
  unfold unitB at bad b
  omega

def survivors : List Nat := {masks}
theorem checked : viable bins ({d['main']}*unitB-oracle bins) =
    survivors.map (fun m => choices bins m.testBit) ∧ survivors.length = 12 := by decide +kernel
theorem pinnedSupport (pick : Nat → Bool) (n : Nat)
    (tr : Stream bins pick n) (best : n ≤ {d['main']}) :
    ∃ m ∈ survivors, choices bins pick = choices bins m.testBit := by
  have ok := support _ _ _ _ tr best
  rw [checked.1,List.mem_map] at ok
  obtain ⟨m,hm,e⟩ := ok
  exact ⟨m,hm,e.symm⟩

theorem edgeCodes :
    restore 256 0 {codes[0]} = mask.val ∧
    restore 1 (255*2^56) {codes[1]} = mask.val ∧
    restore 256 (255*2^56) {codes[2]} = mask.val ∧
    survivors.all (fun m => m%256 == 0 && m/2^56 == 255) = true := by decide

theorem folded : ∀ k : Fin 64, Nat.testBit {codes[3]} (project k.val) =
    reducedMask.val.testBit k.val := by decide

def fee (packed width n : Nat) := fixed + packed + 4 + width + n
def layouts : List (Nat × Nat) := {prices[:3]}
theorem sixFloor (p w n : Nat) (x : Plan) (m : Policy)
    (layout : (p,w) ∈ layouts) (h : Valid observed x m n) :
    {min(x['total'] for x in rows[:3])} ≤ fee p w n := by
  obtain ⟨xs,eq,_,tr⟩ := h
  have cut := cuts (index6 x)
  rw [eq] at cut
  have b := floorBound _ _ _ tr
  simp only [layouts,List.mem_cons,List.not_mem_nil,or_false,Prod.mk.injEq] at layout
  unfold fee fixed
  unfold unitB at cut b
  omega
theorem foldFloor (x : Plan) (xs : List Cell) (pick : Nat → Bool) (b : Nat)
    (h : entry omitted (index6 x) ≤ oracle xs) (tr : Stream xs pick b) :
    {rows[-1]['total']} ≤ fee {prices[-1][0]} 4 b := by
  have bound := reducedFloor x xs pick b h tr
  unfold fee fixed
  omega

-- Work in a relaxation permitting all tables in each byte layout.
-- The two linked winners also have a representable mask (edgeCodes, folded).
def available (bytes : Nat) :=
  (∃ p w n x m, (p,w) ∈ layouts ∧ Valid observed x m n ∧ bytes = fee p w n) ∨
  (∃ x xs pick b, entry omitted (index6 x) ≤ oracle xs ∧
    Stream xs pick b ∧ bytes = fee {prices[-1][0]} 4 b)

theorem least (run : Stream reducedBins reducedMask.val.testBit {d['reduced_bytes']}) :
    available {compact} ∧ ∀ b, available b → {compact} ≤ b := by
  refine ⟨Or.inr ⟨decode6 {d['dropped'][2]},reducedBins,reducedMask.val.testBit,
    {d['reduced_bytes']},?_,run,by decide⟩,?_⟩
  · rw [complete6,tiedReplay.2.2.2]
    exact Nat.le_refl _
  · intro b feasible
    rcases feasible with ⟨p,w,n,x,m,l,h,rfl⟩ | ⟨x,xs,pick,n,h,tr,rfl⟩
    · have bound := sixFloor p w n x m l h
      omega
    · exact foldFloor x xs pick n h tr

theorem readerBudget (packed width : Nat) :
    fee packed width {d['main']} < 569173 ↔ packed + width ≤ 14535 := by
  unfold fee fixed
  omega
theorem totals :
    layouts.map (fun pw => fee pw.1 pw.2 {d['main']}) ++
    [fee {prices[-1][0]} 4 {d['reduced_bytes']}] = {[x['total'] for x in rows]} ∧
    List.foldl min {rows[0]['total']} {[x['total'] for x in rows]} = {compact} ∧
    min 569173 (min 570913 (min 570944 {compact})) = 569173 := by decide
end Compact
''')


def audit(data,lean='lean'):
    start=six.r.clock()
    validate(data)
    rows=data['rows']
    best=min(rows[:3],key=lambda x:x['total'])
    verify_native(dict(sha=CONTROL),data['base'])
    costs={k:cpu(v) for k,v in data['reference'].items()}
    costs.update({x['name']:cpu(x['cost']) for x in rows})
    costs['pruning']=cpu(data['pruning'])
    ties=None
    if data['replay'] is not None:
        costs['replay']=cpu(data['replay']['cost'])
        ties=data['replay']['sizes'].count(six.snapshot()['main'])
    for row in [best,rows[-1]]:
        verify_native(row,data[row['name']])
    for k in ('base',best['name'],rows[-1]['name']):
        costs['native_'+k]=cpu(data[k]['cost'])
    check(min(costs.values())>=0)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'Check.lean'
        path.write_text(source(data))
        subprocess.run([lean,'-j2','-DwarningAsError=true',path],check=True)
    return dict(survivors=len(data['masks']),ties=ties,
                six=best['total'],
                compact=min(row['total'] for row in rows),minimum=569173,
                cpu=costs,audit=six.r.elapsed(start))


def snapshot():
    return json.loads((HERE/'results.json').read_text())
