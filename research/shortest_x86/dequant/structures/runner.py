"""Bounded compression and replay on the Calgary specialist."""

import shutil
from ..search import elapsed,clock,replay,sha,require,write
from ..stream.build import checkpoint
from . import packing,screen,outer,certificate,route,handoff,lines
from .screen import read,HERE
from .certificate import EVIDENCE,PHASES

def verify_native(receipt,r,fit):
    require(receipt['winner']==r['sha'] and receipt['bytes']==r['total']
            and receipt['files']==14 and receipt['raw_bytes']==3141622
            and receipt['output']==fit['target'],'native byte check')
    require(receipt['with_comparison']['cpu']>=receipt['native']['cpu']>0,'replay cost')

def summarize(out):
    rows,w=certificate.audit(out)
    fit=read(out/'fit.json')
    search=read(out/'search.json')
    require(search['selected']==w['id'] and search['winner']==w['sha'] and
            search['bytes']==w['total'] and search['target']==fit['target'] and
            search['manifest']==fit['manifest'],'final selection')
    receipt=read(out/'verified.json')
    verify_native(receipt,w,fit)
    timing={k:read(out/(k+'.json'))['time'] for k in (*PHASES,'search','proof')}
    timing['native_and_compare']=receipt['with_comparison']
    extra={}
    for i in [0,4,36,64,100,164,192]:
        extra_file=out/f'extra-{i}.json'
        if extra_file.is_file():
            require(i!=w['id'],'winner charged twice')
            data=read(extra_file)
            verify_native(data,rows[i],fit)
            extra[str(i)]=data['with_comparison']
    capture=read(HERE.parent/'stream/evidence/capture.json')
    require(all(capture[k]==fit[k] for k in ('signals','levels')) and capture['output']==fit['target'],
            'cache provenance')
    for r in [*timing.values(),*extra.values(),capture['time']]:
        require(r['cpu']>0 and r['wall']>0 and abs(r['cpu']-r['user']-r['system'])<0.00001,
                'timing integrity')
    cached=sum(r['cpu'] for r in timing.values())
    return dict(winner=w,control=rows[0]['total'],saved=rows[0]['total']-w['total'],
                shared=rows[64]['total'],saved_shared=rows[64]['total']-w['total'],
                line_control=rows[192]['total'],saved_line=rows[192]['total']-w['total'],
                n=len(rows),distinct=len({r['sha'] for r in rows}),
                phases=timing,additional_replays=extra,native=receipt['native'],
                cached_cpu=round(cached,6),regeneration_cpu=capture['time']['cpu'],
                cold_cpu=round(cached+capture['time']['cpu'],6),
                measured_total_cpu=round(cached+sum(r['cpu'] for r in extra.values()),6),
                peak_process_KiB=max(r['max_process_KiB'] for r in [*timing.values(),*extra.values()]))

def validate(out=EVIDENCE):
    require(summarize(out)==read(out/'summary.json'),'summary changed')
    proof=read(out/'proof.json')
    require(certificate.sources()==proof['sources'],'source changed')
    require(certificate.inputs(out)==proof['inputs'],'ledger changed')
    require(certificate.witness(out)==(out/'Portfolio.lean').read_text(),'stale portfolio')
    require(certificate.hankel_witness(read(out/'fit.json'))==(out/'Fit.lean').read_text(),'stale Hankel proof')
    return read(out/'summary.json')['winner']

def rebuild(out,fit,reader,line_control):
    """Reproduce a single measured executable without redoing the model search."""
    start=clock()
    w=validate()
    require(fit['peaks']==read(EVIDENCE/'fit.json')['peaks'] and
            fit['hankel']==read(EVIDENCE/'fit.json')['hankel'],'fit changed')
    picks=read(EVIDENCE/'pilots.json')['selected']
    i=w['id']%32
    d=out/f's{i}'
    s=screen.encode(out,d,fit,screen.plan_for(i,picks),True)
    write(d/'receipt.json',dict(s,id=i))
    if w['id']>=128:
        inputs=lines.side_data(out,line_control)
        row,=lines.build(out,reader,inputs,read(EVIDENCE/'routed.json')['edits'],i,
                         (min(w['id']//32,5),))
        lines.readback(out,inputs[1],i)
        folder=out/f'b{w["id"]}'
        if w['id']==192:
            row=read(folder/'row.json')
    else:
        row=packing.build(out,i,fit,picks,reader)
        folder=out/f'b{i}'
    if 64<=w['id']<128:
        row,=route.build(out,i,read(EVIDENCE/'routed.json')['edits'],(w['id']//32,))
        folder=out/f'b{w["id"]}'
    elif 32<=w['id']<64:
        row=outer.transfer(out,i,read(EVIDENCE/'outer.json')['chosen']['edits'])
        folder=out/f'b{i+32}'
    require(row==w,'rebuild drift')
    shutil.copyfile(folder/'candidate.run',out/'winner.run')
    (out/'winner.run').chmod(0o700)
    require(sha((out/'winner.run').read_bytes())==w['sha'],'wrong binary')
    write(out/'search.json',dict(selected=w['id'],bytes=w['total'],winner=w['sha'],
        target=fit['target'],manifest=fit['manifest']))
    result=dict(winner=w,fit=fit['time'],loader=read(out/'loader.json')['time'],
                build=elapsed(start))
    write(out/'rebuild.json',result)
    return result

def run(args):
    if args.audit:
        certificate.prove(EVIDENCE,frozen=True)
        return validate()
    require(all([args.directory,args.calgary,args.control,args.cache,args.checkpoint,args.line_control]),'missing input')
    require(1<=args.jobs<=8,'jobs must be in 1..8')
    out=args.directory.resolve()
    cal=args.calgary.resolve()
    require(not out.exists(),'use a fresh output directory')
    fit=screen.prepare(out,args.cache,cal,args.control,args.checkpoint)
    packing.prepare_reader(out)
    reader=checkpoint(args.checkpoint)
    if args.rebuild_only:
        return rebuild(out,fit,reader,args.line_control)
    picks=screen.pilots(out,fit,args.jobs)
    screen.full_streams(out,fit,picks,args.jobs)
    packing.build_grid(out,fit,picks,reader,args.jobs)
    second=outer.search(out,args.jobs)
    outer.cross(out,second,args.jobs)
    route.batch(out,second,args.jobs)
    handoff.check(out)
    lines.batch(out,reader,args.line_control,route.projection(second),args.jobs)
    lines.verify_streams(out,args.line_control,args.jobs)
    lines.verify_loaders(out)
    certificate.choose(out)
    certificate.prove(out)
    replay(out,cal)
    result=summarize(out)
    write(out/'summary.json',result)
    return result
