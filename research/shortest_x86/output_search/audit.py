"""Independently reprice complete prefix paths and check the measured ledgers."""
import argparse
import json
from pathlib import Path
import resource
import subprocess as sp
import tempfile

from search import HERE, CUTS, calgary, clock, digest, elapsed, layout


def require(ok, message):
    if not ok:
        raise ValueError(message)


def audit(data, primary, mutations):
    configs = []
    direct = primary['direct']
    rows = mutations['rows']
    require(len(direct)==4 and sorted(r['mask'] for r in direct)==list(range(4)), 'masks')
    require({tuple(r['state']) for r in rows} ==
            {tuple(s['proposal']) for s in mutations['steps']}, 'mutation coverage')
    require(primary['target']==mutations['target']==digest(data), 'target')
    for row in direct+rows:
        require(row['output']==primary['target'], 'reconstruction')
        require(row['bytes']==row['packet']+row['overhead'], 'price')
        mask = row.get('mask',3)
        lit, split, compact = row.get('state',[128,192,0])
        configs.append(f"{mask} {lit} {split} {compact} {row['packet']}\n")
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'oracle'
        sp.run(['g++','-O3','-std=c++17',HERE/'audit.cpp','-o',exe],check=True)
        packet = f'{len(data)} {len(configs)}\n'.encode()+data+''.join(configs).encode()
        prices = sp.check_output([exe],input=packet)
    return list(map(int,prices.split()))


def check_layouts(control, report):
    expected = []
    for cut in CUTS:
        image = layout(control,cut)
        expected.append(dict(cut=cut,bytes=len(image),sha=digest(image)))
    require(sorted(report['layouts'],key=lambda r:r['cut'])==expected,'layout ledger')
    require(report['winner']==expected[-1]['sha'] and
            report['bytes']==min(r['bytes'] for r in expected+report['direct']), 'winner')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('calgary',type=Path)
    parser.add_argument('primary',type=Path)
    parser.add_argument('mutations',type=Path)
    parser.add_argument('control',type=Path)
    args = parser.parse_args()
    start = clock()
    first = json.loads(args.primary.read_text())
    second = json.loads(args.mutations.read_text())
    check_layouts(args.control.read_bytes(), first)
    prices = audit(calgary(args.calgary),first,second)
    print(json.dumps(dict(prices=prices,total=elapsed(start),
                          peak_child_KiB=resource.getrusage(-1).ru_maxrss),indent=2))
