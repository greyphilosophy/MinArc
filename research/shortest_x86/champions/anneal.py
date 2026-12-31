"""Anneal the actual encoded segmentation, reprice the existing decoder."""
from pathlib import Path
import json
import re
import subprocess
import sys
from .bank import r, ANCHOR, stream, synthesize

HERE=Path(__file__).resolve().parent


def learned(spans):
    return 'static constexpr Span plan[]={' + ','.join(
        '{%d,%d,%d}' % tuple(x) for x in spans) + '};\n'


def search(w,control,geo,compact=False):
    w.mkdir()
    t=r.clock()
    r.reader_inputs(w)
    blob=control.read_bytes()
    r.check(r.sha256(blob).hexdigest()==ANCHOR)
    packet=r.handoff(blob)[-(42581+496323+22826):]
    raw=geo.read_bytes()
    inc=w/'learned.inc'
    template=inc.read_text()
    initial=[list(map(int,m)) for m in re.findall(r'\{(-?\d+),(\d+),(\d+)\}',template)]
    r.check(sum(abs(x[0]) for x in initial)==25600)
    inc.write_text(learned(initial).replace('constexpr',''))
    flags=(w/'reader').read_text().split('#include "composition.h"')[0].replace('#include "patch.h"','')
    src=(r.X/'composition.h').read_text().replace('struct Direct {','static double price;\nstruct Direct {')
    src=src.replace('q[count++]={a,f};','price+=28-__builtin_log2(double(f));')
    (w/'composition.h').write_text(src)
    (w/'fit.cpp').write_text('#include <cstdio>\n#define ENCODE_REGION\n'+flags+
                             (HERE/'fit.inc').read_text())
    subprocess.run(['g++','-O3','-ffp-contract=off','-I',w,'-I',r.X,'fit.cpp','-o','fit'],cwd=w,check=True)
    if compact:
        trials=[]
        for seed in (511909,529104,561481):
            out=subprocess.check_output([w/'fit',str(seed)],input=raw)
            trials+=json.loads(out)[1:]
    else:
        trials=json.loads(subprocess.check_output([w/'fit'],input=raw))
    report=dict(screen=r.elapsed(t),trials=trials,rows=[])
    print([i[0] for i in trials],flush=True)
    (w/'trials.json').write_text(json.dumps(trials))
    (w/'adaptive_expert.h').write_text(synthesize('control'))
    digits=min(json.loads((r.X/'shared.json').read_text())['rows'],key=lambda d:d['total'])
    masks=r.parse_masks(bytes.fromhex(digits['digits']))
    for index,(loss,spans) in enumerate(trials):
        start=r.clock()
        inc.write_text(learned(spans))
        data=stream(w,(0,0,0),raw)
        payload=data+packet[42581:]
        src=r.decoder(w,496323,False).replace('cursor=42581;',f'cursor={len(data)};')
        src=src.replace('packet+538904','packet+'+str(len(data)+496323))
        inner=r.image(w,src,payload)
        elf,packed,count=r.outer(w,inner,payload[4800:],masks)
        elf=r.compact(elf,masks,count)
        r.check(r.handoff(elf)==inner)
        digest=r.sha256(elf).hexdigest()
        if not compact and not index:
            r.check(digest==ANCHOR)
        report['rows'].append(dict(total=len(elf),packed=packed,geo=len(data),
                                   sha=digest,cost=r.elapsed(start)))
        print(index,len(data),len(elf),flush=True)
        (w/f'{index}.run').write_bytes(elf)
        report['cost']=r.elapsed(t)
        (w/('compact.json' if compact else 'annealed.json')).write_text(json.dumps(report)+'\n')


if __name__=='__main__':
    search(*(Path(p).resolve() for p in sys.argv[1:4]),compact=sys.argv[4:]==["compact"])
