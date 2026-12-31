"""Bind the finite Lean price list to the build and replay receipts."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIGEST = '890a64362b1ccd19ab3d6341a4e75b4f43386a9ee9835e7627648bc82bfba1bb'
OUTPUT = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def check(ok):
    if not ok:
        raise ValueError('predictive partition receipt mismatch')


def read(path):
    return json.loads(path.read_text())


def lean(rows):
    terms = ',\n'.join(f"  {r['main']} + {r['packed']} + 61369" for r in rows)
    return f"""import Init

namespace Predictive

-- In results.json order. Costs include the packed rule and all fixed spans.
def prices : List Nat := [
{terms}]

theorem minimum : 569579 ∈ prices ∧ ∀ p ∈ prices, 569579 ≤ p := by
  decide

theorem partitionMinimum :
    569603 ∈ prices.drop 2 ∧ ∀ p ∈ prices.drop 2, 569603 ≤ p := by
  decide

end Predictive
"""


def validate(data, replay, native):
    plans = data['plans']
    rows = data['rows']
    names = ['exception']+[f'{s}{k}' for k in range(2,7) for s in ('train','full')]
    check([p['name'] for p in plans]==names and data['screened']==288)
    check(len(rows)==len(replay['rows'])==24 and rows[0]['sha']==DIGEST)
    for i,(r,t) in enumerate(zip(rows,replay['rows'])):
        name = (['base']+names)[i//2]
        check(r['columns']==(i%2==0) and r['key']==name+('-rows' if i%2 else '-columns'))
        check(r['fixed']==61369 and r['total']==r['main']+r['packed']+r['fixed'])
        check(t['key']==r['key'] and t['sha']==r['sha'] and t['exact'] is True)
        if i%2:
            check(r['main']==rows[i-1]['main'])
    winner = min(rows,key=lambda z:z['total'])
    check(data['best']==winner['key']=='base-columns')
    check(native['native'] and native['status']==0 and native['exact'] and native['sha']==winner['sha'])
    check(replay['output']==native['output']==OUTPUT and replay['size']==native['size']==3141622)
    check((HERE/'Prices.lean').read_text()==lean(rows))
    return winner


def verify(folder=None):
    data = read(HERE/'results.json')
    winner = validate(data,read(HERE/'replay.json'),read(HERE.parent/'vocabulary/native.json'))
    if folder:
        from .partitions import shortlist
        scores = (folder/'scores').read_bytes()
        check(hashlib.sha256(scores).hexdigest()==data['scores_sha'])
        plans,screen = shortlist(scores)
        check(gain_lean(bands(scores,plans[-1]))==(HERE/'Gains.lean').read_text())
        check(json.loads(json.dumps(plans))==data['plans'] and len(screen)==data['screened'])
        for row in data['rows']:
            blob = (folder/(row['key']+'.run')).read_bytes()
            check(len(blob)==row['total'] and hashlib.sha256(blob).hexdigest()==row['sha'])
    return winner


def native(folder, corpus, rule=False):
    from ..champions.native import verify_pinned
    winner = verify()
    receipt = folder/'predictive-native.json'
    path = folder/'best.run'
    if rule:
        winner = min(read(HERE/'results.json')['rows'][2:],key=lambda r:r['total'])
        path = folder/(winner['key']+'.run')
        receipt = folder/'predictive-rule.json'
    verify_pinned(path,corpus,receipt,winner['total'],winner['sha'])
    return read(receipt)


def bands(scores, plan):
    import numpy as np
    from .partitions import FEATURES, STEPS
    hist = np.frombuffer(scores,dtype='<i8').reshape(2,2,len(FEATURES),256,len(STEPS))
    grid = hist[plan['fold'],:,plan['k']].sum(axis=0)
    start = 0
    data = []
    for end,step in plan['path']:
        data.append(dict(end=end,index=STEPS.index(step),values=grid[start:end].sum(axis=0).tolist()))
        start = end
    return data


def gain_lean(data):
    terms = ',\n'.join(f"  ({r['index']}, {r['values']})" for r in data)
    return f"""import Init

namespace Predictive
-- Per-region sums in microbits, in STEPS order, with the learned action index.
def bands : List (Nat × List Int) := [
{terms}]

def pooled (j : Nat) := (bands.map fun b => b.2[j]!).sum
def split := (bands.map fun b => b.2[b.1]!).sum

theorem measuredGain :
    split = 316611190 ∧ pooled 0 = 0 ∧
    ∀ j ∈ List.range 19, pooled j ≤ 0 := by
  decide

end Predictive
"""
