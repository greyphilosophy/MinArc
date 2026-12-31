"""Build, audit or resume the symbolic x86-64 loader frontier."""
import json, sys, subprocess
from pathlib import Path
import reachability as q
from reachability import HERE, r


HEADER=bytes.fromhex('7f454c46020101')


def split(prefix,budget):
    """Lazy byte grammar. Unknown programs are never executed."""
    if len(prefix)>budget:return 'over-budget',()
    if not prefix.startswith(HEADER[:len(prefix)]):return 'wrong-format',()
    tag='unresolved' if len(prefix)>=len(HEADER) else 'incomplete'
    return tag, (() if len(prefix)==budget else
                 (prefix+bytes([b]) for b in range(256)))


def raw_frontier(budget):
    p=b''
    ledger=[]
    for i in range(len(HEADER)):
        tag,children=split(p,budget)
        live=[c for c in children if split(c,budget)[0]!='wrong-format']
        if len(live)!=1 or tag!='incomplete':raise ValueError('prefix partition')
        ledger.append(dict(prefix=p.hex(),stop=tag,excluded=255,keep=live[0].hex()))
        p=live[0]
    return dict(budget=budget,ledger=ledger,open=p.hex(),status=split(p,budget)[0])


def audit(a):
    if (a['fingerprint']!=q.fingerprint() or a['open'] or a['outside']!='unresolved'
        or [x['mode'] for x in a['regions']]!=[0,1,2]):raise ValueError('coverage')
    s=a['setup']
    if (s['reference'],s['inner'],s['output'],s['members'],s['bytes'])!=(
        q.BASE,q.INNER,q.TARGET,14,3141622):raise ValueError('replay')
    if a['regions'][0]['control']['sha']!=q.BASE:raise ValueError('reference')
    n=len(q.PAIRS)
    for row in a['regions']:
        sites=row['sites']
        if (len(sites)!=n+1 or sites[-1]!=[2,6] or len(row['neighbors'])!=n or
            row['status']!='attained' or row['best']['size']!=row['lower'] or
            any(type(i)!=int or i<0 for pair in sites for i in pair)):
            raise ValueError('grammar')
        if any(row[k]!=v for k,v in q.frontier(row['fixed'],sites).items()):
            raise ValueError('frontier')
        keys=[[int(i in (8,11)) for i in range(n)],[0]*n,[1]*n,row['key']]+[
            [b^(i==j) for j,b in enumerate(row['key'])] for i in range(n)]
        for k,x in zip(keys,[row['control'],row['baseline'],row['alternate'],row['best'],*row['neighbors']],strict=True):
            if (x['size']!=row['fixed']+x['jump']+sum(pair[b] for pair,b in zip(sites,k))
                or x['jump'] not in [2,6] or x['inner']!=q.INNER):
                raise ValueError('width or decoder')
    top=min(a['regions'],key=lambda x:x['lower'])
    if a['raw']!=raw_frontier(top['lower']-1):raise ValueError('missing raw region')
    return top


def certificate(a):
    top=audit(a)
    src=(HERE/'Reachability.lean').read_text()+'\nopen Reach\nset_option maxRecDepth 4096\n'
    src+='\n'+(HERE/'PrefixSpace.lean').read_text().removeprefix('import Std')
    for row in a['regions']:
        i=row['mode']
        g=','.join(f'({x},{y})' for x,y in row['sites'])
        src+=f"""
def g{i} : Grammar := [{g}]
def f{i} : Nat := {row['fixed']}
theorem size{i} : f{i} + floorCost g{i} = {row['lower']} := by decide
theorem count{i} : 2 ^ (g{i}.length - 1) = {2**len(q.PAIRS)} := by decide
"""
    n=top['lower']
    m=top['mode']
    tag=['left','right; left','right; right'][m]
    return src+f"""
def menu (n : Nat) := Layout f0 g0 n ∨ Layout f1 g1 n ∨ Layout f2 g2 n
theorem noShorter (k : Nat) (h : menu k) : {n} ≤ k := by
  rcases h with ha | hb | hc
  · have h0 := lower ha
    rw [size0] at h0
    omega
  · have h1 := lower hb
    rw [size1] at h1
    omega
  · have h2 := lower hc
    rw [size2] at h2
    omega
theorem minimum : menu {n} ∧ ¬ ∃ k, menu k ∧ k < {n} := by
  apply certify (menu := menu) _ (fun _ h => h) noShorter
  {tag}
  exact ⟨_, attained _, Nat.le_of_eq size{m}⟩
theorem nativeMinimum (valid : Nat → Prop) (w : valid {n})
    (coverage : ∀ k, valid k → menu k) :
    valid {n} ∧ ¬ ∃ k, valid k ∧ k < {n} :=
  certify w coverage noShorter
"""


def prove(a):
    t=r.clock()
    subprocess.run(['lean','-j1','-DwarningAsError=true','--stdin'],
                   input=certificate(a),text=True,check=True)
    return r.elapsed(t)


def finish(w,a):
    t=r.clock()
    a['raw']=raw_frontier(min(x['lower'] for x in a['regions'])-1)
    top=audit(a)
    image=(w/f"min{top['mode']}").read_bytes()
    rebuilt,_,_=q.assemble(w,top['mode'],top['key'])
    if rebuilt!=image:raise ValueError('rebuild')
    if len(image)!=top['lower'] or r.digest(image)!=top['best']['sha']:
        raise ValueError('witness')
    if not (w/'winner.run').exists():r.s.write(w/'winner.run',image)
    if (w/'winner.run').read_bytes()!=image:raise ValueError('stale output')
    inner,replay=q.launch(w,'winner.run')
    if inner!=(w/'inner').read_bytes():raise ValueError('winner')
    a['verify']=dict(timing=r.elapsed(t),replay=replay)
    a['proof']=prove(a)
    current=sum(x['timing']['cpu_s'] for x in [a['setup'],*a['regions'],a['verify']])+a['proof']['cpu_s']
    a['cpu']=dict(current=round(current,6),prior_delta8_6_build=9.738525,
                  prior_delta8_6_verify=1103.652344,including_prior=round(current+9.738525+1103.652344,6))
    q.save(w/'round16.json',a)
    print(top['best'],a['cpu'])


if __name__=='__main__':
    if sys.argv[1:]==['check']:
        print(prove(json.loads((HERE/'round16.json').read_text())))
    else:
        w,base,corpus=map(Path,sys.argv[1:])
        finish(w,q.search(w,base,corpus))
