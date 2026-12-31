"""Audit the independent runs and emit a kernel-checked finite size comparison."""
import json,sys
from pathlib import Path
from .search import sha,minimum,choose,CTRL,INNER,require,target,clock,elapsed,write

def certify(out,corpus):
    start=clock()
    prices,boundary,checks,native=[json.loads((out/(file+'.json')).read_text())
                                    for file in ('prices','boundary','replays','native')]
    raw,manifest=target(corpus)
    require(prices['manifest']==native['manifest']==manifest and
            prices['output']==native['output']==sha(raw),'target')
    require(native['elf']==CTRL and native['size']==571618,'control replay')
    rows=prices['rows']+boundary['rows']
    configs=[(0,0)]+[(m,n) for n in (4,8,16,0) for m in (1,2,4,7)]
    expected=[(0,0,0)]+[(m,n,lag) for m,n in configs for lag in (0,15)]
    require([(r['mask'],r['n'],r['lag']) for r in rows]==expected,'coverage')
    require(len(checks['rows'])==len(configs),'replay count')
    require(rows[0]['hash']==CTRL and rows[0]['inner']==rows[1]['inner']==INNER,'control')
    for i,(m,n) in enumerate(configs):
        left,right=rows[1+2*i:3+2*i]
        check=checks['rows'][i]
        require((check['mask'],check['n'])==(m,n) and
                check['inner']==left['inner']==right['inner'] and check['output']==sha(raw),'replay')
        for j,h in enumerate(left['trace']):
            require(h['coded']==(15875936,2138496)[j],'coded decisions')
            if n and m&(1<<j):
                require(sum(h['grid_counts'])==(15875936,2146560)[j],'moving coverage')
        if n and m&4:require(sum(left['sidehist'])==248986,'side coverage')
    stats=boundary['stats']
    require([s['bits'] for s in stats]==[15875936,2146560,248986],'run domains')
    for s in stats:
        k=s['oriented_ones']
        require(s['measurements']==s['runs']//2+1 and s['total_grid']==minimum(s['bits'],k,k+1),
                'run measurement')
    for r in rows:
        require(r['size']==sum(r[k] for k in ('loader','digits','packed','main','side','geo','pic')),
                'byte ledger')
    sizes=[r['size'] for r in rows]
    index=choose(sizes)
    winner=(out/'winner').read_bytes()
    require(len(winner)==sizes[index] and sha(winner)==rows[index]['hash'],'winning file')
    source=f'''import Std
namespace CalgaryPrecision
def prices : List Nat := {sizes}
theorem attained : prices[{index}]? = some {sizes[index]} := by decide
theorem lower : ∀ p ∈ prices, {sizes[index]} ≤ p := by
  intro p h
  simp [prices] at h
  omega
'''
    for i,s in enumerate(stats):
        source+=f"theorem domain{i} : {s['runs']} / 2 + 1 = ({s['measurements']} : Nat) := by decide\n"
    (out/'Minimum.lean').write_text(source+'end CalgaryPrecision\n')
    stages=dict(precision=prices['total'],endpoints=boundary['total'],
                replays=checks['total'],native=native['total'],audit=elapsed(start))
    write(out/'ledger.json',dict(winner=index,bytes=len(winner),hash=sha(winner),entries=len(rows),
          images=len(set(r['inner'] for r in rows)),stages=stages,
          cpu=sum(x['cpu'] for x in stages.values()),peak=max(x['max_process_KiB'] for x in stages.values())))

if __name__=='__main__':
    certify(*map(Path,sys.argv[1:]))
