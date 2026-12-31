"""Compare integrated neural forecasts with offline filtering on a pinned prefix."""
from pathlib import Path
import sys
import subprocess as sp
import json
import tempfile
from .search import r, source, render, compile_filter, MODES
from ..suffix.screen import signals
from ..suffix.models import once


def compare(w, path):
    start = r.clock()
    signals(path)
    n = 65536
    probe = (r.X/'suffix/probe.cpp').read_text()
    probe = once(probe,'if(n==18022496){','if(n){')
    probe = once(probe,'if(n<18022496)printf','if(!n)printf')
    base = (w/'forecast').read_bytes()[:4*n]
    r.check(len(base)==4*n)
    hashes = {}
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d/'backoff.h').write_text(render('local')[1])
        (d/'probe.cpp').write_text(probe)
        for mode in MODES[1:]:
            (d/'adaptive_expert.h').write_text(source(mode))
            sp.run(['g++','-O3','-ffp-contract=off',d/'probe.cpp','-o',d/'probe'],check=True)
            direct = sp.check_output([d/'probe',path,str(n)])
            compile_filter(d,mode)
            cached = sp.check_output([d/'recode'],input=base)
            r.check(len(cached)==4*n and cached==direct)
            hashes[mode] = r.sha256(cached).hexdigest()
    return dict(decisions=n,hashes=hashes,cost=r.elapsed(start))


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=2))
