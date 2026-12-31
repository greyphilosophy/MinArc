"""Bind native replay and exact image costs to the finite Lean table."""
import json
from math import isfinite
import re
from .search import choose, HERE, PIN, MODES

OUTPUT = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def require(ok):
    if not ok:
        raise ValueError('inconsistent neural route evidence')


def cpu(cost):
    fields = ('parent','child_user','child_system')
    require(all(isfinite(cost[k]) and cost[k]>=0 for k in (*fields,'wall')))
    return sum(cost[k] for k in fields)


def check(report, native):
    rows = report['rows']
    best = choose(rows)
    require(rows[0]["sha"]==PIN and rows[0]["total"]==569499)
    require(rows[0]["forecast"]=="2bcc1c4aa58c4a35e20c8fb7eae6e3963b7a1006b4649386370b5b3a2829a51d")
    require(best['sha']==report['winner']==native['sha'])
    require(native['exact'] and native['native'] and native['status']==0 and
            native['size']==3141622 and native['output']==OUTPUT)
    require(len(report['modes'])==4 and cpu(report['pricing'])+0.001 >=
            sum(cpu(t) for t in report['modes']))
    require(cpu(report['base'])>0 and cpu(native['cost'])>0)
    terms = []
    for i,row in enumerate(rows):
        require(row['geo']==42267 and row['main']>0 and row['packed']>0)
        require(all(type(row[k]) is int for k in ('main','packed','total')))
        require(row['total']==61369+row['main']+row['packed'])
        require(sum(g['coded'] for g in row['groups'])==18022496-8064)
        require(all(re.fullmatch('[0-9a-f]{64}',row[k]) for k in ('sha','forecast')))
        for k in ('forecast','groups','main'):
            require(row[k]==rows[i^1][k])
        terms.append(f"61369 + {row['main']} + {row['packed']}")
    require(len({x['forecast'] for x in rows})==len(MODES))
    n = best['total']
    return f"""namespace NeuralRoutePrices

-- Modes 0, 4, 5, 6, 7 in columns then rows order.
def costs : List Nat := [{', '.join(terms)}]

theorem measured : {n} ∈ costs ∧ (∀ x ∈ costs, {n} ≤ x) := by
  simp [costs]

end NeuralRoutePrices
"""


if __name__=='__main__':
    print(check(*(json.loads((HERE/file).read_text()) for file in ('prices.json','native.json'))),end='')
