"""Guild two-tap byte forecasts for the existing seven-bank suffix mixer."""
import json
import resource
import subprocess
from pathlib import Path
from optimization.guild_search import windows, synthesize, rank
from ..suffix import bench, screen, audit
from ..suffix.models import generate, once, r

HERE = Path(__file__).resolve().parent
BASE = 'two-strong'
MAPS = {'':'v', 'g':'(v^(v>>1))', 'f':'(v^(v>>2))'}
# Two Gray passes collapse to fold. Inverse pairs collapse to identity.
PROGRAMS = synthesize(['','g'],['','g','G'])
PLANS = {f'{op or "raw"}-{tap}':(op,tap)
         for op in PROGRAMS if op in MAPS for tap in (1,2)}


def model(name):
    src,trie = generate(BASE)
    if name == BASE:
        return src,trie
    op,tap = PLANS[name]
    # The sentinel in ppm.prefix determines how many current bits are in hist.
    # A prefix mismatch weakens the vote. The last residual controls confidence.
    code = """
        {
            U shift=31-__builtin_clz(ppm.prefix);
            U past=hist>>shift;
            U a=past&255, b=(past>>8)&255, c=(past>>16)&255;
            auto map=[](U v)->U{return MAP;};
            U first=map(a),second=map(b),third=map(c);
            U pred=PRED, error=(first-PREV)&255;
            U mask=128>>shift;
            float vote=(pred&mask)?1.f:-1.f;
            if((pred>>(8-shift))!=(ppm.prefix-(1u<<shift)))vote*=.125f;
            features[17]+=vote*(error==0?.5f:.125f);
        }
"""
    # Invert the mapped prediction before voting in the original bit domain.
    inv = {'':'v','g':'v^(v>>1)^(v>>2)^(v>>3)^(v>>4)^(v>>5)^(v>>6)^(v>>7)',
           'f':'v^(v>>2)^(v>>4)^(v>>6)'}[op]
    code = code.replace('MAP',MAPS[op]).replace('PRED','first' if tap==1 else '(2*first-second)&255')
    code = code.replace('PREV','second' if tap==1 else '(2*second-third)')
    code = code.replace('U mask=', 'U v=pred; pred='+inv+'; U mask=')
    return once(src,'features[16]*=2.f;',code+'features[16]*=2.f;'),trie


def compile_plan(w,name):
    return screen.compile_model(w,name,model)


def sources():
    return dict(signals=screen.PIN,
                models={k:[r.sha256(v.encode()).hexdigest() for v in model(k)]
                        for k in [BASE,*PLANS]})


def run(w,seed,cal,path):
    start=r.clock()
    w.mkdir()
    screen.signals(path)
    size=65536
    offsets=windows(r.N,size,5)
    samples=[]
    with path.open('rb') as f:
        for i in offsets:
            f.seek(i*32)
            sample=w/str(i)
            sample.write_bytes(f.read(size*32))
            samples.append(sample)
    losses,work,costs={},{},{}
    for name in [BASE,*PLANS]:
        t=r.clock()
        compile_plan(w,name)
        losses[name]=[float(subprocess.check_output([w/'probe',p,str(size)]).split()[0])
                      for p in samples]
        costs[name]=r.elapsed(t)
        # One tariff bit per map, extra tap and inverse shift/XOR pair.
        op,tap=PLANS.get(name,('',0))
        work[name]=tap+{'':0,'g':8,'f':4}[op]
    scores=rank(losses,work)
    chosen=[BASE,*sorted(PLANS,key=scores.get)[:2]]
    report=dict(sources=sources(),offsets=offsets,bits=size,losses=losses,work=work,scores=scores,
                costs=costs,chosen=chosen,screen=r.elapsed(start))
    (w/'screen.json').write_text(json.dumps(report,indent=2)+'\n')
    print(chosen,flush=True)
    bench.run(w/'full',seed,cal,path,chosen,compiler=compile_plan)
    report.update(json.loads((w/'full/results.json').read_text()))
    for row in report['rows']:
        audit.price(row)
    winner=min(report['rows'],key=lambda x:x['total'])
    image=(w/'full/winner.run').read_bytes()
    r.check(winner['sha']==r.sha256(image).hexdigest() and winner['total']==len(image))
    report.update(winner=winner['sha'],total_cost=r.elapsed(start),
                  peak_child_kib=resource.getrusage(-1).ru_maxrss)
    (w/'report.json').write_text(json.dumps(report,indent=2)+'\n')
