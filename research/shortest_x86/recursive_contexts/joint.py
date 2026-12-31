from tree import *
def certify():
    start=clock()
    src=P('CalgaryRecursive.lean').read_text()
    require(sha(src.encode())==json.loads(P('proof.json').read_text())['sha'])
    grid=json.loads(P('search.json').read_text())
    outer=json.loads(P('outer.json').read_text())
    rows=[]
    for r in grid['rows']:
        rows.append(dict(name=r['name'],loader=1094,main=r['main'],packed=r['packed'],total=r['total'],sha=r['elf']))
    for b in outer['batch']:rows.extend(b['rows'])
    plans={r['name']:r for r in grid['rows']}
    require(len(plans)==21 and len(rows)==63)
    costs=set()
    for r in rows:
        n,l=r['name'],r['loader']
        require((n,l) not in costs)
        costs.add((n,l))
        r['plan']=plans[n]['plan']
        r['file']=str(P('runs')/n/{1094:'out.run',1091:'outer105.run',1086:'outer100.run'}[l])
        b=P(r['file']).read_bytes()
        require(len(b)==r['total']==l+r['main']+r['packed']+61758)
        require(sha(b)==r['sha'] and sha(b[-23977-r['main']:-23977])==plans[n]['sha'])
    best=min(rows,key=lambda r:r['total'])
    shutil.copy(best['file'],'final.run')
    fmt=lambda x:'⟨⟨%d,%d,%d,⟨%d,%d⟩⟩,%d⟩'%(*x['plan'],x['main'],x['packed'],x['loader'])
    src+="""
namespace Stream
structure Build where
  model : Row
  loader : Nat
deriving DecidableEq
def size (b : Build) := b.model.price.main + b.model.price.packed + 37781 + 5702 + 18275 + b.loader
def builds : List Build := [
"""+',\n'.join(fmt(x) for x in rows)+']\n'
    src+="""
def finalBuild : Build := %s
theorem membership : builds.length = 63 ∧ finalBuild ∈ builds ∧ size finalBuild = %d := by decide
theorem bestBuild (v : Build) (hv : v ∈ builds) :
    size finalBuild ≤ size v := by
  have h : builds.all (fun x => decide (size finalBuild ≤ size x)) = true := by decide
  exact of_decide_eq_true (List.all_eq_true.mp h v hv)
#print axioms membership
#print axioms bestBuild
end Stream
"""%(fmt(best),best['total'])
    P('Joint.lean').write_text(src)
    r=sp.run(['lean','Joint.lean'],text=True,capture_output=True)
    print(r.stdout,r.stderr,flush=True)
    r.check_returncode()
    require('sorryAx' not in r.stdout)
    P('joint.json').write_text(json.dumps(dict(rows=rows,minimum=best,source=sha(src.encode()),axioms=r.stdout,time=elapsed(start)),indent=2))
    print(best)
if __name__=='__main__':certify()
