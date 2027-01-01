"""Report changes in Expert and the static arrays affected by the switches."""
import json
import subprocess
import tempfile
from pathlib import Path
from ..suffix.screen import HERE
from ..tempering.build import r
from .model import MENU, generate


def measure():
    start = r.clock()
    sizes = {}
    head = (HERE/'probe.cpp').read_text().split('int main(')[0]
    with tempfile.TemporaryDirectory() as d:
        w = Path(d)
        for name,parts in MENU.items():
            src,trie = generate(name)
            (w/'adaptive_expert.h').write_text(src)
            (w/'backoff.h').write_text(trie)
            arrays = ['weights']
            if 'adaptive' in parts:
                arrays.append('second')
            if 'recall' in parts:
                arrays.append('recent')
            expr = '+'.join('sizeof(Expert::'+x+')' for x in arrays)
            (w/'size.cpp').write_text(head+'int main(){printf("%zu %zu",sizeof(Expert),'+expr+');}')
            subprocess.run(['g++','-O2','size.cpp','-o','size'],cwd=w,check=True)
            sizes[name] = list(map(int,subprocess.check_output([w/'size']).split()))
    return dict(sizes=sizes,cost=r.elapsed(start))


if __name__=='__main__':
    print(json.dumps(measure(),indent=2))
