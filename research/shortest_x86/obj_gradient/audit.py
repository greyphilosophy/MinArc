"""Offline checks, or reproduce using the private single_keep build directory."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PINS = {
    'forecast': 'e8df51cb416702dbaa4da22c7b9b2726d2cb6a7217a7ecebad962c3ce1ae3379',
    'fork.h': 'e0157c3df688bd4cdcaf8a68a94e0f383e2158d17e029ad49f6f709910cda1fe',
    'side': '7a9543b64ab27ff60cc0bc274143f053c81a51e657b60e31178796cca43b4bf7',
}
CONTROL = 'b41500bf553a22d424a38eb25496af8cbdb12e25608b4654bf9d7ac67596919f'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bench(src):
    for name, pin in PINS.items():
        require(digest(src/name) == pin, name)
    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp)
        (w/'side').write_bytes((src/'side').read_bytes())
        (w/'fork.h').write_bytes((src/'fork.h').read_bytes())
        subprocess.run(['g++', '-O3', '-std=c++17', '-I', w, HERE/'screen.cpp',
                        '-o', w/'screen'], check=True)
        with (src/'forecast').open('rb') as f:
            result = subprocess.check_output([w/'screen'], cwd=w, stdin=f)
        require(digest(w/'control') == CONTROL, 'control')
        require(digest(w/"candidate") == "6e20f212528153d1d4c382039b163a843d446a1f42f8397a53e9805cd68435fc", "joint")
        manifest = (HERE.parents[1]/'calgary.sha256').read_text().splitlines()
        require(digest(w/'recovered') == next(line.split()[0] for line in manifest
                                              if line.endswith('  obj2')), 'obj2')
        return result.decode()


def rows(text):
    reader = csv.reader(io.StringIO(text))
    require(next(reader) == 'feature,g,h,step,main,tail_microbytes'.split(','), 'columns')
    entries = []
    for name, *values in reader:
        g, h, k, main, tail = map(int, values)
        require(name.isidentifier() and main > 0, 'name or size')
        require(h >= 0 and abs(k) <= 32 and abs(512*65536*g+2*h*k) <= h,
                'quadratic step')
        entries.append((name,g,h,k,main,tail))
    require(len(entries) == len(set(r[0] for r in entries)) == 63, 'coverage')
    require(entries[0] == ('baseline',0,0,0,493002,0), 'baseline')
    require(entries[-1][0] == 'joint', 'joint')
    require([entries[i][0] for i in (0, 55, 56, 57, 51, 58, 59)] ==
            ['baseline', 'sign', 'sign_lane', 'sign_op', 'opcode_sign',
             'sign_op_bit', 'sign_op_phase'], 'architecture witness labels')
    return entries


def proof(text):
    trials = rows(text)
    lines = [f'  ⟨{g}, {h}, {k}, {m}, {t}⟩' for _,g,h,k,m,t in trials]
    return '''import Gradient

namespace ObjGradient

-- Same order as results.csv. Tail is ideal savings in millionths of a byte.
def measured : List Trial := [
''' + ',\n'.join(lines) + '''
]

set_option maxRecDepth 8192 in
set_option maxHeartbeats 2000000 in
theorem measuredFrontier :
    measured.length = 63 ∧
    measured.all valid = true ∧
    measured.head?.map Trial.main = some 493002 ∧
    measured.getLast?.map Trial.main = some 492839 ∧
    measured.all (fun r => decide (492839 ≤ r.main)) = true ∧
    (measured.drop 1).all (fun r => decide (0 ≤ r.tail)) = true := by decide

theorem overheadLimit (extra : Nat) :
    net 492839 extra < 493002 ↔ extra ≤ 162 := by unfold net; omega

end ObjGradient
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bench', type=Path)
    args = parser.parse_args()
    text = (HERE/'results.csv').read_text()
    if args.bench:
        require(bench(args.bench) == text, 'replay mismatch')
    require(proof(text) == (HERE/'GradientPrices.lean').read_text(), 'stale evidence')
    print('feature                main   saved   second half (ideal bytes)')
    for name, _, _, _, size, tail in sorted(rows(text), key=lambda r: r[4]):
        print(f'{name:22} {size} {493002-size:5}   {tail/1e6:8.3f}')


if __name__ == '__main__':
    main()
