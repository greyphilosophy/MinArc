"""Check grid coverage, ledger accounting and the Lean price table."""
import argparse
import json
from pathlib import Path

from audit import require
from predict import HERE, digest
from rate import POLICIES
from specialize import GRID

TARGET = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'
CONTROL = 'ac34d3b6a78ba7c8b8c5cf7bc913e1ccf131bd6b081d4c8c95237e99357ec9bd'


def check(report, image=None):
    rows = report['rows']
    require(report['target']==TARGET and report['size']==3141622, 'manifest')
    require([(r['policy'],r['name']) for r in rows]==list(enumerate(POLICIES)), 'coverage')
    require(len({r['sha'] for r in rows})==len(rows), 'distinct images')
    require(rows[0]['sha']==CONTROL and rows[0]['bytes']==702488, 'control')
    screen = report['screen']
    require(screen['size']==131072 and
            [tuple(row['gains']) for row in screen['rows']]==GRID, 'screen coverage')
    require(min(screen['rows'],key=lambda r:r['packet'])['gains']==screen['best'],
            'promoted schedule')
    for row in rows:
        require(row['output']==TARGET and row['source']==3141622, 'native replay')
        require(row['index']==9 and row['tokens'] is False, 'grammar')
        require(row['packet']>=4 and row['overhead']>=232 and
                row['bytes']==row['packet']+row['overhead'], 'price')
        for k in ('user','system','wall'):
            require(min(row['native'][k],row['encode_with_compile'][k])>=0 and
                    row['native'][k]+row['encode_with_compile'][k]<=row['total'][k]+1e-6,
                    'phase time')
    for k in ('user','system','wall'):
        require(sum(r['total'][k] for r in rows)+screen['total'][k]<=report['total'][k]+1e-6,'total')
    best = min(rows,key=lambda r:r['bytes'])
    require(report['winner']==best['sha'] and report['bytes']==best['bytes'], 'minimum')
    if image is not None:
        require(len(image)==best['bytes'] and digest(image)==best['sha'], 'image')
    return best


def proof(report):
    best = check(report)
    entries = ',\n  '.join(f"{r['packet']} + {r['overhead']}" for r in report['rows'])
    n = best['bytes']
    screen = [row['packet'] for row in report['screen']['rows']]
    short = min(screen)
    return f'''import Init

namespace AdaptiveRate

def sample : List Nat := {screen}

theorem sampleMin : sample.length = 24 ∧ {short} ∈ sample ∧
    (∀ price ∈ sample, {short} ≤ price) := by
  simp [sample]

def prices : List Nat := [
  {entries}]

theorem calgary : prices.length = 10 ∧ {n} ∈ prices ∧
    (∀ price ∈ prices, {n} ≤ price) ∧ {n} ≤ 702488 := by
  simp [prices]

end AdaptiveRate
'''


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--image',type=Path)
    p.add_argument('--write',action='store_true')
    args = p.parse_args()
    report = json.loads((HERE/'rates.json').read_text())
    print(check(report,args.image.read_bytes() if args.image else None))
    path = HERE/'RateMinimum.lean'
    source = proof(report)
    if args.write:
        path.write_text(source)
    require(path.read_text()==source,'Lean table')
