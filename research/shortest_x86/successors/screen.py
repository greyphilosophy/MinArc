"""Compare the cached and direct bit forecasts on a prefix, then rank all plans."""
import json
import subprocess as sp
from ..sharing.run import X, clock, elapsed, check
from .models import PLANS, render


def screen(w, path, levels):
    start = clock()
    rows = {}
    for name in PLANS:
        values = []
        for cached in (True,False):
            src,trie = render(name,cached)
            (w/'adaptive_expert.h').write_text(src)
            (w/'backoff.h').write_text(trie)
            probe = X/('sharing/measure.cpp' if cached else 'suffix/probe.cpp')
            code = probe.read_text()
            if cached:
                code = code.replace('if(n==N){','if(true){').replace('if(n!=N){','if(false){')
                args = [path, levels]
            else:
                code = code.replace('if(n==18022496){','if(true){').replace('if(n<18022496)printf','if(false)printf')
                args = [path]
            (w/'test.cpp').write_text(code)
            flags = ['g++','-O3','-ffp-contract=off','-I',w,'-I',probe.parent]
            sp.run([*flags,w/'test.cpp','-o',w/'test'],check=True)
            values.append(sp.check_output([w/'test',*args,'32768'],cwd=w))
        check(values[0]==values[1] and len(values[0])==4*32768)
        (w/'adaptive_expert.h').write_text(render(name,True)[0])
        sp.run(['g++','-O3','-ffp-contract=off','-I',w,X/'sharing/measure.cpp','-o',w/'rank'],check=True)
        rows[name]=float(sp.check_output([w/'rank',path,levels,'524288'],cwd=w).split()[0])
        print(name,rows[name],flush=True)
    (w/'screen.json').write_text(json.dumps(dict(rows=rows,cost=elapsed(start)),indent=2)+'\n')
