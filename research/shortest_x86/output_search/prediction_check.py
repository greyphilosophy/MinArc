"""Bind measured prices to the finite Lean certificate and optional local ELF."""
from pathlib import Path
import argparse
import json
from optimality import check_claim
import struct

from predict import HERE, MODELS, digest
from audit import require

TARGET = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def check(report, image=None):
    check_claim(report)
    rows = report['rows']
    require(report['target']==TARGET and report['size']==3141622, 'Calgary')
    require(report['models']==json.loads(json.dumps(MODELS)), 'configuration')
    expected = [(flag,i) for flag in (False,True) for i in range(8 if flag else len(MODELS))]
    require([(r['tokens'],r['index']) for r in rows]==expected, 'grid')
    require(len({r['sha'] for r in rows})==len(rows), 'distinct programs')
    for row in rows:
        require(row['source']==(1469330 if row['tokens'] else 3141622), 'source')
        require(row['output']==TARGET, 'native replay')
        require(row['packet']>=4 and row['overhead']>=232 and
                row['bytes']==row['packet']+row['overhead'], 'cost')
        for k in ('user','system','wall'):
            require(row['total'][k]+1e-6 >= row['native'][k]+row['encode_with_compile'][k]
                    and min(row['native'][k],row['encode_with_compile'][k])>=0, 'time')
    for k in ('user','system','wall'):
        require(report['total'][k]+1e-6>=sum(r['total'][k] for r in rows)+
                report['parse_including_compile'][k], 'aggregate time')
    best = min(rows,key=lambda r:r['bytes'])
    require(best['sha']==report['winner'] and best['bytes']==report['bytes'], 'selection')
    if image is not None:
        require(len(image)==best['bytes'] and digest(image)==best['sha'], 'winner ELF')
        require(image[:6]==b'\x7fELF\x02\x01' and image[18:20]==b'\x3e\0', 'x86-64')
        headers = [struct.unpack_from('<II',image,64+i*56) for i in range(3)]
        require(headers==[(1,5),(1,6),(0x6474e551,6)], 'segments')
    return best


def certificate(report):
    best = check(report)
    terms = ',\n  '.join(f"{r['packet']} + {r['overhead']}" for r in report['rows'])
    size = best['bytes']
    return f'''import Init

namespace IndependentPrediction

-- Full linked sizes. The native evidence is checked outside Lean.
def prices : List Nat := [
  {terms}]

theorem bestMeasured :
    prices.length = 21 ∧ {size} ∈ prices ∧
    (∀ n ∈ prices, {size} ≤ n) ∧ {size} < 1473840 := by
  simp [prices]

end IndependentPrediction
'''


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--image',type=Path)
    p.add_argument('--write',action='store_true',help='regenerate the Lean table')
    args = p.parse_args()
    report = json.loads((HERE/'prediction.json').read_text())
    print(check(report,args.image.read_bytes() if args.image else None))
    path = HERE/'PredictionMinimum.lean'
    source = certificate(report)
    if args.write:
        path.write_text(source)
    require(source==path.read_text(), 'Lean table')
