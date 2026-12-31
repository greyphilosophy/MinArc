"""Compile causal substitutions against the pinned shared plan-23 reader."""
import json
import resource
from pathlib import Path
from ..sharing import run as r
from ..sharing.experts import synthesize

HERE = Path(__file__).resolve().parent
PLANS = ('control','word',1,2,4,8,16,3,31,'replace')


def source(plan):
    r.check(plan in PLANS)
    if plan in ('control','word'):
        return synthesize(plan)
    src = synthesize('control')
    mask = 4 if plan == 'replace' else plan
    code = f'#define FAMILY {mask}\n' + (HERE/'models.h').read_text()
    src = src.replace('    U forecast(const H *f){', code+'\n    U forecast(const H *f){')
    src = src.replace('hist=2*hist+y;', 'hist=2*hist+y;observed(y);')
    if plan == 'replace':
        start = src.index('        {float z=features[0]')
        end = src.index('float z=0;',start)
        return src[:start]+'features[17]=champion(prefix,p,file);\n'+src[end:]
    return src.replace('Channels=INPUTS+2','Channels=INPUTS+3').replace(
        'float z=0;', 'features[18]=champion(prefix,p,file);float z=0;')


def bench(w, corpus, control, cache):
    t=r.clock()
    w.mkdir()
    packet,_=r.setup(w,cache,control,corpus)
    result=dict(setup=r.elapsed(t),rows=[])
    for plan in PLANS:
        start=r.clock()
        model=source(plan)
        loss,_=r.measure(w,cache,model,262144)
        result['rows'].append(dict(plan=plan,source=r.sha256(model.encode()).hexdigest(),
                                   bits=loss,screen=r.elapsed(start)))
        print(plan,loss,flush=True)
    for row in sorted(result['rows'],key=lambda x:x['bits']):
        start=r.clock()
        r.measure(w,cache,source(row['plan']),r.N)
        row['trace']=r.sha256((w/'forecast').read_bytes()).hexdigest()
        row['full']=r.elapsed(start)
        row['images']=[]
        for layout in (False,True):
            start=r.clock()
            elf,meta=r.link(w,packet,layout)
            meta['cost']=r.elapsed(start)
            row['images'].append(meta)
            print(row['plan'],meta['main'],len(elf),flush=True)
            if len(elf)<result.get('size',10**8):
                result.update(size=len(elf),winner=meta['sha'])
                (w/'winner.run').write_bytes(elf)
                (w/'winner.run').chmod(0o700)
        result.update(cost=r.elapsed(t),peak=resource.getrusage(-1).ru_maxrss)
        (w/'prices.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    import sys
    bench(*(Path(p).resolve() for p in sys.argv[1:]))
