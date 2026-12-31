"""Fit calibrated partitions on cross4096, preserving the teacher's causal updates."""
from pathlib import Path
import json
import resource
import subprocess
import sys

from ..neural_groups.search import r, FIXED, prepare, once, image
from .partitions import shortlist, STEPS, FEATURES

HERE = Path(__file__).resolve().parent


def tree(path):
    expr = str(path[-1][1])
    for end, step in reversed(path[:-1]):
        expr = f'key<{end}?{step}:({expr})'
    return expr


def source(w, n, columns, plan):
    src = r.decoder(w,n,columns)
    src = once(src,'cursor=42581;', 'cursor=42267;')
    src = once(src,f'packet+{42581+n}',f'packet+{42267+n}')
    if plan is None:
        return src
    k,fold,path = plan['k'], plan['fold'], plan['path']
    r.check(0<=k<len(FEATURES) and fold in (0,1))
    r.check(all(0<end<=256 and step in STEPS for end,step in path))
    r.check(path[-1][0]==256 and all(a[0]<b[0] for a,b in zip(path,path[1:])))
    src = once(src,'class Der{',(HERE/'context.h').read_text()+'\nclass Der{')
    # hist is already maintained by the neural expert. The cached replay
    # supplies the identical history in place of the expensive expert update.
    special = k in (12,16,17)
    if special:
        gate = {12:'',16:'fnu<10?0:',17:'fnu>=10?0:'}[k]
        key = gate+'((post.hist>>i)&255)'
    else:
        src = once(src,'ExpertView post{};', 'Context ctx{}; ExpertView post{};')
        key = f'ctx.key({k},raw,fnu,i)'
        src = once(src,'post.learn(y);pru();','ctx.update(raw,y);post.learn(y);pru();')
    code = f'''unsigned raw=post.forecast(pr);
unsigned key={key};
int step={tree(path)};
U3 b=Context::adjust(raw,step,{fold})*2+1,mid='''
    return once(src,'U3 b=post.forecast(pr)*2+1,mid=',code)


def compile_plan(w, packet, masks, main, plan, columns):
    src=source(w,len(main),columns,plan)
    payload=packet[:42267]+main+packet[-22826:]
    inner=image(w,src,payload)
    elf,packed,count=r.outer(w,inner,payload[4800:],masks)
    blob=r.compact(elf,masks,count)
    r.check(len(blob)==len(main)+packed+FIXED and r.handoff(blob)==inner)
    name = plan['name'] if plan else 'base'
    key = name+('-columns' if columns else '-rows')
    (w/(key+'.run')).write_bytes(blob)
    return dict(key=key, main=len(main), packed=packed, fixed=FIXED, total=len(blob),
                sha=r.sha256(blob).hexdigest(), columns=columns)


def run(w, base):
    start=r.clock()
    w.mkdir()
    packet,masks=prepare(w,base)
    subprocess.run(['g++','-O3','-I',w,HERE/'train.cpp','-o',w/'train'],check=True)
    with (w/'forecast').open('rb') as f:
        prices=subprocess.check_output([w/'train'],stdin=f)
    (w/'scores').write_bytes(prices)
    plans,screen=shortlist(prices)
    report=dict(fit=r.elapsed(start), scores_sha=r.sha256(prices).hexdigest(),
                plans=plans, rows=[], screened=len(screen),
                compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0])
    (w/'screen.json').write_text(json.dumps(screen)+'\n')
    best=None
    for plan in [None,*plans]:
        t=r.clock()
        args = [0,0,256,0] if plan is None else [
            plan['k'],plan['fold'],*(i for pair in plan['path'] for i in pair)]
        with (w/'forecast').open('rb') as f:
            subprocess.run([w/'train',*map(str,args)],cwd=w,stdin=f,check=True)
        main=(w/'main').read_bytes()
        if plan is None:
            r.check(main==packet[42267:-22826])
        recode=r.elapsed(t)
        for columns in (True,False):
            link=r.clock()
            row=compile_plan(w,packet,masks,main,plan,columns)
            if plan is None and columns:
                r.check((w/'base-columns.run').read_bytes()==(w/'winner.run').read_bytes())
            row['link']=r.elapsed(link)
            if columns:
                row['recode']=recode
            report['rows'].append(row)
            if best is None or row['total']<best['total']:
                best=row
                (w/'best.run').write_bytes((w/(best['key']+'.run')).read_bytes())
            print(row['key'],len(main),row['packed'],row['total'],flush=True)
        report.update(best=best['key'],cost=r.elapsed(start),
                      peak_kib=max(resource.getrusage(i).ru_maxrss for i in (0,-1)))
        (w/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    return best


if __name__=='__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:]))
