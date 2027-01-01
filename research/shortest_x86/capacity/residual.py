"""Run from the repository root with python -m research.shortest_x86.capacity.residual BENCH."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from .preflight import projection_curve, rank

HERE = Path(__file__).resolve().parent
RATES = [256, 2048, 16384, 262144, 1048576, 8388608]
# (private forecast digest, measured main, best packed reader)
MODELS = {
    'incumbent': ('d88f3e6c0ac3211c453cd3a01aa478633c4561eb32c98383361e15c44cad8f30',493023,14781),
    'shared4096': ('3f0c97b26a721798d5c27f339cb08894ea8c92c2ca312ff1e421db95aac40c8f',493532,14986),
    'shared22000': ('7aaae87006c90648d5afad15c146de12017461a9473bbdbba968d470988956db',493560,14951),
}


def summarize(name, output):
    digest, main, reader = MODELS[name]
    lines = [list(map(int, line.split())) for line in output.splitlines()]
    if len(lines) != 35 or lines[4] != [-1, 256, main]:
        raise ValueError('baseline or row count mismatch')
    profiles = []
    for d, block in enumerate(lines[:4], 1):
        n = 1 << d
        if len(block) != n*n:
            raise ValueError('bad block')
        rows = [block[i:i+n] for i in range(0, n*n, n)]
        errors = projection_curve(rows)
        if rank(rows) != len(errors)-1:
            raise ValueError('inconsistent rank')
        profiles.append(dict(depth=d, rank=len(errors)-1,
                             greedy99=next(k for k,e in enumerate(errors) if 100*e <= errors[0]),
                             remaining_ppm=[round(1000000*e/errors[0]) if errors[0] else 0
                                            for e in errors]))
    if [r[:2] for r in lines[5:]] != [[d,k] for d in range(5) for k in RATES]:
        raise ValueError('unexpected grid')
    prices = [size for _,_,size in lines[5:]]
    return dict(forecast=digest, main=main, packed=reader, total=main+reader+61369,
                profiles=profiles, corrected_main=prices,
                max_extra_bytes_for_strict_win=main-min(prices)-1)


def replay(root):
    root = root.resolve()
    header = root/'incumbent'/'fork.h'
    if hashlib.sha256(header.read_bytes()).hexdigest() != 'e0157c3df688bd4cdcaf8a68a94e0f383e2158d17e029ad49f6f709910cda1fe':
        raise ValueError('unexpected implied decisions header')
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'measure'
        subprocess.run(['g++','-std=c++17','-O3','-I',header.parent,HERE/'residual.cpp',
                        '-o',exe],check=True)
        for name,(digest,_,_) in MODELS.items():
            with (root/name/'forecast').open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest() != digest:
                    raise ValueError(name)
                f.seek(0)
                yield name, summarize(name,subprocess.check_output([exe],stdin=f,cwd=tmp))


def certificate(rows):
    out = ['import Std', '', 'namespace Preflight.Residual', '']
    for name,(_,main,packed) in MODELS.items():
        prices = rows[name]['corrected_main']
        out += [f'def {name}Prices : List Nat := {prices}',
                f'theorem {name}Grid : {name}Prices.length = 30 ∧',
                f'    {main} ∈ {name}Prices ∧',
                f'    {name}Prices.all (fun p => decide ({main} ≤ p)) = true := by decide',
                f'theorem {name}Cost (p extra : Nat) (hp : p ∈ {name}Prices) :',
                f'    569173 + extra ≤ 61369 + {packed} + p + extra := by',
                f'  have h : {main} ≤ p := of_decide_eq_true',
                f'    (List.all_eq_true.mp {name}Grid.2.2 p hp)',
                '  omega', '']
    return '\n'.join(out+['end Preflight.Residual',''])


if __name__ == '__main__':
    print(json.dumps(dict(replay(Path(sys.argv[1]))),indent=2))
