"""Compare OCM1 selection against the previous menu, one thread per build."""
from pathlib import Path
import json
import random
import subprocess
import sys
import tempfile

from bench_deflate import cases, clock, elapsed, digest
from bench_minarc import environment
import standalone as s


def measure(data, options=('--ocm1',)):
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        src = root/'input'
        exe = root/'restore'
        src.write_bytes(data)
        start = clock()
        report = json.loads(subprocess.check_output(
            [sys.executable,s.ROOT/'standalone.py',src,exe,*options]))
        report['build'] = elapsed(start)
        src.unlink()
        start = clock()
        decoded = subprocess.check_output([exe],cwd=root,env={})
        report['decode'] = elapsed(start)
        if (decoded!=data or exe.stat().st_size!=report['output_bytes']
                or report['output_bytes']>report['previous_bytes']):
            raise ValueError('size or recovery mismatch')
        report['sha256'] = digest(data)
        return report


def examples(folder):
    block = random.Random(42).randbytes(2048)
    yield 'random4k',random.Random(42).randbytes(4096)
    yield 'repeat16k',block*8
    for name,data in cases(folder):
        if name in ('pair','mixed','calgary-solid'):
            yield name,data
        if name=='book1':
            yield 'book1-prefix',data[:32768]


if __name__=='__main__':
    print(json.dumps(environment()),flush=True)
    for name,data in examples(Path(sys.argv[1])):
        print(json.dumps(dict(case=name,**measure(data))),flush=True)
