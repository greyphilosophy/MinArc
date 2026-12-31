from tree import *
t=clock()
j=json.loads(P('search.json').read_text())
w=j['best']
seen={}
path=[]
log=[]
for depth,step in enumerate(j['history']):
    require(depth==step['depth'] and depth<4)
    parent=tuple(step['parent'])
    if path:require(path[-1]==parent)
    else:path.append(parent)
    for p in step['children']:
        p=tuple(p)
        require(p not in seen and all(parent[k]==p[k] for k in range(3) if k!=depth%3))
        path.append(p)
        d=OUT/name(p)
        h,n=program(path[-1])
        require((d/'expert.h').read_text()==h)
        r=json.loads((d/'row.json').read_text())
        require(list(p)==r['plan'] and n==16 and r in j['rows'])
        blob=(d/'out.run').read_bytes()
        require(sha(blob)==r['elf'] and len(blob)==r['total']==r['packed']+r['main']+62852)
        require(sha(blob[-23977-r['main']:-23977])==r['sha'])
        seen[p]=r
        path.pop()
        require(program(path[-1])[0]==(OUT/name(parent)/'expert.h').read_text())
    winner=min(seen,key=lambda p:(seen[p]['total'],p))
    require(list(winner)==step['winner'])
    path.append(winner)
    log.append([depth,list(parent),list(winner)])
require(len(seen)==len(j['rows']) and seen[winner]==w)
require((OUT/name((8,5,0))/'out.run').read_bytes()==P('control.run').read_bytes())
shutil.copy(OUT/name(winner)/'out.run','winner.run')
src=''.join(P(s+'.lean').read_text() for s in ['Shtuka','Rules','Recursive'])
src+='\nstructure Row where\n  d : Nat\n  b : Nat\n  r : Nat\n  price : Price\nderiving DecidableEq\n'
fmt=lambda r:'⟨%d,%d,%d,⟨%d,%d⟩⟩'%(*r['plan'],r['main'],r['packed'])
src+='def measured : List Row := [\n'+',\n'.join(fmt(r) for r in j['rows'])+']\n'
src+='''
def selected : Row := %s
def valid (x : Row) := decide (2 ≤ x.b ∧ x.b ≤ 6 ∧ x.b ≤ x.d ∧ x.d+ (9-x.b) ≤ 32 ∧ x.r < 7)
set_option maxHeartbeats 2000000
theorem checked : measured.length = %d ∧ measured.all valid = true ∧
    selected ∈ measured ∧ total selected.price = %d := by decide
theorem minimum (x : Row) (h : x ∈ measured) :
    total selected.price ≤ total x.price := by
  have a : measured.all (fun y => decide (total selected.price ≤ total y.price)) = true := by decide
  exact of_decide_eq_true (List.all_eq_true.mp a x h)
#print axioms minimum
#print axioms checked
#print axioms inBank
#print axioms rangeScale
#print axioms depth
#print axioms switchPolicy
end Stream
'''%(fmt(w),len(seen),w['total'])
P('CalgaryRecursive.lean').write_text(src)
res=sp.run(['lean','CalgaryRecursive.lean'],capture_output=True,text=True)
print(res.stdout,res.stderr,flush=True)
res.check_returncode()
require('sorryAx' not in res.stdout)
P('proof.json').write_text(json.dumps(dict(transitions=log,sha=sha(src.encode()),output=res.stdout,time=elapsed(t)),indent=2))
