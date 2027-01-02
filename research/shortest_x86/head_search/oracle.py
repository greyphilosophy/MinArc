"""Reprice frozen alternatives with free, outcome-aware selection."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from ..four_heads.worker import reference
from ..sharing.run import reader_inputs
from ..tier_sharing.direct import digest

HERE = Path(__file__).resolve().parent
MAIN = 'e8df51cb416702dbaa4da22c7b9b2726d2cb6a7217a7ecebad962c3ce1ae3379'
ORDER = ('incumbent', 'shared4096', 'shared22000')


def check(rows):
    if len(rows) < 4:
        raise ValueError('missing forecast')
    pairs = []
    for i, (index, changed, q, size) in enumerate(rows):
        if index != i or not 0 <= changed <= 18014432 or q > size * (1 << 27):
            raise ValueError('invalid envelope')
        if i and q > rows[i-1][2]:
            raise ValueError('adding a forecast increased minimum charge')
        pairs.append(f'({q},{size})')
    expected = ', '.join(pairs[:4])
    if expected not in ' '.join((HERE/'HeadSearch.lean').read_text().split()):
        raise ValueError('measured values differ from certificate')


def measure(main, controls, extras):
    paths = [main, *(controls/name/'forecast' for name in ORDER)]
    pins = reference()
    if [digest(p) for p in paths] != [MAIN, *(pins[n] for n in ORDER)]:
        raise ValueError('wrong control forecast')
    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp)
        reader_inputs(w)
        subprocess.run(['g++','-O3','-I',w,HERE/'oracle.cpp','-o',w/'oracle'],check=True)
        with main.open('rb') as f:
            lines = subprocess.check_output([w/'oracle', *paths[1:], *extras],cwd=w,stdin=f)
    rows = [tuple(map(int,line.split())) for line in lines.splitlines()]
    check(rows)
    for path, (_, changed, q, size) in zip(paths+extras,rows,strict=True):
        print(json.dumps(dict(added=digest(path), improved=changed, charge=q,
                              floor=(q+(1<<27)-1)>>27, replay=size)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('main','controls'):
        parser.add_argument(key,type=lambda s:Path(s).resolve())
    parser.add_argument('extras',nargs='*',type=lambda s:Path(s).resolve())
    args = parser.parse_args()
    measure(args.main,args.controls,args.extras)
