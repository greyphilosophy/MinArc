"""Cross PR 107's three projections with re-annealed seismic schedules."""
import json
from pathlib import Path
from .bank import r
from ..sharing.experts import synthesize
from ..derivative import search as d

PROJECTED='b28f2b71e5eac64f3e3f952445975c7f3a698871a1aac0ca5d826852c1fbb998'
TRACE='afb6c7ab61b23c9c1dcf9a5530fd0f3fd14be9cda2289688670d1c45cee33048'


def prepare(w,corpus,control,cache):
    start=r.clock()
    w.mkdir()
    packet,_=r.setup(w,cache,control,corpus)
    r.measure(w,cache,d.synth(*d.PLANS[1],50283),r.N)
    r.check(r.sha256((w/'forecast').read_bytes()).hexdigest()==TRACE)
    elf,row=r.link(w,packet,True)
    r.check(row['sha']==PROJECTED)
    (w/'projected.run').write_bytes(elf)
    (w/'setup.json').write_text(json.dumps(r.elapsed(start)))


def bind(w,spans):
    from .anneal import learned
    r.reader_inputs(w)
    # Bind the nested learned.inc include to this exact schedule.
    (w/"composition.h").write_bytes((r.X/"composition.h").read_bytes())
    (w/'learned.inc').write_text(learned(spans))


def build(w, spans, control, forecast, projected, transpose, replay=False):
    bind(w,spans)
    (w/'adaptive_expert.h').write_text(d.synth(*d.PLANS[1],50283) if projected else synthesize('control'))
    blob=control.read_bytes()
    geo=r.handoff(blob)
    packet=(w/'projected.run').read_bytes()
    r.check(r.sha256(packet).hexdigest()==PROJECTED)
    n=496311 if projected else 496323
    tail=n+22826
    if projected:
        geo=geo[:-496323-22826]+r.handoff(packet)[-tail:]
    # Only the final size + tail bytes are passed into the fresh link.
    # Use the price from the verified schedule, independent of ELF offsets.
    size=forecast['geo']
    payload=geo[-tail-size:]
    src=r.decoder(w,n,transpose).replace('cursor=42581;',f'cursor={size};')
    src=src.replace('packet+'+str(42581+n),'packet+'+str(size+n))
    inner=r.image(w,src,payload)
    if replay:
        return inner,src,payload
    digits=min(json.loads((r.X/'shared.json').read_text())['rows'],key=lambda x:x['total'])
    masks=r.parse_masks(bytes.fromhex(digits['digits']))
    elf,packed,count=r.outer(w,inner,payload[4800:],masks)
    elf=r.compact(elf,masks,count)
    r.check(r.handoff(elf)==inner)
    return elf,dict(packed=packed,total=len(elf),main=n,geo=size,
                    sha=r.sha256(elf).hexdigest(),transpose=transpose)


def cross(w,folders,resume=False):
    start=r.clock()
    rows=[]
    report=dict(setup=json.loads((w/'setup.json').read_text()),rows=rows)
    previous=None
    if resume:
        previous=json.loads((w/'cross.json').read_text())
        rows.extend(previous['rows'])
        r.check(len(rows)==12)
        report['previous']=previous['cost']
    best=min([571240]+[row['total'] for row in rows])
    for folder,name in zip(folders,('annealed','compact')):
        if resume and name=='annealed':
            continue
        grid=json.loads((folder/(name+'.json')).read_text())
        for i,row in enumerate(grid['rows']):
            path=folder/f'{i}.run'
            r.check(r.sha256(path.read_bytes()).hexdigest()==row['sha'])
            spans=grid['trials'][i][1]
            for projected,tr in ((False,True),(True,False),(True,True)):
                t=r.clock()
                elf,meta=build(w,spans,path,row,projected,tr)
                if name=='annealed' and i==0 and projected and tr:
                    r.check(meta['sha']==PROJECTED)
                rows.append(dict(schedule=name,index=i,cost=r.elapsed(t),**meta))
                print(name,i,projected,tr,len(elf),flush=True)
                if len(elf)<best:
                    best=len(elf)
                    (w/'cross.run').write_bytes(elf)
                report['cost']=r.elapsed(start)
                (w/'cross.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    import sys
    work,corpus,control,cache,first,second=(Path(p).resolve() for p in sys.argv[1:])
    prepare(work,corpus,control,cache)
    cross(work,[first,second])
