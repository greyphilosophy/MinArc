"""Command-line integration of the bounded search and the cheaper rebuild path."""
from pathlib import Path
import shutil
from . import encode,build
from .plan import HERE,keys,more,LAWS,proposals,BASE,LEVELS,SIGNALS
from .choose import read,choose,audit
from .capture import regenerate
from .certificate import prove
from ..search import clock,elapsed,write,require,replay,sha

EVIDENCE=HERE/'evidence'
PHASES=['setup','first','spectrum','second','pack1','pack2','wide','proof']


def summarize(out):
    data=read(out/'search.json')
    best=audit(data)
    verified=read(out/'verified.json')
    require(data['target']==verified['output'] and data['winner']==verified['winner']
            and data['bytes']==verified['bytes'] and verified['files']==14
            and verified['raw_bytes']==3141622,'output')
    phases={k:read(out/(k+'.json'))['time'] for k in PHASES}
    phases.update(selection=data['selection'],replay_and_compare=verified['with_comparison'])
    for t in phases.values():
        require(abs(t['cpu']-t['user']-t['system'])<0.00001,'meter')
    total=round(sum(p['cpu'] for p in phases.values()),6)
    result=dict(best=best,phases=phases,cached_cpu=total,
                distinct_streams=len({r['stream'] for r in data['rows']}),
                distinct_executables=len({r['sha'] for r in data['rows']}),
                native=verified['native'])
    if (out/'capture.json').exists():
        cold=read(out/'capture.json')
        require(cold['output']==data['target'] and cold['signals']==SIGNALS and
                cold['levels']==LEVELS,'cache regeneration')
        result.update(regeneration=cold['time'],cold_cpu=round(total+cold['time']['cpu'],6))
    return result


def rebuild(out,reader):
    """Derive the published ELF with one pass over the traces, no table search."""
    t=clock()
    data=read(EVIDENCE/'search.json')
    best=audit(data)
    setup=read(out/'setup.json')
    require(setup['control']==BASE and setup['target']==data['target'],'rebuild input')
    spec=proposals(out)
    write(out/'spectrum.json',dict(rows=spec))
    require(spec==data['spectrum'],'proposals')
    i=best['key']
    model=(keys()+more(spec))[i]
    encode.encode(out,i,model,only=best['law'])
    row=build.build(out,i,6 if best['id']>=120 else best['law'],reader)
    require(row==best,'winner changed')
    k=6 if best['id']>=120 else row['law']
    image=(out/f'b{i}_{k}'/'candidate.run').read_bytes()
    require(sha(image)==data['winner'],'winner hash')
    (out/'winner.run').write_bytes(image)
    (out/'winner.run').chmod(0o700)
    stats=dict(row=row,setup=setup['time'],rebuild=elapsed(t))
    write(out/'rebuild.json',stats)
    return stats


def run(args):
    out=args.directory.resolve()
    cal=args.calgary.resolve()
    control=args.control.resolve()
    require(1<=args.jobs<=32,'jobs')
    require(not out.exists(),'use a fresh directory')
    reader=build.checkpoint(args.checkpoint)
    cache=args.cache
    if cache is None:
        cache=out.with_name(out.name+'-traces')
        regenerate(cache,control,cal,reader)
    encode.prepare(out,control,cal,cache)
    if args.cache is None:
        shutil.copyfile(cache/'capture.json',out/'capture.json')
    if args.rebuild_only:
        return rebuild(out,reader)
    encode.batch(out,keys(),0,args.jobs,'first')
    encode.extend(out,args.jobs)
    for name,a,b in [('pack1',0,8),('pack2',8,20)]:
        build.batch(out,[(i,k) for i in range(a,b) for k in range(len(LAWS))],args.jobs,name,reader)
    build.batch(out,[(i,len(LAWS)) for i in range(20)],args.jobs,'wide',reader)
    choose(out,cal)
    prove(out)
    replay(out,cal)
    stats=summarize(out)
    write(out/'summary.json',stats)
    return stats
