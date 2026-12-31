"""Cross-check the fixed Calgary ledger, optional local images, and Lean prices."""
import argparse
import json
from optimality import check_claim
import math
from pathlib import Path

from audit import require
from compact_search import FORMS, HERE, digest, layout


def meter(total, parts=(), parallel=False):
    for key in ('wall','user','system'):
        value=total[key]
        require(math.isfinite(value) and value>=0,'invalid time')
        if not (parallel and key=='wall'):
            require(value+1e-4 >= sum(p[key] for p in parts),'missing cost')


def check(r, images=None):
    check_claim(r)
    old=json.loads((HERE/'grammar.json').read_text())
    require(all(r[k]==old[k] for k in ('target','start','size')) and
            r['source']==3141622,'Calgary manifest')
    cases=r['cases']
    require([(c['augment'],c['compact']) for c in cases]==
            [(a,c) for a in (False,True) for c in (False,True)],'case coverage')
    rows=[]
    for i,c in enumerate(cases):
        ref=cases[i-i%2]
        require(c['predictions']==8*r['source'],'trace length')
        for key in ('trace_sha','packet_sha'):
            require(len(c[key])==64 and c[key]==ref[key],'encoder mismatch')
        family='aug-' if c['augment'] else 'seq-'
        forms=FORMS[1:] if c['compact'] else FORMS[:1]
        require([row['name'] for row in c['rows']]==[family+f for f in forms],'reader coverage')
        original=old['rows'][2 if c['augment'] else 0]
        meter(c['setup'])
        for row,form in zip(c['rows'],forms):
            rows.append(row)
            require(row['output']==r['target'] and row['packet']==original['packet'],'stream')
            if form=='reference':
                require(row['sha']==original['sha'] and row['bytes']==original['bytes'],'PR 118')
            require(row['headers']==232 and row['code']>0 and row['bss']>0 and
                    (row['trailer']==0 if form=='small' else 278<=row['trailer']<=285),
                    'layout')
            require(row['overhead']==row['headers']+row['code']+row['trailer'] and
                    row['bytes']==row['packet']+row['overhead'],'price')
            meter(row['native'])
            meter(row['total'],[row['native']])
            if images is not None:
                blob=(images/(row['name']+'.run')).read_bytes()
                require(digest(blob)==row['sha'] and len(blob)==row['bytes'],'ELF')
                start=row['headers']+row['code']
                packet=blob[start:start+row['packet']]
                require(digest(packet)==c['packet_sha'] and
                        all(row[k]==v for k,v in layout(blob,packet).items()),'payload')
        meter(c['total'],[c['setup']]+[row['total'] for row in c['rows']])
    meter(r['total'],[c['total'] for c in cases],parallel=True)
    winner=min(rows,key=lambda row:row['bytes'])
    n=winner['bytes']
    require(winner['sha']==r['winner'] and n==r['bytes'],'winner')
    terms=', '.join(f"{x['packet']} + {x['overhead']}" for x in rows)
    s,a=rows[2],rows[5]
    return f"""import Init

namespace CompactPrice

-- Sequence, then augment. Each uses reference, shared, small order.
def prices : List Nat := [{terms}]

theorem bestMeasured : {n} ∈ prices ∧ (∀ x ∈ prices, {n} ≤ x) := by
  simp [prices]

theorem reduction : {rows[4]['overhead']} + 265 ≤ {rows[3]['overhead']} ∧
    {a['overhead']} + 265 ≤ {rows[3]['overhead']} := by decide

theorem matched : {a['overhead']} = {s['overhead']} + {a['overhead']-s['overhead']} ∧
    {a['packet']} + {a['overhead']} + {s['bytes']-a['bytes']} =
    {s['packet']} + {s['overhead']} := by decide

end CompactPrice
"""


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--images',type=Path)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    ledger=json.loads((HERE/'compact.json').read_text())
    proof=check(ledger,args.images)
    path=HERE/'CompactPrice.lean'
    if args.write:
        path.write_text(proof)
    require(path.read_text()==proof,'Lean prices')
