"""Cross4096 compact champion with finite Hurwitz post-mixer votes."""
import json
from pathlib import Path
import resource
import subprocess
import sys

from .search import HERE, tables
from ..output_search.benford_neural import replay
from ..predictive.search import r, prepare, source, image, once, FIXED

MODES = (1,2,3,4,7,8,15)
CONTROL = '4bd0d48c15a94b193f23274dec7036c295549c47a2805fc4e0dd56ebb3e88b0e'


def header(mode):
    if mode not in MODES:
        raise ValueError(mode)
    return (f'#define MINARC_HURWITZ {mode}\nnamespace bf {{\n'
            'using byte=unsigned char; using word=unsigned;\n'
            +tables()+(HERE/'rank.h').read_text()+(HERE/'neural.h').read_text()
            +'}\n#undef MINARC_HURWITZ\n')


def reader(w,n,mode):
    src=source(w,n,False,None)
    src=once(src,"for (Init *f = initBegin; f != initEnd; f++)\n    (*f)();","(*initBegin)();")
    if mode:
        src=once(src,'class Der{',header(mode)+'class Der{')
        src=once(src,'post.forecast(pr)*2+1','bf::predict15(post.forecast(pr))*2+1')
        src=once(src,'post.learn(y);pru();','bf::learn15(y);post.learn(y);pru();')
    return src


def bench(w,base):
    start=r.clock()
    w.mkdir()
    packet,masks=prepare(w,base)
    link=once((w/'image.ld').read_text(),'*(.init_array*)','KEEP(*(.init_array*))')
    (w/'image.ld').write_text(link+'\nASSERT(initEnd-initBegin == 8, "expected one initializer")\n')
    subprocess.run(['g++','-O3','-I',w,HERE.parent/'precision/trace.cpp','-o',w/'trace'],check=True)
    report=dict(setup=r.elapsed(start),rows=[])
    for mode in (0,*MODES):
        t=r.clock()
        data=replay(w,w/'forecast',mode,header) if mode else (w/'forecast').read_bytes()
        stats=json.loads(subprocess.check_output([w/'trace','0','8'],input=data,cwd=w))
        main=(w/'main').read_bytes()
        if not mode:
            r.check(main==packet[42267:-22826])
        payload=packet[:42267]+main+packet[-22826:]
        src=reader(w,len(main),mode)
        inner=image(w,src,payload,extra_flags=['-ffunction-sections','-fdata-sections'],gc=True)
        elf,packed,count=r.outer(w,inner,payload[4800:],masks)
        blob=r.compact(elf,masks,count)
        r.check(len(blob)==FIXED+len(main)+packed and r.handoff(blob)==inner)
        digest=r.sha256(blob).hexdigest()
        if not mode:
            r.check(digest==CONTROL)
        (w/f'{mode}.run').write_bytes(blob)
        row=dict(mode=mode,main=len(main),packed=packed,fixed=FIXED,total=len(blob),
                 sha=digest,forecast=r.sha256(data).hexdigest(),groups=stats,cost=r.elapsed(t))
        print(mode,len(main),packed,len(blob),flush=True)
        report['rows'].append(row)
        report.update(cost=r.elapsed(start),peak_kib=max(resource.getrusage(i).ru_maxrss for i in (0,-1)))
        (w/'prices.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    bench(*(Path(x).resolve() for x in sys.argv[1:]))
