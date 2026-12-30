"""Compare all charged standalone programs on identical inputs."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import zlib

from bench_deflate import cases, clock, elapsed
import standalone as s


def replay(data,blob):
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d)/'recover'
        s.write(exe,blob)
        start = clock()
        out = subprocess.check_output([exe],env={},cwd=d)
        timing = elapsed(start)
        if out!=data:
            raise RuntimeError('replay failed')
        return timing


def benchmark(name,data):
    blob,report = s.race(data,lean=True)
    report['case'] = name
    report['selected_replay'] = replay(data,blob)
    report['deflate_replay'] = replay(data,s.image(zlib.compress(data,9,-15)))
    return report


def environment():
    return dict(threads=1,zlib=zlib.ZLIB_RUNTIME_VERSION,
                compiler=subprocess.check_output(['gcc','--version'],text=True).splitlines()[0])


if __name__=='__main__':
    os.environ['OMP_NUM_THREADS']='1'
    print(json.dumps(environment()),flush=True)
    for name,data in cases(Path(sys.argv[1])):
        if name in ('ramp','pair','greeting','noise','mixed','calgary-solid'):
            print(json.dumps(benchmark(name,data)),flush=True)
