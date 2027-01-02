"""Run from repo root with python -m research.shortest_x86.capacity.inverse BENCH."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

from .residual import MODELS

HERE = Path(__file__).resolve().parent


def check(rows, name):
    expected = {(t, s) for t in range(16) for s in range(2)
                if (t >> (2*s)) & 3 != 3*s or t == 15*s}
    if len(rows) != 26 or {r[:2] for r in rows} != expected:
        raise ValueError("incomplete machine enumeration")
    for t, s, states, misses, size in rows:
        if states != 2 - (t == 15*s) or not 0 <= misses <= 18014432 or size <= 0:
            raise ValueError("invalid replay")
        if states == 1 and size != MODELS[name if s else 'incumbent'][1]:
            raise ValueError("constant replay changed")
    return min(rows, key=lambda r: (r[4], r[2], r[:2]))


def run(bench):
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / 'inverse'
        subprocess.run(['g++', '-O3', '-fopenmp', '-I', bench/'incumbent',
                        HERE/'inverse.cpp', '-o', exe], check=True)
        for name, (digest, _, _) in MODELS.items():
            if hashlib.sha256((bench/name/'forecast').read_bytes()).hexdigest() != digest:
                raise ValueError(name)
        for name in ('shared4096', 'shared22000'):
            with (bench/'incumbent'/'forecast').open('rb') as source:
                data = subprocess.check_output([exe, bench/name/'forecast'],
                                               cwd=tmp, stdin=source, text=True)
            rows = sorted(tuple(map(int, line.split(','))) for line in data.splitlines()[1:])
            best = check(rows, name)
            print(name, best, 'maximum packed reader for strict win', 569172-61369-best[4])
            print('measured pairs', [(r[3], r[4]) for r in rows])


if __name__ == '__main__':
    run(Path(sys.argv[1]).resolve())
