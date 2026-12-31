"""Find and certify an interval cover for every priced reader."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BYTE = 1 << 27
WIN = 569445
WIN_SHA = "3be3af5fc6eaaa64bd358ddc53f10caba3681b7099b3ad666a8b6ff59e0932d3"
TRACE = "aa3b77c2c080873d60ede3124d2d20e78fdf880387c26e09148a9b3070f2cde8"
GRIDS = (1,4,16)


def check(ok):
    if not ok:
        raise ValueError("invalid or incomplete abstraction certificate")


def parse(lines):
    rows = [list(map(int,line.split())) for line in lines.splitlines()]
    validate(rows)
    return rows


def validate(rows):
    check(len(rows)==54)
    for row,(g,b) in zip(rows,((g,b) for g in GRIDS for b in reversed(range(18)))):
        check(len(row)==5+b and row[:2]==[g,1<<b])
        check(all(type(x) is int and x>=0 for x in row))
        _,_,base,best,*excess = row
        check(0 < base == rows[0][2] and best <= base)
        check(excess==sorted(excess) and excess[-1]<=base-best)


def bands(rows, overhead, incumbent):
    """Minimum number of contiguous width bands with a common relaxation."""
    validate(rows)
    table = {(g,n.bit_length()-1):(base,best,e) for g,n,base,best,*e in rows}
    out = []
    for g in GRIDS:
        for sparse in (False,True):
            paths = {0:[]}
            for hi in range(18):
                base,best,excess = table[g,hi]
                for lo in range(hi+1):
                    if lo not in paths:
                        continue
                    scaled = base-excess[hi-lo] if sparse else best+BYTE*((2**lo+1)//2)
                    floor = overhead+(scaled+BYTE-1)//BYTE
                    if floor < incumbent:
                        continue
                    candidate = paths[lo]+[[g,int(sparse),lo,hi,floor]]
                    if hi+1 not in paths or len(paths[hi+1])>len(candidate):
                        paths[hi+1]=candidate
            if 18 not in paths:
                return None
            out.extend(paths[18])
    return out


def strongest(readers):
    """Singleton bands give the tightest ticket and dense price per width."""
    floors = []
    for x in readers:
        validate(x["rows"])
        for _,n,base,best,e,*_ in x["rows"]:
            units = min(base-e,best+BYTE*((n+1)//2))
            floors.append(61379+x["reader"]["packed"]+(units+BYTE-1)//BYTE)
    return min(floors)


def validate_book(report):
    from ..recipe_proof.search import INNER
    check((report["winner"],report["trace"],report["inner"]) == (WIN_SHA,TRACE,INNER))
    gains = report["gains"]
    check([i for i,_ in gains]==list(range(1,9)))
    check(all(type(x) is int and x>=0 for pair in gains for x in pair))
    readers = report["readers"]
    check([x["tap"] for x in readers]==[0]+[i for i,_ in sorted(gains,key=lambda p:-p[1])])
    threshold = strongest(readers)
    families = []
    for record in sorted(readers,key=lambda x:x["tap"]):
        tap,info,rows = record["tap"],record["reader"],record["rows"]
        check(type(tap) is int and type(info["packed"]) is int and info["packed"]>0)
        check(info["fixed"]==61369 and info["header"]==10)
        check(len(bytes.fromhex(info["prefix_sha"]))==32)
        price = info["packed"]+61379
        cuts = bands(rows,price,WIN)
        check(cuts is not None and cuts==record["bands"])
        cuts = bands(rows,price,threshold)
        check(cuts is not None)
        check(rows[0][2]==readers[0]["rows"][0][2])
        lookup = {(g,n):(base,best,e) for g,n,base,best,*e in rows}
        for g in GRIDS:
            losses = [lookup[g,2**b][1] for b in range(18)]
            check(losses==sorted(losses,reverse=True))
            for sparse in (False,True):
                parts = []
                for grid,flag,lo,hi,_ in cuts:
                    if (grid,flag)!=(g,sparse):
                        continue
                    base,best,e = lookup[g,2**hi]
                    parts.append(f"⟨{lo},{hi},{base},{best},{e[hi-lo]}⟩")
                families.append(f"⟨{tap},{g},{str(sparse).lower()},{info['packed']},[{','.join(parts)}]⟩")
        check(len(record["samples"])==2)
        for sample,(g,n,sparse,w) in zip(record["samples"],[(1,1,True,0),(16,131072,False,65536)]):
            check((sample["grid"],sample["n"],sample["sparse"],sample["weights"])==(g,n,sparse,w))
            check(len(bytes.fromhex(sample["sha"]))==32)
            check(sample["total"]==price+w+sample["main"])
            check(sample["main"]*BYTE>=lookup[g,n][1])
            if sparse:
                check(sample["main"]==493661)
    return families


def certificate(report,prices):
    from ..recipe_proof import search as recipe
    families = validate_book(report)
    floors,sha = recipe.validate(prices,recipe.menu())
    check(sha==WIN_SHA and prices["winner"]==87 and prices["total"]==WIN)
    return ((HERE.parent/"quant"/"Envelope.lean").read_text()+"\n"+
            (HERE/"Abstract.lean").read_text().removeprefix("import Envelope")+"\n"+
            (recipe.HERE/"Recursive.lean").read_text().removeprefix("import Std")+
            "\nopen Recursive\n"+recipe.certificate(floors,87,WIN)+
            "\nnamespace NeuralAbstraction\nset_option maxRecDepth 8192\n"+
            "set_option maxHeartbeats 12000000\ndef book : List Family := [\n"+
            ",\n".join(families)+"""]
theorem checked : checkBook book 569688 = true := by decide

-- A proposed grammar may reuse the inherited proof only on the old routes.
theorem firstExpansion (x : Nat)
    (inScope : Candidate (book.take 6) x ∨ Candidate (book.drop 6) x)
    (win : x < 569445) : Candidate (book.drop 6) x := by
  refine expand _ _ 569445 ?_ x inScope win
  intro y hy
  obtain ⟨f,hm,b,p,hp,eq⟩ := hy
  have closed : (book.take 6).all (fun f => covers 569445 f.packed f.sparse 0 f.bands) = true :=
    by decide
  rw [eq]
  exact familyBound _ _ _ _ (List.all_eq_true.mp closed f hm) hp

def Extended (y : Nat) := ∃ x, Candidate book x ∧ x ≤ y

theorem neural : ∀ y, Extended y → 569688 ≤ y :=
  transfer (Candidate book) Extended id id _ (bookBound book _ checked) (fun _ h => h)

def Universe (prices : Key → Nat) (y : Nat) :=
  (∃ p, charge prices p = y) ∨ Extended y

theorem minimum (prices : Key → Nat) (sound : ∀ k, floorAt k ≤ prices k)
    (attained : prices Recursive.best = floorAt Recursive.best) :
    Universe prices 569445 ∧ ∀ y, Universe prices y → 569445 ≤ y := by
  have exactPrice : charge prices (canonical Recursive.best) = 569445 := by
    unfold charge
    rw [reachable,attained]
    simpa [canonical,plain] using physical
  refine ⟨Or.inl ⟨_,exactPrice⟩, ?_⟩
  intro y hy
  rcases hy with ⟨p,rfl⟩ | h
  · rw [← exactPrice]
    exact result prices sound attained p
  · exact Nat.le_trans (by decide : 569445 ≤ 569688) (neural y h)
end NeuralAbstraction
""")


def audit(report,native,prices,*attempts):
    import subprocess
    import tempfile
    from ..suffix.audit import verify_native
    from ..suffix.runner import cpu
    from ..suffix.models import r
    start = r.clock()
    verify_native(dict(sha=WIN_SHA),native)
    source = certificate(report,prices)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/"Check.lean"
        path.write_text(source)
        subprocess.run(["lean","-j2","-DwarningAsError=true",path],check=True)
    costs = dict(prefix=cpu(prices["cost"]),scan=cpu(report["cost"]),native=cpu(native["cost"]))
    for i,attempt in enumerate(attempts,1):
        check(attempt["sha"]==WIN_SHA and attempt["status"]==-9 and attempt["exact"] is False)
        costs[f"failed_replay_{i}"]=cpu(attempt["cost"])
    check(min(costs.values())>0 and native["peak"]>0)
    threshold = strongest(report["readers"])
    check(threshold==569688)
    cuts = [b for x in report["readers"]
            for b in bands(x["rows"],61379+x["reader"]["packed"],threshold)]
    return dict(total=WIN,gap=0,scope="recursive recipes plus covered neural corrections",
                bands=len(cuts),floor=min(b[-1] for b in cuts),cpu=costs,audit=r.elapsed(start))
