"""Price variable segment counts independently inside each reset interval."""
from pathlib import Path
import json
import subprocess
import sys
from .build import r, audit, project, validate

HERE=Path(__file__).resolve().parent


def candidates(w,cal,order=28,prior=None,wide=None):
    r.check(order in (28,64))
    start=r.clock()
    w.mkdir()
    spans=audit.read('compact')['trials'][7][1]
    if prior:
        from .combine import schedules
        spans=schedules(prior.read_text(),wide.read_text() if wide else None)[4]
    validate(spans,order)
    project.bind(w,spans)
    flags=(w/'reader').read_text().split('#include "composition.h"')[0].replace('#include "patch.h"','')
    flags=flags.replace("#define ORDER 28",f"#define ORDER {order}")
    if prior:
        flags+="#define REFINE 1\n"
    out=probe(w,flags,(w/'composition.h').read_text(),(cal/'geo').read_bytes())
    (w/'records.txt').write_bytes(out)
    (w/'cost.json').write_text(json.dumps(r.elapsed(start)))


def probe(w,flags,src,raw):
    for old,new in [
        ('struct Direct {','static Span working[4]; static int segmentCount; static double price;\nstruct Direct {'),
        ('q[count++]={a,f};','price+=28-__builtin_log2(double(f));'),
        ('for(auto span:plan){','for(int idx=0;idx<segmentCount;idx++){auto span=working[idx];')]:
        r.check(src.count(old)==1)
        src=src.replace(old,new)
    (w/'composition.h').write_text(src)
    (w/'records.cpp').write_text('#include <cstdio>\n#define ENCODE_REGION\n'+flags+
                                 (HERE/'records.inc').read_text())
    subprocess.run(['g++','-O3','-ffp-contract=off','-I',w,'-I',r.X,
                    'records.cpp','-o','records'],cwd=w,check=True)
    return subprocess.check_output([w/'records'],input=raw)


if __name__=='__main__':
    candidates(*(Path(x).resolve() for x in sys.argv[1:3]),order=int(sys.argv[3]),
               prior=Path(sys.argv[4]) if len(sys.argv)>4 else None,
               wide=Path(sys.argv[5]) if len(sys.argv)>5 else None)
