"""Check promotion and replay evidence and render the measured theorem."""
from discover import GRID, HERE, digest
from audit import require
import json
from optimality import check_claim
import sys
from pathlib import Path


def check(report):
    check_claim(report)
    rows=report['rows']
    prices=report['prices']
    require(report['target']=='3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'
            and report['size']==3141622,'target')
    require(list(map(tuple,report['grid']))==GRID and len(prices)==24,'coverage')
    leaders=[min((i for i,k in enumerate(GRID) if k[2]==r),key=prices.__getitem__) for r in (0,1)]
    require([r['key'] for r in rows]==[None]+[list(GRID[i]) for i in leaders],'routing')
    require(rows[0]['sha']=='ac34d3b6a78ba7c8b8c5cf7bc913e1ccf131bd6b081d4c8c95237e99357ec9bd','control')
    for row in rows:
        require(row['packet']+row['overhead']==row['bytes'] and row['output']==report['target'],'replay')
    for k in ('user','system','wall'):
        require(report['total'][k]+1e-5>=report['screen'][k]+sum(r['total'][k] for r in rows),'meter')
    best=min(rows,key=lambda r:r['bytes'])
    require((best['sha'],best['bytes'])==(report['winner'],report['bytes']),'incumbent')
    terms=', '.join(f"{r['packet']} + {r['overhead']}" for r in rows)
    n=best['bytes']
    out='import Init\n\nnamespace IndependentGraph\n'
    for route,i in enumerate(leaders):
        group=[p for p,k in zip(prices,GRID) if k[2]==route]
        out+=f'''
def group{route} : List Nat := {group}
theorem promoted{route} : {prices[i]} ∈ group{route} ∧
    (∀ n ∈ group{route}, {prices[i]} ≤ n) := by
  simp [group{route}]
'''
    return out+f'''
def full : List Nat := [{terms}]
theorem bestMeasured : {n} ∈ full ∧ (∀ n ∈ full, {n} ≤ n) := by
  simp [full]

end IndependentGraph
'''


if __name__=='__main__':
    report=json.loads((HERE/'discovery.json').read_text())
    source=check(report)
    path=HERE/'GraphMinimum.lean'
    if '--write' in sys.argv:
        path.write_text(source)
    require(source==path.read_text(),'table')
    if '--image' in sys.argv:
        image=Path(sys.argv[sys.argv.index('--image')+1]).read_bytes()
        require(digest(image)==report['winner'] and len(image)==report['bytes'],'image')
