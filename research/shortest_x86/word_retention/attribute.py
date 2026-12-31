"""Word frequency bins after coding, in ideal bits on the text lanes."""
import json
from pathlib import Path
import subprocess
import sys

from ..suffix.models import r
from .models import HERE, PLANS


def measure(out,files):
    start = r.clock()
    out.mkdir()
    subprocess.run(['g++','-O3',HERE/'loss.cpp','-o',out/'loss'],check=True)
    rows = {}
    for name,path in files.items():
        with path.open('rb') as f:
            rows[name] = json.loads(subprocess.check_output([out/'loss'],stdin=f))
    data = dict(rows=rows,cost=r.elapsed(start))
    (out/'loss.json').write_text(json.dumps(data,indent=2)+'\n')
    return rows


if __name__=='__main__':
    names = ('cross4096',*PLANS)
    measure(Path(sys.argv[1]).resolve(),dict(zip(names,map(Path,sys.argv[2:]),strict=True)))
