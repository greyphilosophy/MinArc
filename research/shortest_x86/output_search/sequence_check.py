"""Bind the measured packet and ELF prices to the Lean table."""
import json
from optimality import check_claim
import sys
from pathlib import Path
from audit import require
from sequence_search import GRID, digest

HERE=Path(__file__).resolve().parent


def check(r, control='5fddfedccc5d76e527ea2544e0550c87da970fd5d0eea253960f4c5256973620'):
    check_claim(r)
    require(r['size']==246814 and r['target']=='3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124','target')
    prices=r['prices']
    rows=r['rows']
    require(len(prices)==8 and len(rows)==3,'coverage')
    require(rows[0]['sha']==control,'control')
    out='import Init\n\nnamespace SequencePrice\n'
    for i in (0,1):
        group=prices[i*4:i*4+4]
        value=min(group)
        require(rows[i+1]['plan']==list(GRID[i*4+group.index(value)]),'promotion')
        out+=f'''
def sample{i} : List Nat := {group}
theorem prefixMin{i} : {value} ∈ sample{i} ∧ (∀ x ∈ sample{i}, {value} ≤ x) := by
  simp [sample{i}]
'''
    for row in rows:
        require(row['packet']+row['overhead']==row['bytes'] and row['output']==r['target'],'image')
    for k in ('wall','user','system'):
        require(r['total'][k]+1e-6>=r['screen'][k]+sum(x['total'][k] for x in rows),'meter')
    best=min(rows,key=lambda x:x['bytes'])
    n=best['bytes']
    require(r['bytes']==n and r['winner']==best['sha'],'winner')
    terms=', '.join(f"{x['packet']} + {x['overhead']}" for x in rows)
    return out+f'''
def full : List Nat := [{terms}]
theorem bestMeasured : {n} ∈ full ∧ (∀ x ∈ full, {n} ≤ x) := by
  simp [full]

end SequencePrice
'''


if __name__=='__main__':
    r=json.loads((HERE/'sequence.json').read_text())
    source=check(r)
    path=HERE/'SequencePrice.lean'
    if '--write' in sys.argv:
        path.write_text(source)
    require(path.read_text()==source,'table')
    if '--image' in sys.argv:
        require(digest(Path(sys.argv[sys.argv.index('--image')+1]).read_bytes())==r['winner'],'hash')
