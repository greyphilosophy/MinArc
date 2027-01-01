"""Attribute ideal coding loss to files, omitting the 8,064 implied bits."""
import json
import subprocess
import tempfile
from pathlib import Path
from ..tempering.build import r
from .model import MENU

ORDER = 'book1 book2 paper1 paper2 news bib trans progc progl progp obj1 obj2'.split()


def losses(out, grid):
    start = r.clock()
    result = {}
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)
        exe = path/'trace'
        subprocess.run(['g++', '-O3', '-DFILE_LOSS', '-I', out/'keep',
                        r.X/'precision/trace.cpp', '-o', exe], check=True)
        for name in MENU:
            source = out/name
            (path/'side').write_bytes((source/'side').read_bytes())
            with (source/'forecast').open('rb') as f:
                proc = subprocess.run([exe,'0','8'], cwd=path, stdin=f,
                                      capture_output=True, check=True)
            r.check(json.loads(proc.stdout) == grid[name]['forecast']['rows'][0]['groups'])
            r.check((path/'main').read_bytes() == (source/'main').read_bytes())
            result[name] = dict(zip(ORDER, map(float, proc.stderr.split()), strict=True))
    return dict(loss=result, cost=r.elapsed(start))
